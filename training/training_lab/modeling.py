"""Everything that touches the GPU: loading, sampling and fine-tuning."""

from __future__ import annotations

import gc
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import torch
from datasets import Dataset
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from torch.utils.checkpoint import checkpoint
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed
from trl import SFTConfig, SFTTrainer

from .config import Config, ConfigError, registry
from .problems import Answer


def require_gpu() -> str:
    if not torch.cuda.is_available():
        raise ConfigError("no CUDA GPU is available to PyTorch")
    return torch.cuda.get_device_name()


def load_tokenizer(config: Config) -> Any:
    entry = registry("models")["models"][config.model]
    tokenizer = AutoTokenizer.from_pretrained(entry["id"], revision=entry["revision"])
    tokenizer.padding_side = "left"
    return tokenizer


@contextmanager
def loaded(config: Config, adapter: Path | None, trainable: bool = False) -> Iterator[Any]:
    """The base model with an optional adapter, released from the GPU afterwards."""
    entry = registry("models")["models"][config.model]
    precision = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    options: dict[str, Any] = {"revision": entry["revision"], "dtype": precision}
    options["device_map"] = {"": 0}
    # Otherwise unpinned code is downloaded from the Hub at load time and swapped into the model.
    options["use_kernels"] = False
    if config.four_bit:
        options["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=precision
        )
    model = AutoModelForCausalLM.from_pretrained(entry["id"], **options)
    if config.four_bit and trainable:
        model = prepare_model_for_kbit_training(model)
    if adapter:
        model = PeftModel.from_pretrained(model, str(adapter), is_trainable=trainable)
    try:
        yield model
    finally:
        del model
        gc.collect()
        torch.cuda.empty_cache()


def sample(
    model: Any,
    tokenizer: Any,
    prompts: list[str],
    *,
    samples: int,
    temperature: float,
    top_p: float,
    max_new_tokens: int,
    batch_size: int,
    seed: int,
) -> list[list[Answer]]:
    """Draw ``samples`` answers per prompt. ``batch_size`` counts answers, not prompts."""
    set_seed(seed)
    model.eval()
    stops = tokenizer.convert_tokens_to_ids(["<|im_end|>", "<|endoftext|>"])
    # The model's own generation defaults include top_k and a repetition penalty. They would
    # silently change the distribution under study, so every sampling setting is given here.
    options: dict[str, Any] = {"do_sample": False, "temperature": None, "top_p": None}
    if temperature > 0:
        options = {"do_sample": True, "temperature": temperature, "top_p": top_p}
    options |= {"top_k": 0 if temperature > 0 else None, "repetition_penalty": 1.0}

    results: list[list[Answer]] = []
    step = max(1, batch_size // samples)
    for start in range(0, len(prompts), step):
        messages = [[{"role": "user", "content": p}] for p in prompts[start : start + step]]
        texts = [
            tokenizer.apply_chat_template(m, tokenize=False, add_generation_prompt=True)
            for m in messages
        ]
        inputs = tokenizer(texts, return_tensors="pt", padding=True, add_special_tokens=False)
        inputs = inputs.to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs,
                **options,
                num_return_sequences=samples,
                max_new_tokens=max_new_tokens,
                eos_token_id=stops,
                pad_token_id=tokenizer.pad_token_id,
            )
        answers = [
            _read(tokenizer, row, stops) for row in output[:, inputs["input_ids"].shape[1] :]
        ]
        results += [answers[i : i + samples] for i in range(0, len(answers), samples)]
    return results


def _read(tokenizer: Any, row: Any, stops: list[int]) -> Answer:
    ids = row.tolist()
    end = next((i for i, token in enumerate(ids) if token in stops), None)
    text = tokenizer.decode(ids[:end], skip_special_tokens=True)
    return Answer(text, len(ids) if end is None else end, end is not None)


def lora_config(config: Config) -> LoraConfig:
    return LoraConfig(
        r=config.training.lora_rank,
        lora_alpha=2 * config.training.lora_rank,
        target_modules="all-linear",
        task_type="CAUSAL_LM",
    )


def fine_tune(
    config: Config,
    tokenizer: Any,
    pairs: list[tuple[str, str]],
    *,
    start: Path | None,
    output: Path,
    seed: int,
) -> float:
    """Train a LoRA adapter on ``(prompt, answer)`` pairs and return the mean training loss."""
    settings = config.training
    set_seed(seed)
    data = Dataset.from_list(
        [
            {
                "prompt": [{"role": "user", "content": prompt}],
                "completion": [{"role": "assistant", "content": answer}],
            }
            for prompt, answer in pairs
        ]
    )
    bf16 = torch.cuda.is_bf16_supported()
    arguments = SFTConfig(
        output_dir=str(output),
        num_train_epochs=settings.epochs,
        max_steps=settings.max_steps,
        learning_rate=settings.learning_rate,
        per_device_train_batch_size=settings.batch_size,
        gradient_accumulation_steps=settings.accumulation,
        max_length=settings.max_length,
        completion_only_loss=True,
        bf16=bf16,
        fp16=not bf16,
        seed=seed,
        data_seed=seed,
        logging_steps=5,
        save_strategy="no",
        report_to="none",
    )
    lora = lora_config(config)
    with loaded(config, start, trainable=True) as model:
        trainer = SFTTrainer(
            model=model,
            args=arguments,
            train_dataset=data,
            processing_class=tokenizer,
            peft_config=None if start else lora,
        )
        loss = trainer.train().training_loss
        trainer.save_model(str(output))
        del trainer
    return float(loss)


@dataclass(frozen=True)
class Lesson:
    """One sampled answer and what to do with it.

    ``weight`` above zero makes the answer likelier, below zero less likely. With ``hint``, a prompt
    that says more than ``prompt`` did, the starting model reading the hint is the teacher instead.
    """

    prompt: list[int]
    answer: tuple[int, ...]
    weight: float = 1.0
    hint: list[int] | None = None


class Learner:
    """One LoRA adapter, trained a step at a time on answers sampled a moment ago.

    Every loss is a mean over the tokens of the lessons used, so methods that use more or fewer
    of the samples still take steps of a comparable size.
    """

    TOKENS = 8192  # padded tokens per forward pass, which bounds the memory
    SPELLED = 512  # answer tokens whose whole vocabulary is held at once
    WARM_UP = 5

    def __init__(self, config: Config, model: Any, seed: int) -> None:
        set_seed(seed)
        self.model = get_peft_model(model, lora_config(config))
        # Activations are computed twice instead of kept: the server holds most of the memory.
        self.model.gradient_checkpointing_enable({"use_reentrant": False})
        self.model.train()
        self.parameters = [p for p in self.model.parameters() if p.requires_grad]
        for parameter in self.parameters:
            parameter.data = parameter.data.float()
        rate = config.training.learning_rate
        self.optimizer = torch.optim.AdamW(self.parameters, lr=rate, weight_decay=0.0)
        self.schedule = torch.optim.lr_scheduler.LambdaLR(
            self.optimizer, lambda step: min(1.0, (step + 1) / self.WARM_UP)
        )

    def step(self, lessons: list[Lesson]) -> dict[str, float]:
        lessons = [lesson for lesson in lessons if lesson.weight and lesson.answer]
        if not lessons:
            return {"loss": 0.0, "gradient": 0.0, "used": 0}
        total = sum(len(lesson.answer) for lesson in lessons)
        loss = 0.0
        for batch in self._batches(lessons):
            part = self._loss(batch) / total
            part.backward()
            loss += float(part.detach())
        gradient = float(torch.nn.utils.clip_grad_norm_(self.parameters, 1.0))
        self.optimizer.step()
        self.schedule.step()
        self.optimizer.zero_grad(set_to_none=True)
        return {"loss": round(loss, 4), "gradient": round(gradient, 4), "used": len(lessons)}

    def _batches(self, lessons: list[Lesson]) -> Iterator[list[Lesson]]:
        def size(lesson: Lesson) -> int:
            return len(lesson.hint or lesson.prompt) + len(lesson.answer)

        batch: list[Lesson] = []
        for lesson in sorted(lessons, key=size):
            if batch and size(lesson) * (len(batch) + 1) > self.TOKENS:
                yield batch
                batch = []
            batch.append(lesson)
        yield batch

    def _loss(self, batch: list[Lesson]) -> Any:
        answers = torch.tensor([t for lesson in batch for t in lesson.answer], device="cuda")
        weights = torch.tensor(
            [lesson.weight for lesson in batch for _ in lesson.answer], device="cuda"
        )
        teacher = None
        if batch[0].hint is not None:
            with torch.no_grad(), self.model.disable_adapter():
                teacher = self._hidden([lesson.hint or [] for lesson in batch], batch)
        student = self._hidden([lesson.prompt for lesson in batch], batch)

        def part(hidden: Any, start: int) -> Any:
            rows = slice(start, start + self.SPELLED)
            logs = self._logs(hidden)
            if teacher is None:
                return -(weights[rows] * logs.gather(1, answers[rows, None])[:, 0]).sum()
            with torch.no_grad():
                target = self._logs(teacher[rows])
            return (logs.exp() * (logs - target)).sum()

        return sum(
            checkpoint(part, student[start : start + self.SPELLED], start, use_reentrant=False)
            for start in range(0, len(student), self.SPELLED)
        )

    def _logs(self, hidden: Any) -> Any:
        return torch.log_softmax(self.model.get_base_model().lm_head(hidden).float(), dim=-1)

    def _hidden(self, prompts: list[list[int]], batch: list[Lesson]) -> Any:
        """The state from which each answer token is predicted, one row per token.

        Padding comes last and the model only looks back, so no attention mask is needed, and
        without one the fast attention kernel is used.
        """
        rows = [[*p, *lesson.answer] for p, lesson in zip(prompts, batch, strict=True)]
        width = max(map(len, rows))
        ids = torch.zeros(len(rows), width, dtype=torch.long)
        wanted = torch.zeros_like(ids, dtype=torch.bool)
        for i, (row, prompt) in enumerate(zip(rows, prompts, strict=True)):
            ids[i, : len(row)] = torch.tensor(row)
            wanted[i, len(prompt) - 1 : len(row) - 1] = True
        model = self.model.get_base_model()
        with torch.autocast("cuda", dtype=model.dtype):
            output = model.model(input_ids=ids.cuda(), use_cache=False)
        return output.last_hidden_state[wanted.cuda()].to(model.dtype)

    def save(self, folder: Path) -> None:
        self.model.save_pretrained(str(folder))
