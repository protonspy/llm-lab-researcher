"""One run from start to finish: measure, train round by round, measure again, write it down."""

from __future__ import annotations

import dataclasses
import json
import platform
import subprocess
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from statistics import fmean
from typing import Any

from .config import REPOSITORY, Config, ConfigError, registry
from .problems import Problem, check_overlap, extract_code, load_problems, shape
from .sandbox import check_ready, describe, run_programs

PACKAGES = ("torch", "transformers", "trl", "peft", "datasets", "bitsandbytes")
# What a run depends on. Results of earlier seeds change nothing about how the next one is run, and
# neither do notes and dossiers.
INPUTS = ("training", "experiments", ":(exclude)experiments/*/results/*")


@dataclasses.dataclass(frozen=True)
class Places:
    """Where a run writes. Only the result file is meant for Git."""

    work: Path
    result: Path


def places(config_path: Path, name: str, seed: int, smoke: bool) -> Places:
    """Decide where a run writes, refusing to run without a plan or over an earlier result."""
    stem = f"{name}-s{seed}"
    if smoke:
        root = REPOSITORY / ".lab" / "smoke"
        return Places(root / stem, root / f"{stem}.json")
    folder = config_path.resolve().parent
    if folder.parent != REPOSITORY / "experiments":
        raise ConfigError("a run belongs to an experiment: put its config in experiments/<slug>/")
    if not (folder / "README.md").is_file():
        raise ConfigError(f"write the plan first: {folder / 'README.md'} does not exist")
    result = folder / "results" / f"{stem}.json"
    if result.exists():
        raise ConfigError(f"{result} exists; use another seed or name, or remove it yourself")
    return Places(folder / "runs" / stem, result)


def score(problems: list[Problem], answers: list[list[Any]]) -> tuple[dict[str, float], list[Any]]:
    """Judge every answer and summarise, keeping diversity and length beside accuracy."""
    codes = [[extract_code(answer.text) for answer in group] for group in answers]
    programs = [p.program(code) for p, group in zip(problems, codes, strict=True) for code in group]
    verdicts = iter(run_programs(programs))
    passed = [[next(verdicts) for _ in group] for group in codes]
    flat = [answer for group in answers for answer in group]
    summary = {
        "problems": len(problems),
        "samples": len(answers[0]),
        "pass_rate": fmean(fmean(group) for group in passed),
        "solved_by_any": fmean(any(group) for group in passed),
        "distinct": fmean(len({shape(c) for c in group}) / len(group) for group in codes),
        "tokens": fmean(answer.tokens for answer in flat),
        "cut_off": fmean(not answer.finished for answer in flat),
    }
    rows = [
        {"id": p.id, "passed": ok, "text": answer.text, "finished": answer.finished}
        for p, group, oks in zip(problems, answers, passed, strict=True)
        for answer, ok in zip(group, oks, strict=True)
    ]
    return {key: round(value, 4) for key, value in summary.items()}, rows


def select(rows: list[dict[str, Any]], problems: list[Problem], keep: str) -> list[tuple[str, str]]:
    """Turn samples into training pairs. Answers cut off by the length limit are never used."""
    prompts = {problem.id: problem.prompt for problem in problems}
    return [
        (prompts[row["id"]], row["text"])
        for row in rows
        if row["finished"] and (keep == "all" or row["passed"])
    ]


def execute(config: Config, seed: int, where: Places, smoke: bool) -> dict[str, Any]:
    """Carry out one run and write its result file."""
    from . import modeling  # imported late: it needs torch, and checking a config does not

    gpu = modeling.require_gpu()
    check_ready()
    train = load_problems(config.train_data, config.limit)
    dev = {name: load_problems(name, config.limit) for name in config.evaluation.dev}
    test = {name: load_problems(name, config.limit) for name in config.evaluation.test}
    held_out = [problem for group in (*dev.values(), *test.values()) for problem in group]
    check_overlap(train, held_out)

    where.work.mkdir(parents=True, exist_ok=True)
    tokenizer = modeling.load_tokenizer(config)
    began = time.monotonic()
    record: dict[str, Any] = {
        "name": config.name,
        "seed": seed,
        "smoke": smoke,
        "config": dataclasses.asdict(config),
        **provenance(config, gpu),
        "rounds": [],
        "test": {},
    }

    def measure(adapter: Path | None, sets: dict[str, list[Problem]], label: str) -> dict[str, Any]:
        settings = config.evaluation
        scores = {}
        with modeling.loaded(config, adapter) as model:
            for name, problems in sets.items():
                answers = modeling.sample(
                    model,
                    tokenizer,
                    [problem.prompt for problem in problems],
                    samples=settings.samples,
                    temperature=settings.temperature,
                    top_p=settings.top_p,
                    max_new_tokens=settings.max_new_tokens,
                    batch_size=settings.batch_size,
                    seed=seed,
                )
                scores[name], rows = score(problems, answers)
                write_rows(where.work / f"{label}-{name}.jsonl", rows)
                print(f"{label} {name}: {scores[name]}", flush=True)
        return scores

    def training_pairs(teacher: Path | None, number: int) -> tuple[list[tuple[str, str]], dict]:
        method = config.method
        if method.source == "reference":
            pairs = [(p.prompt, f"```python\n{p.reference}\n```") for p in train]
            return pairs, {"trained_on": len(pairs)}
        with modeling.loaded(config, teacher) as model:
            answers = modeling.sample(
                model,
                tokenizer,
                [problem.prompt for problem in train],
                samples=method.samples,
                temperature=method.temperature,
                top_p=method.top_p,
                max_new_tokens=config.evaluation.max_new_tokens,
                batch_size=config.evaluation.batch_size,
                seed=seed * 1000 + number,
            )
        # Samples are judged even when nothing is filtered: how good the teacher's data was is
        # what explains a round. The verdict enters training only through ``keep: passing``.
        summary, rows = score(train, answers)
        write_rows(where.work / f"round{number}-samples.jsonl", rows)
        pairs = select(rows, train, method.keep)
        return pairs, {"trained_on": len(pairs), "teacher": summary}

    record["rounds"].append({"round": 0, "dev": measure(None, dev, "round0")})
    adapter: Path | None = None
    for number in range(1, config.method.rounds + 1):
        pairs, details = training_pairs(adapter, number)
        if not pairs:
            raise ConfigError(f"round {number}: no usable training sample was left")
        output = where.work / f"round{number}"
        start = None if config.method.restart else adapter
        loss = modeling.fine_tune(config, tokenizer, pairs, start=start, output=output, seed=seed)
        adapter = output
        scores = measure(adapter, dev, f"round{number}")
        record["rounds"].append({"round": number, **details, "loss": round(loss, 4), "dev": scores})
    record["test"] = {"before": measure(None, test, "before")}
    record["test"]["after"] = measure(adapter, test, "after")
    record["minutes"] = round((time.monotonic() - began) / 60, 1)
    where.result.parent.mkdir(parents=True, exist_ok=True)
    where.result.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8", newline="\n")
    return record


def provenance(config: Config, gpu: str) -> dict[str, Any]:
    """What someone else would need to repeat this run."""
    names = (config.train_data, *config.evaluation.dev, *config.evaluation.test)
    datasets = registry("datasets")
    return {
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD"),
        "uncommitted_changes": bool(git("status", "--porcelain", "-uall", "--", *INPUTS)),
        "model": registry("models")["models"][config.model],
        "datasets": {n: {k: datasets[n][k] for k in ("id", "revision", "split")} for n in names},
        "packages": {package: version(package) for package in PACKAGES},
        "sandbox": describe(),
        "platform": platform.platform(),
        "gpu": gpu,
    }


def git(*arguments: str) -> str:
    done = subprocess.run(  # noqa: S603
        ["git", *arguments],  # noqa: S607
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=False,
    )
    return done.stdout.strip()


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as file:
        file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
