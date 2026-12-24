import contextlib
import json
import random
import sys
import types
from pathlib import Path

import pytest

from training_lab import harness, online, problems, serving
from training_lab.config import Config, ConfigError, Evaluation, Method, Search, load, shrink
from training_lab.harness import Verdict
from training_lab.problems import Answer, Problem

RIGHT, WRONG, FOOLED = Verdict(True, True), Verdict(False, False), Verdict(False, True)


def answer(text, finished=True):
    return Answer(f"```python\n{text}\n```\n", 3, finished, (1, 2, 3))


@pytest.fixture
def sandbox(monkeypatch):
    """Judges by reading: ``right`` passes every test and ``fooled`` only the shown one."""
    runs = []

    def run(programs):
        runs.append(programs)
        return ["right" in p or ("fooled" in p and "ALL" not in p) for p in programs]

    monkeypatch.setattr(harness, "run_programs", run)
    return runs


PROBLEM = Problem("p", "Do it.", "right", ("", "ALL"), "SHOWN")


# AceCode


def acecode(number, name="f", **changes):
    return {
        "id": f"oss_{number}",
        "question": f"Question {number}",
        "test_cases": [f"assert {name}({i}) == {i}" for i in range(5)],
        "inferences": [
            {"completion": "```python\nbad\n```", "pass_rate": 0.5},
            {"completion": "```python\ngood\n```", "pass_rate": 1.0},
        ],
        **changes,
    }


def test_acecode_shows_one_test_and_judges_with_all():
    problem = problems.from_acecode(acecode(1))
    assert "assert f(0) == 0" in problem.prompt
    assert "assert f(1)" not in problem.prompt
    assert problem.reference == "good"
    assert "assert f(4) == 4" in problem.program("x")
    assert "assert f(1)" not in problem.public_program("x")


@pytest.mark.parametrize(
    "changes",
    [
        {"test_cases": ["assert f(1) == 1"] * 4},
        {"test_cases": ["assert f(1) == 1"] * 5},
        {"test_cases": [f"assert f{i}(1) == {i}" for i in range(5)]},
        {"test_cases": [f"x = {i}" for i in range(5)]},
        {"inferences": [{"completion": "", "pass_rate": 0.9}]},
    ],
)
def test_acecode_rows_that_cannot_judge_are_dropped(changes):
    assert problems.tested_function(acecode(1)) == "f"
    assert problems.tested_function(acecode(1, **changes)) is None


def test_acecode_parts_share_no_function(monkeypatch):
    monkeypatch.setattr(problems, "ACECODE_PARTS", {"test": 3, "dev": 2})
    rows = [acecode(i, f"f{i % 8}") for i in range(40)]
    parts = {p: problems.split_acecode(rows, p) for p in ("test", "dev", "train")}
    names = {p: {problems.tested_function(r) for r in found} for p, found in parts.items()}
    assert [len(parts["test"]), len(parts["dev"])] == [3, 2]
    assert len(names["test"]) == 3
    assert not names["train"] & (names["test"] | names["dev"])
    assert not names["test"] & names["dev"]
    assert len(parts["train"]) == 40 - 5 * 5


def test_acecode_can_be_cut_to_problems_that_other_models_solve_sometimes():
    def row(number, solved):
        rates = [1.0] * solved + [0.5] * (10 - solved)
        return acecode(number, f"f{number}", inferences=[{"pass_rate": r} for r in rates])

    rows = [row(number, solved) for number, solved in enumerate((1, 3, 5, 6, 9))]
    kept = problems.split_acecode(rows, "test", (0.3, 0.6))
    assert {r["id"] for r in kept} == {"oss_1", "oss_2", "oss_3"}
    assert len(problems.split_acecode(rows, "test")) == 5


# The harness


def test_judge_runs_each_program_once_and_tells_shown_tests_apart(sandbox):
    answers = [[answer("right"), answer("right"), answer("fooled"), answer("wrong")]]
    assert harness.judge([PROBLEM], answers) == [[RIGHT, RIGHT, FOOLED, WRONG]]
    assert [len(programs) for programs in sandbox] == [6]


def runs(code):
    names = {}
    exec(harness.mend(code), names)  # noqa: S102
    return names


def test_mending_imports_what_type_hints_need_and_drops_the_answers_own_tests():
    code = "LIMIT = 2\ndef f(xs: List[int]) -> int:\n    return LIMIT\n"
    assert runs(code)["f"]([]) == 2
    assert runs(code + "def check():\n    assert f([]) == 3\ncheck()")["f"]([]) == 2
    assert runs(code + "x = f([])\nassert x == 3\nprint(x)")["f"]([]) == 2
    assert runs(code + "assert f([1, 2")["f"]([]) == 2
    assert runs("from __future__ import annotations\n" + code)["f"]([]) == 2


def test_mending_changes_no_function_and_survives_what_is_not_code():
    wrong = "def f(x):\n    return x + 1"
    assert harness.mend(wrong).endswith(wrong)
    assert harness.mend("def (") == "def ("


def test_mended_answers_are_judged_beside_the_original_ones(monkeypatch):
    monkeypatch.setattr(harness, "run_programs", lambda ps: ["from typing" in p for p in ps])
    group = [[answer("def f(): pass")]]
    assert harness.judge([PROBLEM], group) == [[Verdict(False, False)]]
    ((verdict,),) = harness.judge([PROBLEM], group, mending=True)
    assert verdict == Verdict(False, False, True, True)
    assert harness.pick([verdict]) is False
    assert harness.pick([verdict], mended=True) is True


def test_pick_trusts_only_the_shown_tests():
    assert harness.pick([WRONG, RIGHT]) is True
    assert harness.pick([FOOLED, RIGHT]) is False
    assert harness.pick([WRONG, WRONG]) is False


def test_summary_scores_the_model_and_the_harness_apart():
    answers = [[answer("a"), answer("b", False), answer("c"), answer("d")]]
    scores = harness.summarise([PROBLEM], answers, [[WRONG, RIGHT, FOOLED, RIGHT]], 2)
    assert (scores["pass_rate"], scores["picked"], scores["solved_by_any"]) == (0.5, 0.5, 1.0)
    assert scores["cut_off"] == 0.25


@pytest.mark.parametrize("repair", [True, False])
def test_retries_spend_the_same_calls_and_differ_only_in_what_is_shown(sandbox, repair):
    asked = []

    def draw(prompts, samples):
        asked.append((prompts, samples))
        first = len(asked) == 1
        return [[answer("wrong" if first else "right")] * samples for _ in prompts]

    assert harness.retry([PROBLEM], "", draw, 2, 3, repair) == [True]
    assert sum(len(prompts) * samples for prompts, samples in asked) == 5
    assert all(("earlier answer" in prompt) == repair for prompt in asked[1][0])


# What is learned


def test_group_weights_push_both_ways_and_vanish_without_contrast():
    weights = online.weigh([True, False, False, False], "group")
    assert weights[0] > 0 > weights[1]
    assert sum(weights) == pytest.approx(0)
    assert online.weigh([True, True], "group") == [0.0, 0.0]
    assert online.weigh([True, False], "passing") == [1.0, 0.0]


def test_verdict_kinds():
    dice = random.Random(0)  # noqa: S311
    group, whole = [RIGHT, FOOLED, WRONG, WRONG], [answer("a")] * 4
    assert online.accepted(group, whole, "tests", dice) == [True, False, False, False]
    assert online.accepted(group, whole, "shown", dice) == [True, True, False, False]
    dealt = [online.accepted(group, whole, "shuffled", dice) for _ in range(40)]
    assert all(sum(marks) == 1 for marks in dealt)
    assert len({tuple(marks) for marks in dealt}) == 4


def test_an_answer_cut_off_counts_as_wrong_except_after_mending_and_in_the_placebo():
    dice = random.Random(0)  # noqa: S311
    mended = Verdict(True, True, True, True)
    group, answers = [mended, mended, WRONG, WRONG], [answer("a", False), *[answer("b")] * 3]
    assert online.accepted(group, answers, "tests", dice) == [False, True, False, False]
    assert online.accepted(group, answers, "shown", dice) == [False, True, False, False]
    assert online.accepted(group, answers, "mended", dice) == [True, True, False, False]
    dealt = [online.accepted(group, answers, "shuffled", dice) for _ in range(400)]
    assert all(sum(marks) == 1 for marks in dealt)
    assert 70 < sum(marks[0] for marks in dealt) < 130


class FakeServer:
    def encode(self, prompt):
        return [len(prompt)]


@pytest.fixture
def modeling(monkeypatch):

    import training_lab

    def lesson(prompt, ids, weight=1.0, hint=None):
        return types.SimpleNamespace(prompt=prompt, answer=ids, weight=weight, hint=hint)

    fake = types.SimpleNamespace(Lesson=lesson)
    monkeypatch.setitem(sys.modules, "training_lab.modeling", fake)
    monkeypatch.setattr(training_lab, "modeling", fake, raising=False)


def teach(group, marks, learn):
    return online.lessons(FakeServer(), [PROBLEM], [group], [marks], learn)


def test_an_answer_cut_off_is_never_a_hint_and_never_gets_one(modeling):
    assert teach([answer("a", False), answer("b")], [True, False], "hint") == []
    assert teach([answer("a", False), answer("b")], [False, True], "hint") == []


def test_an_answer_is_never_its_own_hint(modeling):
    assert teach([answer("a"), answer("b")], [False, False], "hint") == []
    found = teach([answer("a"), answer("b")], [True, False], "hint")
    assert len(found) == 1
    assert found[0].hint != found[0].prompt


# The search


def test_blind_and_informed_proposals_differ_only_in_the_evidence():
    failures = [(PROBLEM, "bad code"), (PROBLEM, "worse code")]
    blind = online.propose("blind", "Be careful.", 0.5, failures)
    informed = online.propose("informed", "Be careful.", 0.5, failures)
    assert "bad code" in informed
    assert "50%" in informed
    assert "wrong" not in blind.lower()
    assert blind.splitlines()[0] == informed.splitlines()[0]
    assert blind.splitlines()[-1] == informed.splitlines()[-1]


@pytest.mark.parametrize(
    ("reply", "instruction"),
    [
        ('"Handle empty input."', "Handle empty input."),
        ("**New instruction:** Handle\n empty input.", "Handle empty input."),
        ("```python\nx\n```", ""),
        ("def f(): pass", ""),
    ],
)
def test_clean(reply, instruction):
    assert online.clean(reply) == instruction


# The server


def test_paths_are_given_as_the_server_sees_them():
    assert serving.server_path(Path("D:\\a\\b c")) == "/mnt/d/a/b c"


def test_answers_come_back_in_order_and_whole(monkeypatch):
    server = serving.Server(None)
    monkeypatch.setattr(serving, "CHUNK", 2)
    monkeypatch.setattr(server, "encode", lambda prompt: [int(prompt)])

    def call(path, body, tries):
        choices = [
            {"index": i, "text": f"{ids[0]}", "token_ids": [i], "finish_reason": "stop"}
            for i, ids in enumerate([ids for ids in body["prompt"] for _ in range(body["n"])])
        ]
        return {"choices": choices[::-1]}

    monkeypatch.setattr(server, "_call", call)
    options = {"samples": 2, "temperature": 1, "top_p": 1, "max_new_tokens": 9}
    groups = server.sample([str(i) for i in range(5)], **options)
    assert [[a.text for a in group] for group in groups] == [[str(i)] * 2 for i in range(5)]
    monkeypatch.setattr(server, "_call", lambda path, body, tries: {"choices": []})
    with pytest.raises(ConfigError, match="wrong number"):
        server.sample(["1"], **options)


def test_a_missing_server_is_reported():
    with pytest.raises(ConfigError, match=r"serve/start\.sh"):
        serving.Server(None, "http://127.0.0.1:9").check("m")


def test_a_connection_that_breaks_is_tried_again_and_a_refusal_is_not(monkeypatch):
    server, seen = serving.Server(None), []
    monkeypatch.setattr(serving.time, "sleep", lambda seconds: None)

    def send(path, body):
        seen.append(path)
        if len(seen) < 3:
            raise serving.Unreachable("gone")
        return "ok"

    monkeypatch.setattr(server, "_send", send)
    assert server._call("/x", {}, tries=3) == "ok"

    def refuse(path, body):
        seen.append(path)
        raise ConfigError("too long")

    seen.clear()
    monkeypatch.setattr(server, "_send", refuse)
    with pytest.raises(ConfigError, match="too long"):
        server._call("/x", {}, tries=3)
    assert len(seen) == 1


def test_a_prompt_that_does_not_fit_is_found_before_the_run(monkeypatch):
    server = serving.Server(None)
    monkeypatch.setattr(server, "_call", lambda path: {"data": [{"max_model_len": 100}]})
    monkeypatch.setattr(server, "encode", lambda prompt: [0] * len(prompt))
    server.check_room(["a" * 60, "b"], 40)
    with pytest.raises(ConfigError, match="61 tokens and needs 40 more"):
        server.check_room(["b", "a" * 61], 40)


def test_the_server_must_hold_the_model_being_trained(monkeypatch):
    server = serving.Server(None)
    reply = {"data": [{"id": "base", "root": "other"}]}
    monkeypatch.setattr(server, "_call", lambda path: reply)
    with pytest.raises(ConfigError, match="holds other"):
        server.check("wanted")


# Settings


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("method: {source: self, steps: 3}", "only applies to source: online"),
        ("method: {source: online, learn: x}", "passing, group, hint or repair"),
        ("method: {source: online, verdict: x}", "tests, shown, shuffled or mended"),
        ("search: {propose: x}", "informed, blind or list"),
        ("search: {propose: blind, data: acecode-test}", "cannot be used to choose"),
        ("four_bit: true\nmethod: {source: online}", "four_bit is not supported"),
    ],
)
def test_bad_online_settings_are_refused(tmp_path, text, message):
    path = tmp_path / "a.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load(path)


def test_smoke_keeps_the_arm_and_shortens_it():
    method = Method(source="online", steps=64, learn="group", verdict="shuffled")
    small = shrink(Config("a", "0.5b", method=method)).method
    assert (small.steps, small.learn, small.verdict) == (2, "group", "shuffled")


# A whole search, with the model and the sandbox replaced


def test_a_lucky_measurement_does_not_decide_a_search(monkeypatch, tmp_path, sandbox):
    """The incumbent is measured again each round, and instructions are compared by their mean."""
    luck = iter([0.2, 0.9, 0.3, 0.4, 0.1])  # start; candidate and start; candidate and incumbent
    dev = [Problem(f"q{i}", f"q{i}", "", ("", "ALL"), "S") for i in range(10)]

    class Scripted(FakeServer):
        def sample(self, prompts, **options):
            rate = next(luck)
            return [
                [answer("right" if i < 10 * rate else "wrong")] * options["samples"]
                for i in range(len(prompts))
            ]

    monkeypatch.setattr(
        online, "prepare", lambda c, s: (None, Scripted(), {"d": dev}, {"t": dev}, {})
    )
    monkeypatch.setattr(online, "load_problems", lambda *a: dev)
    names = iter(["first", "second"])
    monkeypatch.setattr(online, "invent", lambda *a: [next(names)])
    monkeypatch.setattr(online.Bench, "full", lambda *a, **k: {"test": {}})
    config = Config(
        "a",
        "0.5b",
        search=Search(propose="blind", rounds=2, candidates=1),
    )
    places = online.Places(tmp_path / "w", tmp_path / "r.json")
    result = online.execute_search(config, 0, places, False, tmp_path)
    assert [h["kept"] for h in result["search"]] == ["first", "first"]
    assert result["search"][1]["tried"] == {"second": [0.4], "first": [0.9, 0.1]}
    assert json.loads(places.result.read_text(encoding="utf-8"))["instruction"] == "first"


# Scoring


class Warm(FakeServer):
    """Right more often when cold for one answer; every request is remembered."""

    def __init__(self):
        self.asked = []

    def sample(self, prompts, **options):
        self.asked.append((prompts, options))
        good = 3 if options["temperature"] < 0.5 else 2
        return [
            [answer("right" if i < good else "wrong") for i in range(options["samples"])]
            for _ in prompts
        ]


def bench(tmp_path, shared=""):
    settings = Evaluation(temperatures=(0.2, 1.0), samples=4, picks=8)
    config = Config("a", "0.5b", evaluation=settings)
    return online.Bench(Warm(), config, tmp_path, shared)


def test_the_temperature_is_chosen_on_dev_and_the_harness_scored_beside(sandbox, tmp_path):
    scored = bench(tmp_path, "Be brief.")
    result = scored.full({"d": [PROBLEM] * 2}, {"t": [PROBLEM] * 3, "u": [PROBLEM]})
    assert list(result["test"]) == ["t", "u", "t with harness"]
    assert result["test"]["t"]["single"]["temperature"] == 0.2
    assert result["test"]["t"]["single"]["passes"] == [3, 3, 3]
    assert result["test"]["t"]["several"]["samples"] == 8
    assert result["test"]["t"]["several"]["chosen"] == [1, 1, 1]
    told = [prompts[0].endswith("Be brief.") for prompts, _ in scored.server.asked]
    assert told == [False] * 6 + [True] * 2


def test_problems_within_reach_are_counted_at_the_temperature_that_reaches_most(
    monkeypatch, tmp_path
):
    scored = bench(tmp_path)
    curve = {0.2: (0.9, 0.5), 1.0: (0.3, 0.8)}

    def score(problems, samples, heat, *_):
        best, reach = curve[heat]
        return {"temperature": heat, "pass_rate": best, "picked": best, "mended_solved": reach}

    monkeypatch.setattr(online.Bench, "score", lambda self, *a: score(*a))
    monkeypatch.setattr(online, "brief", lambda scores: "")
    found = scored.full({"d": [PROBLEM]}, {"t": [PROBLEM]})["test"]["t"]
    assert [found[k]["temperature"] for k in ("single", "several", "wide")] == [0.2, 0.2, 1.0]


def test_an_empty_harness_is_refused(tmp_path):
    (tmp_path / "words.txt").write_text(" \n", encoding="utf-8")
    config = Config("a", "0.5b", harness="words.txt")
    with pytest.raises(online.ConfigError, match="empty"):
        online.shared_instruction(config, tmp_path)


def test_a_pilot_never_touches_a_test_set(sandbox, tmp_path):
    scored = bench(tmp_path, "Be brief.")
    assert scored.full({"d": [PROBLEM]}, {})["test"] == {}
    assert len(scored.server.asked) == 2


# Training step by step


class Recorder:
    def __init__(self, *_):
        self.saved = []

    def step(self, lessons):
        return {"used": len(lessons)}

    def save(self, folder):
        self.saved.append(folder.name)


def test_training_scores_its_stages_and_learns_without_the_instruction(
    modeling, monkeypatch, tmp_path, sandbox
):
    learner, seen = Recorder(), []
    fake = sys.modules["training_lab.modeling"]
    fake.loaded = lambda *_: contextlib.nullcontext()
    fake.Learner = lambda *_: learner
    fake.torch = types.SimpleNamespace(cuda=types.SimpleNamespace(max_memory_allocated=lambda: 0))
    server = Warm()
    server.load = lambda name, folder: None
    lessons = online.lessons
    monkeypatch.setattr(online, "lessons", lambda *a: seen.extend(lessons(*a)) or [])
    method = Method(source="online", steps=3, prompts=2, samples=2, stages=(2,))
    config, record, scored = Config("a", "0.5b", method=method), {"steps": []}, []
    train = [Problem(str(i), f"q{i}", "", ("", "ALL"), "S") for i in range(6)]
    online.train_online(
        config, 0, fake, server, train, tmp_path, record, "n", "Be brief.", scored.append
    )
    assert scored == [2, 3]
    assert learner.saved == ["adapter", "adapter-2", "adapter-3"]
    assert [options["adapter"] for _, options in server.asked] == [None, "n", "n"]
    assert all(p.endswith("Be brief.") for prompts, _ in server.asked for p in prompts)
    assert {lesson.prompt[0] for lesson in seen} == {len("q0")}
