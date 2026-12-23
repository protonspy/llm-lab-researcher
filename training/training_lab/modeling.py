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
from peft import LoraConfig, PeftModel, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed
from trl import SFTConfig, SFTTrainer

from .config import Config, ConfigError, registry


@dataclass(frozen=True)
class Answer:
    text: str
    tokens: int
    finished: bool  # False when the length limit cut it off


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
    lora = LoraConfig(
        r=settings.lora_rank,
        lora_alpha=2 * settings.lora_rank,
        target_modules="all-linear",
        task_type="CAUSAL_LM",
    )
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
