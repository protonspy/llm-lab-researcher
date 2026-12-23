"""What a run is: its settings, checked before anything expensive starts."""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

TRAINING = Path(__file__).resolve().parent.parent
REPOSITORY = TRAINING.parent


class ConfigError(Exception):
    """A run is described in a way that cannot be carried out, or should not be."""


@dataclass(frozen=True)
class Method:
    """Where the training targets come from.

    ``source: reference`` trains on the dataset's own solutions. ``source: self`` trains on samples
    drawn from the model being trained. ``keep: passing`` drops the samples that fail their tests,
    which adds an outside signal; ``keep: all`` adds none.
    """

    source: str = "reference"
    keep: str = "all"
    rounds: int = 1
    # True trains a fresh copy of the starting model in every round, on samples from the previous
    # round's model. That measures the teacher. False keeps training the same weights.
    restart: bool = False
    samples: int = 4
    temperature: float = 1.0
    top_p: float = 0.95


@dataclass(frozen=True)
class Training:
    epochs: float = 1.0
    learning_rate: float = 1e-4
    batch_size: int = 4
    accumulation: int = 2
    lora_rank: int = 16
    max_length: int = 1024
    max_steps: int = -1


@dataclass(frozen=True)
class Evaluation:
    dev: tuple[str, ...] = ("mbpp-validation",)
    test: tuple[str, ...] = ("humaneval",)
    samples: int = 4
    temperature: float = 0.8
    top_p: float = 0.95
    max_new_tokens: int = 512
    batch_size: int = 16


@dataclass(frozen=True)
class Config:
    name: str
    model: str
    train_data: str = "mbpp-train"
    limit: int | None = None
    four_bit: bool = False
    method: Method = field(default_factory=Method)
    training: Training = field(default_factory=Training)
    evaluation: Evaluation = field(default_factory=Evaluation)


def registry(name: str) -> dict[str, Any]:
    """Read ``models.yaml`` or ``datasets.yaml``."""
    return yaml.safe_load((TRAINING / f"{name}.yaml").read_text(encoding="utf-8"))


def _build(kind: type, values: Any, where: str) -> Any:
    if not isinstance(values, dict):
        raise ConfigError(f"{where} must be a mapping")
    fields = {f.name: f for f in dataclasses.fields(kind)}
    unknown = sorted(set(values) - set(fields))
    if unknown:
        raise ConfigError(f"{where}: unknown setting {', '.join(unknown)}")
    checked = {}
    for key, value in values.items():
        default = fields[key].default
        if isinstance(default, tuple):
            value = tuple(value)
        elif isinstance(default, float) and isinstance(value, int | str):
            try:
                value = float(value)  # YAML reads 1e-4 as text
            except ValueError as error:
                raise ConfigError(f"{where}.{key}: `{value}` is not a number") from error
        checked[key] = value
        wanted = type(default)
        if wanted in (bool, int, float, str) and type(value) is not wanted:
            raise ConfigError(f"{where}.{key} must be a {wanted.__name__}, not `{value}`")
    return kind(**checked)


def load(path: Path) -> Config:
    """Read a run configuration and check every setting that can be checked without a GPU."""
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict):
        raise ConfigError(f"{path} must be a mapping")
    values = {"name": path.stem, "model": registry("models")["default"], **values}
    for section, kind in (("method", Method), ("training", Training), ("evaluation", Evaluation)):
        if section in values:
            values[section] = _build(kind, values[section], section)
    config: Config = _build(Config, values, str(path))
    validate(config)
    return config


def validate(config: Config) -> None:
    models, datasets = registry("models")["models"], registry("datasets")
    if config.model not in models:
        raise ConfigError(f"unknown model `{config.model}`; have: {', '.join(models)}")
    roles = (
        ("train", (config.train_data,)),
        ("dev", config.evaluation.dev),
        ("test", config.evaluation.test),
    )
    for role, names in roles:
        for name in names:
            if name not in datasets:
                raise ConfigError(f"unknown dataset `{name}`; have: {', '.join(datasets)}")
            if datasets[name]["use"] != role:
                use = datasets[name]["use"]
                raise ConfigError(f"`{name}` is a {use} set and cannot be used as {role}")
    method, training, evaluation = config.method, config.training, config.evaluation
    if method.source not in ("reference", "self"):
        raise ConfigError("method.source must be reference or self")
    if method.keep not in ("all", "passing"):
        raise ConfigError("method.keep must be all or passing")
    if method.source == "reference" and (method.keep != "all" or method.rounds != 1):
        raise ConfigError("method.keep and method.rounds only apply to source: self")
    for label, value in {
        "limit": 1 if config.limit is None else config.limit,
        "method.rounds": method.rounds,
        "method.samples": method.samples,
        "training.epochs": training.epochs,
        "training.learning_rate": training.learning_rate,
        "training.batch_size": training.batch_size,
        "training.accumulation": training.accumulation,
        "training.lora_rank": training.lora_rank,
        "evaluation.samples": evaluation.samples,
        "evaluation.batch_size": evaluation.batch_size,
    }.items():
        if value <= 0:
            raise ConfigError(f"{label} must be positive")
    if evaluation.temperature == 0 and evaluation.samples > 1:
        raise ConfigError("evaluation.temperature 0 always gives one answer; set samples to 1")
    if method.source == "self" and method.temperature <= 0:
        raise ConfigError("method.temperature must be positive to sample training data")


def shrink(config: Config) -> Config:
    """The same run cut down until it only proves that every stage works."""
    return dataclasses.replace(
        config,
        limit=8,
        method=dataclasses.replace(config.method, samples=2, rounds=min(config.method.rounds, 2)),
        training=dataclasses.replace(config.training, max_steps=2, batch_size=2, accumulation=1),
        evaluation=dataclasses.replace(
            config.evaluation,
            samples=1 if config.evaluation.temperature == 0 else 2,
            max_new_tokens=192,
            batch_size=4,
        ),
    )
