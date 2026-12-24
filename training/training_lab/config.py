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
    # The rest is for ``source: online``, which takes one training step per batch of fresh samples.
    # With ``steps: 0`` nothing is trained and the starting model is only measured.
    steps: int = 0
    prompts: int = 16
    # passing: imitate the accepted answers. group: also move away from the rejected ones (GRPO).
    # hint: imitate the starting model that was shown an accepted answer (self-distillation).
    # repair: imitate what ``agent.teacher`` made of the failed programs, where that passes.
    learn: str = "passing"
    # Who accepts an answer. tests: all of its tests. shown: only the tests in the prompt, which the
    # model can run by itself. shuffled: verdicts dealt out at random within each problem.
    # mended: all tests, after the code part of the harness has gone over the answer.
    verdict: str = "tests"
    # False samples from the starting model at every step instead of the one being trained.
    refresh: bool = True
    # True draws the samples with the harness instruction in the prompt and learns them without it,
    # which moves what the instruction does into the weights.
    instructed: bool = False
    # Steps after which the model is scored on the way, besides the end.
    stages: tuple[int, ...] = ()


@dataclass(frozen=True)
class Search:
    """A search for a better instruction, the part of the harness that is written in words.

    ``propose: informed`` lets the model see the score and two failures of the current instruction,
    ``blind`` only the instruction, and ``list`` draws from a file written beforehand.
    """

    propose: str = ""
    rounds: int = 4
    candidates: int = 5
    samples: int = 4
    temperature: float = 0.8
    data: str = "acecode-select"
    written: str = "instructions.txt"
    # Rounds after which the instruction kept so far is scored, besides the end.
    stages: tuple[int, ...] = ()
    # Adapters, as paths from the experiment folder in which ``{seed}`` is filled in; empty means
    # the starting model.
    proposer: str = ""
    solver: str = ""


@dataclass(frozen=True)
class Agent:
    """A coding agent that works in a harness, and the rounds that improve one or both.

    A round makes ``edits`` tries at a better harness and then ``method.steps`` training steps, so
    either half can be left out. Testing one edit costs ``screen`` attempts for the current harness
    and for each candidate, and ``confirm`` for the current one and the best candidate.
    """

    calls: int = 0  # calls that one attempt may use; 0 means that the run is not about an agent
    rounds: int = 0
    edits: int = 0
    # informed: the editor sees the score and two failures. blind: only the settings.
    editor: str = "informed"
    candidates: int = 3
    screen: int = 64
    confirm: int = 128
    # A larger model, from ``teachers`` in models.yaml, that repairs the programs that failed. What
    # it is asked is not counted as attempts, but kept apart in the result.
    teacher: str = ""
    # Also compare this many edits by the trained model with as many by the starting one.
    swap: int = 0
    # Also score the final model with this many calls an attempt and no other change.
    more: int = 0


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
    # For runs that sample from the server: every model is scored at the one of these temperatures
    # that suits it best on the first development set. Empty means ``temperature`` alone.
    temperatures: tuple[float, ...] = ()
    # The harness being scored hands in one of this many answers, chosen by the shown tests.
    picks: int = 8
    # Also compare asking again with showing the model its own failed answer.
    retries: bool = False


@dataclass(frozen=True)
class Config:
    name: str
    model: str
    train_data: str = "mbpp-train"
    limit: int | None = None
    four_bit: bool = False
    # A file beside the config that lists the training problems to use, as ``train band`` writes it.
    band: str = ""
    # A file beside the config with one instruction. Models are then scored with it as well.
    harness: str = ""
    method: Method = field(default_factory=Method)
    search: Search = field(default_factory=Search)
    agent: Agent = field(default_factory=Agent)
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
    sections = {
        "method": Method,
        "search": Search,
        "agent": Agent,
        "training": Training,
        "evaluation": Evaluation,
    }
    for section, kind in sections.items():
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
    if method.source not in ("reference", "self", "online"):
        raise ConfigError("method.source must be online, reference or self")
    if method.learn not in ("passing", "group", "hint", "repair"):
        raise ConfigError("method.learn must be passing, group, hint or repair")
    if method.verdict not in ("tests", "shown", "shuffled", "mended"):
        raise ConfigError("method.verdict must be tests, shown, shuffled or mended")
    if method.steps and method.source != "online":
        raise ConfigError("method.steps only applies to source: online")
    if method.source == "online" and config.four_bit:
        raise ConfigError("four_bit is not supported with source: online")
    if method.instructed and not config.harness:
        raise ConfigError("method.instructed needs the instruction in `harness`")
    search = config.search
    if search.propose not in ("", "informed", "blind", "list"):
        raise ConfigError("search.propose must be informed, blind or list")
    if search.propose and datasets.get(search.data, {}).get("use") != "dev":
        raise ConfigError(f"`{search.data}` cannot be used to choose an instruction")
    agent = config.agent
    if agent.editor not in ("informed", "blind"):
        raise ConfigError("agent.editor must be informed or blind")
    if agent.calls and (
        (method.source, method.verdict) != ("online", "tests")
        or method.learn not in ("group", "repair")
    ):
        raise ConfigError(
            "an agent needs method.source online, learn group or repair and verdict tests"
        )
    if (method.learn == "repair") != bool(agent.teacher):
        raise ConfigError("method.learn repair and agent.teacher need each other")
    teachers = registry("models")["teachers"]
    if agent.teacher and agent.teacher not in teachers:
        raise ConfigError(f"unknown teacher `{agent.teacher}`; have: {', '.join(teachers)}")
    if not agent.calls and agent != Agent():
        raise ConfigError("agent.calls must be set for the other agent settings to apply")
    if agent.calls and (search.propose or config.harness or method.stages):
        raise ConfigError("search, harness and method.stages do not apply to an agent")
    if min(agent.calls, agent.rounds, agent.edits, agent.swap, agent.more) < 0:
        raise ConfigError("agent settings cannot be negative")
    if agent.candidates < 1 or agent.screen < 2 or agent.confirm < 2:
        raise ConfigError("agent.candidates must be positive, agent.screen and confirm at least 2")
    if agent.rounds and not agent.edits and not method.steps:
        raise ConfigError("agent.rounds needs agent.edits, method.steps or both")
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
    if method.source != "reference" and method.temperature <= 0:
        raise ConfigError("method.temperature must be positive to sample training data")


def shrink(config: Config) -> Config:
    """The same run cut down until it only proves that every stage works."""
    return dataclasses.replace(
        config,
        limit=8,
        method=dataclasses.replace(
            config.method,
            samples=2,
            rounds=min(config.method.rounds, 2),
            steps=min(config.method.steps, 2),
            stages=(1,) if config.method.stages else (),
            prompts=4,
        ),
        search=dataclasses.replace(
            config.search, rounds=1, candidates=2, samples=2, stages=(), proposer="", solver=""
        ),
        agent=dataclasses.replace(
            config.agent,
            rounds=min(config.agent.rounds, 2),
            candidates=2,
            screen=8,
            confirm=8,
            swap=min(config.agent.swap, 2),
        ),
        training=dataclasses.replace(config.training, max_steps=2, batch_size=2, accumulation=1),
        evaluation=dataclasses.replace(
            config.evaluation,
            samples=1 if config.evaluation.temperature == 0 else 2,
            max_new_tokens=192,
            batch_size=4,
            picks=2,
        ),
    )
