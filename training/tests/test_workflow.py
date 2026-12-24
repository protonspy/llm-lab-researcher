import contextlib
import json
import subprocess
import sys
import types

import pytest

import training_lab
from training_lab import cli, loop, problems, report, sandbox
from training_lab.config import TRAINING, Config, ConfigError, Method, load, registry, shrink


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# Configuration


@pytest.mark.parametrize(
    "path", sorted((TRAINING / "configs").glob("*.yaml")), ids=lambda p: p.stem
)
def test_templates_are_valid_and_use_the_default_family(path):
    config = load(path)
    assert config.name == path.stem
    assert registry("models")["models"][config.model]["id"].startswith("Qwen/Qwen2.5-Coder-")


def test_an_empty_config_gets_the_default_model(tmp_path):
    assert load(write(tmp_path / "a.yaml", "limit: 4")).model == registry("models")["default"]


def test_every_model_and_dataset_is_pinned_to_a_commit():
    entries = [*registry("models")["models"].values(), *registry("datasets").values()]
    assert all(len(entry["revision"]) == 40 for entry in entries)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("model: gpt2", "unknown model"),
        ("train_data: humaneval", "is a test set and cannot be used as train"),
        ("evaluation: {dev: [humaneval]}", "is a test set and cannot be used as dev"),
        ("evaluation: {test: [mbpp-validation]}", "is a dev set and cannot be used as test"),
        ("training: {learning_rte: 1}", "unknown setting learning_rte"),
        ("training: {batch_size: 1.5}", "must be a int"),
        ("training: {learning_rate: fast}", "is not a number"),
        ("method: {source: teacher}", "reference or self"),
        ("method: {rounds: 3}", "only apply to source: self"),
        ("method: {source: self, temperature: 0}", "must be positive to sample"),
        ("evaluation: {temperature: 0}", "set samples to 1"),
        ("limit: 0", "limit must be positive"),
        ("- a", "must be a mapping"),
    ],
)
def test_bad_settings_are_refused(tmp_path, text, message):
    with pytest.raises(ConfigError, match=message):
        load(write(tmp_path / "a.yaml", text))


def test_scientific_notation_is_read_as_a_number(tmp_path):
    config = load(write(tmp_path / "a.yaml", "training: {learning_rate: 1e-4}"))
    assert config.training.learning_rate == 1e-4


# Problems


MBPP = {
    "task_id": 7,
    "text": "Add two numbers.",
    "code": "def add(a, b):\r\n    return a + b",
    "test_list": ["assert add(1, 2) == 3"],
    "test_setup_code": "import math",
}
HUMANEVAL = {
    "task_id": "HumanEval/0",
    "prompt": 'from typing import List\n\ndef first(x: List[int]) -> int:\n    """First."""\n',
    "canonical_solution": "    return x[0]\n",
    "test": "def check(candidate):\n    assert candidate([4, 5]) == 4",
    "entry_point": "first",
}


@pytest.mark.parametrize("problem", [problems.from_mbpp(MBPP), problems.from_humaneval(HUMANEVAL)])
def test_references_pass_and_wrong_answers_fail(problem):
    exec(problem.program(problem.reference), {})  # noqa: S102
    with pytest.raises((AssertionError, NameError, TypeError)):
        exec(problem.program("def first(x): return None\ndef add(a, b): return 0"), {})  # noqa: S102


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        ("Sure:\n```python\nx = 1\n```\nDone\n```python\ny\n```", "x = 1"),
        ("```\nx = 1\n```", "x = 1"),
        ("```python\nx = 1", "x = 1"),
        ("x = 1\n", "x = 1"),
        ("```python\ns = '```'\n```", "s = '```'"),
    ],
)
def test_extract_code(answer, code):
    assert problems.extract_code(answer) == code


def test_shape_ignores_layout_and_survives_broken_code():
    assert problems.shape("x=1 # a") == problems.shape("x = 1")
    assert problems.shape("x = 1") != problems.shape("x = 2")
    assert problems.shape("def (") == "def ("


def test_overlap_is_refused_even_under_another_id():
    train = problems.from_mbpp(MBPP)
    same = problems.from_mbpp({**MBPP, "task_id": 99, "text": "add  TWO numbers"})
    with pytest.raises(ConfigError, match="mbpp/99"):
        problems.check_overlap([train], [same])
    problems.check_overlap([train], [problems.from_humaneval(HUMANEVAL)])


# Sandbox


def docker_ready():
    try:
        done = subprocess.run(
            ["docker", "image", "inspect", sandbox.IMAGE], capture_output=True, timeout=20
        )
        return done.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@pytest.mark.skipif(not docker_ready(), reason="Docker or the sandbox image is not available")
def test_sandbox_contains_what_it_runs(monkeypatch):
    monkeypatch.setattr(sandbox, "TIMEOUT", 3)
    sandbox.check_ready()
    hostile = {
        "early exit": "import os; os._exit(0)",
        "network": "import urllib.request as u; u.urlopen('https://example.org', timeout=3)",
        "write outside": "open('/etc/x', 'w')",
        "endless": "while True: pass",
        "memory": "x = 'a' * (3 << 30)",
        "syntax": "def (",
        "endless output": "while True: print('x' * 100000)",
        "null byte": "x = '\0'",
    }
    assert sandbox.run_programs(list(hostile.values())) == [False] * len(hostile)
    # Programs that leave processes behind must not starve the ones judged after them.
    leaver = "import subprocess, sys\nfor _ in range(20):\n    subprocess.Popen(['sleep', '60'])"
    assert sandbox.run_programs([leaver] * 20) == [True] * 20
    assert sandbox.run_programs(["print('noise')", "open('/tmp/x', 'w').write('ok')"]) == [True] * 2


def test_a_batch_without_verdicts_is_judged_again(monkeypatch):
    monkeypatch.delenv("SANDBOX", raising=False)
    monkeypatch.setattr(sandbox.time, "sleep", lambda seconds: None)
    tries = []

    def start(command, **_):
        tries.append(command)
        if len(tries) < 3:
            raise subprocess.CalledProcessError(125, "docker")
        return subprocess.CompletedProcess(command, 0, "[true]")

    monkeypatch.setattr(sandbox.subprocess, "run", start)
    assert sandbox.run_programs(["x = 1"]) == [True]
    monkeypatch.setattr(sandbox, "TRIES", 1)
    tries.clear()
    with pytest.raises(subprocess.CalledProcessError):
        sandbox.run_programs(["x = 1"])


def test_a_missing_docker_is_reported_before_training(monkeypatch):
    monkeypatch.setattr(sandbox, "COMMAND", ["no-such-program"])
    with pytest.raises(ConfigError, match="is Docker started"):
        sandbox.check_ready()


# The loop, with the GPU replaced by a script


class Fake:
    """Stands in for ``modeling``: records calls and answers from a script."""

    def __init__(self):
        self.trained = []
        self.loads = []

    def require_gpu(self):
        return "fake"

    def load_tokenizer(self, config):
        return None

    @contextlib.contextmanager
    def loaded(self, config, adapter, trainable=False):
        self.loads.append(adapter.name if adapter else None)
        yield None

    def sample(self, model, tokenizer, prompts, *, samples, **_):
        answer = types.SimpleNamespace
        group = [
            answer(text="good", tokens=3, finished=True),
            answer(text="bad", tokens=5, finished=True),
            answer(text="good but cut", tokens=9, finished=False),
        ]
        return [group[:samples] for _ in prompts]

    def fine_tune(self, config, tokenizer, pairs, *, start, output, seed):
        self.trained.append((start.name if start else None, [text for _, text in pairs]))
        return 0.5


@pytest.fixture
def lab(monkeypatch, tmp_path):
    fake = Fake()
    monkeypatch.setitem(sys.modules, "training_lab.modeling", fake)
    monkeypatch.setattr(training_lab, "modeling", fake, raising=False)
    monkeypatch.setattr(loop, "REPOSITORY", tmp_path)
    monkeypatch.setattr(cli, "REPOSITORY", tmp_path)
    monkeypatch.setattr(loop, "check_ready", lambda: None)
    monkeypatch.setattr(loop, "run_programs", lambda programs: ["good" in p for p in programs])

    def load_problems(name, limit=None):
        return [problems.Problem(f"{name}/{i}", f"{name} {i}", "ref", ("", "")) for i in range(2)]

    monkeypatch.setattr(loop, "load_problems", load_problems)
    write(tmp_path / "experiments" / "demo" / "README.md", "plan")
    return types.SimpleNamespace(fake=fake, root=tmp_path, folder=tmp_path / "experiments" / "demo")


def run(lab, method, name="a", **options):
    write(lab.folder / f"{name}.yaml", json.dumps({"method": method, **options}))
    code = cli.main(["run", str(lab.folder / f"{name}.yaml")])
    path = lab.folder / "results" / f"{name}-s0.json"
    return code, json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def test_reference_training_uses_the_solutions(lab):
    code, result = run(lab, {"source": "reference"})
    assert code == 0
    assert lab.fake.trained == [(None, ["```python\nref\n```"] * 2)]
    assert [r["round"] for r in result["rounds"]] == [0, 1]
    assert result["test"].keys() == {"before", "after"}


def test_unfiltered_self_distillation_keeps_wrong_answers_but_not_cut_ones(lab):
    _, result = run(lab, {"source": "self", "samples": 3})
    assert lab.fake.trained == [(None, ["good", "bad"] * 2)]
    assert result["rounds"][1]["teacher"]["pass_rate"] == pytest.approx(0.6667)
    assert result["rounds"][1]["teacher"]["cut_off"] == pytest.approx(0.3333)


def test_filtered_self_distillation_keeps_only_passing_answers(lab):
    run(lab, {"source": "self", "samples": 3, "keep": "passing"})
    assert lab.fake.trained == [(None, ["good"] * 2)]


@pytest.mark.parametrize(
    ("restart", "starts"), [(False, [None, "round1", "round2"]), (True, [None, None, None])]
)
def test_rounds_continue_or_start_fresh(lab, restart, starts):
    run(lab, {"source": "self", "rounds": 3, "restart": restart})
    assert [start for start, _ in lab.fake.trained] == starts
    # Whatever the student starts from, round n is taught by the model of round n - 1.
    samplers = [name for name in lab.fake.loads if name][:4]
    assert samplers == ["round1", "round1", "round2", "round2"]


def test_a_result_is_never_overwritten(lab, capsys):
    assert run(lab, {})[0] == 0
    assert run(lab, {})[0] == 1
    assert "exists; use another seed" in capsys.readouterr().err


def test_a_run_needs_a_plan_and_an_experiment(lab, tmp_path, capsys):
    (lab.folder / "README.md").unlink()
    assert run(lab, {})[0] == 1
    assert "write the plan first" in capsys.readouterr().err
    assert cli.main(["run", str(write(tmp_path / "x.yaml", "{}"))]) == 1
    assert "belongs to an experiment" in capsys.readouterr().err


def test_smoke_runs_anywhere_and_leaves_no_result(lab, tmp_path):
    assert cli.main(["run", str(write(tmp_path / "x.yaml", "{}")), "--smoke"]) == 0
    result = json.loads((tmp_path / ".lab" / "smoke" / "x-s0.json").read_text(encoding="utf-8"))
    assert result["smoke"] is True
    assert not (lab.folder / "results").exists()


def test_shrink_keeps_the_method():
    config = Config("a", "0.5b", method=Method(source="self", keep="passing", rounds=5))
    small = shrink(config)
    assert (small.method.source, small.method.keep, small.method.rounds) == ("self", "passing", 2)
    assert small.training.max_steps == 2


# The report


def result(seed, before, after, **extra):
    numbers = lambda rate: {"humaneval": {"pass_rate": rate, "distinct": 0.5}}  # noqa: E731
    rounds = [{"round": i, "dev": {"dev": {"pass_rate": r}}} for i, r in enumerate((before, after))]
    base = {"name": "a", "seed": seed, "config": {}, "uncommitted_changes": False}
    test = {"before": numbers(before), "after": numbers(after)}
    return {**base, "rounds": rounds, "test": test, **extra}


def test_compare_reports_the_paired_change_and_its_spread():
    text = report.compare({"a": [result(0, 0.5, 0.6), result(1, 0.4, 0.5), result(2, 0.6, 0.7)]})
    assert "| a | 3 | humaneval | 50.0 ± 10.0 | 60.0 ± 10.0 | 10.0 ± 0.0 | 0.50, 0.50 |" in text
    assert "50.0 ± 10.0, 60.0 ± 10.0" in text
    assert "\n- " not in text


def test_compare_leaves_out_results_of_another_form():
    agent = {"name": "b", "seed": 0, "cells": {}}
    text = report.compare({"a": [result(0, 0.5, 0.6)], "b": [agent]})
    assert "b: not in the tables" in text


def test_compare_warns_about_weak_evidence():
    runs = [result(0, 0.5, 0.6), result(1, 0.5, 0.6, config={"x": 1}, uncommitted_changes=True)]
    text = report.compare({"a": runs})
    assert "2 of 3 seeds" in text
    assert "different settings" in text
    assert "cannot be repeated" in text


def test_commands_without_a_gpu(lab, capsys):
    assert cli.main(["models"]) == 0
    assert "* 1.5b-instruct" in capsys.readouterr().out
    assert cli.main(["check", str(TRAINING / "configs" / "sft.yaml")]) == 0
    assert cli.main(["compare", "demo"]) == 1
    run(lab, {})
    assert cli.main(["compare", "demo"]) == 0
    assert "| a | 1 | humaneval |" in capsys.readouterr().out


def test_only_results_may_be_uncommitted(lab):
    def git(*arguments):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.org"]
        subprocess.run(["git", *identity, *arguments], cwd=lab.root, check=True)

    git("init", "-q")
    write(lab.folder / "a.yaml", "{}")
    write(lab.root / ".gitignore", "runs/")
    git("add", ".")
    git("commit", "-qm", "plan")
    path = str(lab.folder / "a.yaml")
    for seed in ("0", "1"):
        assert cli.main(["run", path, "--seed", seed]) == 0
        result = json.loads((lab.folder / "results" / f"a-s{seed}.json").read_text("utf-8"))
        assert result["uncommitted_changes"] is False
        assert len(result["commit"]) == 40
    write(lab.folder / "a.yaml", "limit: 2")
    assert cli.main(["run", path, "--seed", "2"]) == 0
    result = json.loads((lab.folder / "results" / "a-s2.json").read_text("utf-8"))
    assert result["uncommitted_changes"] is True
