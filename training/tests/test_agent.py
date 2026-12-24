import contextlib
import dataclasses
import json
import random
import sys
import types
from collections import Counter

import pytest

from training_lab import agent, harness
from training_lab.agent import Call, Harness
from training_lab.config import (
    Agent,
    Config,
    ConfigError,
    Evaluation,
    Method,
    load,
    shrink,
    validate,
)
from training_lab.problems import Answer, Problem

PROBLEM = Problem("p", "Do it.", "right", ("", "ALL"), "SHOWN")
HIDDEN = Problem("h", "Do it blind.", "right", ("", "ALL"))


def answer(name, finished=True):
    return Answer(f"```python\ndef {name}(): pass\n```\n", 3, finished, (1, 2, 3))


def call(passed, shown=None):
    return Call("prompt", answer("x"), passed if shown is None else shown, passed)


@pytest.fixture(autouse=True)
def sandbox(monkeypatch):
    """Judges by reading: ``right`` passes every test and ``fooled`` only the shown one."""

    def run(programs):
        return ["right" in p or ("fooled" in p and "ALL" not in p) for p in programs]

    monkeypatch.setattr(harness, "run_programs", run)


def script(*names):
    """A model that gives these programs one after the other, and what it was asked."""
    asked, left = [], iter(names)

    def draw(prompts):
        asked.append(prompts)
        return [answer(next(left)) for _ in prompts]

    return draw, asked


# One attempt


def test_an_attempt_calls_again_only_while_the_shown_test_fails():
    draw, asked = script("wrong", "right", "never")
    ((first, second),) = agent.attempt([PROBLEM], Harness(fresh=4), 4, draw)
    assert (first.shown, second.passed, len(asked)) == (False, True, 2)


def test_an_attempt_ends_when_its_calls_are_used_up():
    draw, asked = script("wrong", "wrong", "right")
    made = agent.attempt([PROBLEM], Harness(fresh=2), 2, draw)
    assert len(asked) == 2
    assert agent.solved(made) == [False]


def test_the_hidden_tests_do_not_tell_the_agent_to_go_on():
    draw, asked = script("fooled", "right")
    made = agent.attempt([PROBLEM], Harness(fresh=4), 4, draw)
    assert len(asked) == 1
    assert made[0][-1].shown
    assert agent.solved(made) == [False]


def test_a_problem_that_shows_no_test_gets_one_call():
    draw, asked = script("wrong", "right")
    made = agent.attempt([HIDDEN], Harness(fresh=4), 4, draw)
    assert len(asked) == 1
    assert agent.solved(made) == [False]


def test_the_harness_cleans_a_program_only_when_told_to(monkeypatch):
    monkeypatch.setattr(harness, "run_programs", lambda ps: ["from typing" in p for p in ps])
    for mend in (True, False):
        draw, _ = script("f")
        made = agent.attempt([PROBLEM], Harness(mend=mend), 1, draw)
        assert agent.solved(made) == [mend]


def test_what_is_asked_follows_the_settings():
    made = [Call("", answer("broken"), False, False)]
    plain = agent.request(PROBLEM, Harness("Be careful."), [])
    assert plain == "Do it.\n\nBe careful."
    assert agent.request(PROBLEM, Harness(fresh=2), made) == "Do it."
    shown = agent.request(PROBLEM, Harness(fresh=1, repair="Think."), made)
    assert "def broken" in shown
    assert "Think." in shown
    told = agent.request(PROBLEM, Harness(fresh=1, show="notice"), made)
    assert "fails the test" in told
    assert "broken" not in told


# What is learned


@pytest.fixture
def modeling(monkeypatch):
    import training_lab

    def lesson(prompt, ids, weight):
        return types.SimpleNamespace(prompt=prompt, answer=ids, weight=weight)

    fake = types.SimpleNamespace(Lesson=lesson)
    monkeypatch.setitem(sys.modules, "training_lab.modeling", fake)
    monkeypatch.setattr(training_lab, "modeling", fake, raising=False)
    return fake


def test_a_failed_call_is_not_rewarded_for_the_success_that_followed(modeling):
    server = types.SimpleNamespace(encode=lambda prompt: [0])
    found = agent.lessons(server, [[[call(False), call(True)], [call(False)]]])
    weights = [lesson.weight for lesson in found]
    assert weights[1] > 0 > weights[0] == weights[2]


def test_problems_without_contrast_teach_nothing(modeling):
    server = types.SimpleNamespace(encode=lambda prompt: [0])
    assert agent.lessons(server, [[[call(True)], [call(True)]], [[call(False)]]]) == []


# Editing the harness

START = Harness(fresh=4)


@pytest.mark.parametrize(
    ("reply", "changes"),
    [
        ('{"advice": "Handle\\n empty  input."}', {"advice": "Handle empty input."}),
        ('Sure:\n```json\n{"mend": false}\n```', {"mend": False}),
        ('{"fresh": 2, "repair": "Think.", "speed": 9}', {"fresh": 2, "repair": "Think."}),
        ('{"advice": "' + "word " * 200 + '"}', {"advice": " ".join(["word"] * agent.WORDS)}),
        ('{"fresh": 9}', None),
        ('{"fresh": true}', None),
        ('{"show": "everything"}', None),
        ('{"advice": "def f(): pass"}', None),
        ('{"advice": ""}', None),
        ('{"repair": "Think."}', None),  # never comes into play while all four calls are fresh
        ('{"advice": "cut off', None),
        ("no object", None),
    ],
)
def test_only_changes_that_can_matter_are_read(reply, changes):
    expected = None if changes is None else dataclasses.replace(START, **changes)
    assert agent.read_edit(reply, START, 4) == expected


def test_a_blind_editor_sees_neither_score_nor_failures():
    failures = [(PROBLEM, "bad code")]
    blind = agent.ask(START, 4, 0.5, failures, informed=False)
    informed = agent.ask(START, 4, 0.5, failures, informed=True)
    assert "bad code" in informed
    assert "50%" in informed
    assert "bad code" not in blind
    assert "50%" not in blind
    assert blind.splitlines()[0] == informed.splitlines()[0]
    assert blind.splitlines()[-1] == informed.splitlines()[-1]


def test_a_gain_within_its_standard_error_is_not_enough():
    old = [False] * 50 + [True] * 50
    assert not agent.clearly_better(old, old)
    assert not agent.clearly_better([True, *old[1:]], old)
    assert agent.clearly_better([True] * 20 + old[20:], old)
    assert not agent.clearly_better(old, [True] * 20 + old[20:])


# Whole runs, with the model, the training and the sandbox replaced


class Model:
    """Solves a problem when told to be careful or once trained; edits by one fixed reply."""

    def __init__(self, reply):
        self.reply = reply
        self.practised = []

    def encode(self, prompt):
        self.practised.append(prompt)
        return [0]

    def sample(self, prompts, *, samples, adapter, **_):
        assert samples == 1
        return [[self.one(prompt, adapter, i)] for i, prompt in enumerate(prompts)]

    def one(self, prompt, adapter, i):
        if prompt.startswith("A programming agent"):
            return Answer(self.reply, 5, True)
        good = "Be careful." in prompt or (adapter and i % 4) or i % 4 == 1
        return answer("right" if good else "wrong")

    def tokens(self, text):
        return tuple(text.split())

    def check_room(self, prompts, room):
        self.rooms = [*getattr(self, "rooms", []), room]

    def load(self, name, folder):
        assert folder.is_dir()
        self.loaded = [*getattr(self, "loaded", []), folder.name]

    def unload(self, name):
        pass


@pytest.fixture
def run(monkeypatch, tmp_path, modeling):
    modeling.taught = []

    def step(lessons):
        modeling.taught.append(lessons)
        return {"used": len(lessons)}

    learner = types.SimpleNamespace(step=step, save=lambda folder: folder.mkdir())
    modeling.Learner = lambda *a: learner
    modeling.loaded = lambda *a: contextlib.nullcontext()
    cuda = types.SimpleNamespace(max_memory_allocated=lambda: 0)
    modeling.torch = types.SimpleNamespace(cuda=cuda)

    def sets(kind, count):
        return [Problem(f"{kind}{i}", f"{kind} {i}", "", ("", "ALL"), "S") for i in range(count)]

    def start(reply='{"advice": "Be careful."}', steps=2, learn="group", **settings):
        model = Model(reply)
        settings = {"calls": 1, "rounds": 2, "screen": 8, "confirm": 8, **settings}
        config = Config(
            "a",
            "0.5b",
            method=Method(source="online", learn=learn, steps=steps, prompts=4, samples=2),
            agent=Agent(**settings),
            evaluation=Evaluation(samples=2),
        )
        dev, test = {"d": sets("dev", 4)}, {"t": sets("test", 4), "u": sets("other", 4)}
        monkeypatch.setattr(agent, "prepare", lambda c, s: (modeling, model, dev, test, {}))
        monkeypatch.setattr(agent, "band_problems", lambda c, f: sets("train", 70))
        places = agent.Places(tmp_path / "w", tmp_path / "r.json")
        agent.execute_agent(config, 0, places, False, tmp_path)
        return json.loads(places.result.read_text(encoding="utf-8")), model

    return start


def test_an_edit_that_helps_is_kept_and_weights_and_harness_are_scored_apart(run):
    result, _ = run(edits=1, candidates=1)
    assert [edit["kept"] for edit in result["edits"]] == [True, False]
    assert set(result["cells"]) == {"final", "weights", "harness", "bare"}
    assert list(result["cells"]["final"]["test"]) == ["t", "u"]
    assert result["cells"]["final"]["test"]["t"]["passes"] == [2] * 4
    assert result["cells"]["weights"]["harness"]["advice"] == ""
    assert result["cells"]["bare"]["harness"]["mend"] is False


def test_an_edit_that_does_not_help_is_dropped(run):
    result, _ = run('{"advice": "Hurry."}', steps=0, edits=1, candidates=1)
    assert not any(edit["kept"] for edit in result["edits"])
    assert set(result["cells"]) == {"final"}


def test_attempts_are_counted_and_scoring_is_not(run):
    weights, _ = run(steps=4)
    assert weights["spent"]["training"] == 2 * 4 * 4 * 2
    both, _ = run(edits=1, candidates=1)
    assert both["spent"]["training"] == 2 * 2 * 4 * 2
    # Screening costs one group for the harness there is and one per candidate; the second round
    # has no usable edit left, because the reply describes the harness it already has.
    assert both["spent"]["editing"] == (8 + 8 + 8 + 8) + 8


def test_an_editor_with_few_ideas_spends_the_same(run):
    few, _ = run(steps=0, rounds=1, edits=1, candidates=3)
    assert len(few["edits"][0]["screened"]) == 1
    assert few["spent"]["editing"] == 4 * 8 + 2 * 8


def test_runs_with_the_same_seed_train_on_the_same_problems(run):
    def practised(model):
        return list(dict.fromkeys(p.split("\n")[0] for p in model.practised))

    _, alone = run(steps=2, rounds=1)
    _, both = run(steps=2, rounds=1, edits=1, candidates=1, reply='{"advice": "Hurry."}')
    assert practised(alone)
    assert practised(alone) == practised(both)


def test_the_starting_model_is_scored_with_more_calls_and_without_a_harness(run):
    result, _ = run(steps=0, rounds=0, more=3)
    assert set(result["cells"]) == {"final", "bare", "more"}
    assert result["cells"]["more"]["calls"] == 3
    assert result["spent"] == {}


def test_editors_are_compared_on_the_starting_harness(run):
    result, _ = run(edits=1, candidates=1, swap=1)
    editors = result["editors"]
    assert editors["starting"]["edits"] == editors["trained"]["edits"]
    assert editors["starting"]["edits"][0]["solved"] == 1.0 > editors["unedited"]


def test_a_run_that_needs_more_problems_than_there_are_is_refused(run):
    with pytest.raises(ConfigError, match="training problems are needed"):
        run(steps=9)


def test_no_problem_is_used_twice():
    method = Method(source="online", learn="group", steps=8, prompts=16)
    config = Config("a", "0.5b", method=method, agent=Agent(calls=4, rounds=4, edits=1, swap=8))
    assert agent.problems_needed(config) == 4 * (8 * 16 + 192 + 64) + 192


def test_enough_edits_or_enough_tries_end_the_asking():
    replies = iter(['{"mend": false}', '{"mend": false}', "nothing", '{"fresh": 1}'])

    class Editor:
        def sample(self, prompts, **_):
            return [[Answer(next(replies, "nothing"), 1, True)] for _ in prompts]

    dice = random.Random(0)  # noqa: S311
    found, tally = agent.propose(Editor(), START, 4, None, (0.5, []), True, 2, dice)
    assert found == [Harness(fresh=4, mend=False), Harness(fresh=1)]
    assert tally == {"asked": 4, "usable": 3}
    found, tally = agent.propose(Editor(), START, 4, None, (0.5, []), True, 2, dice)
    assert (found, tally["asked"]) == ([], 2 * agent.TRIES)


# Settings

ONLINE = "method: {source: online, learn: group}\n"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("agent: {calls: 4}", "source online, learn group"),
        (ONLINE + "agent: {rounds: 2}", r"agent\.calls must be set"),
        (ONLINE + "agent: {calls: 4, rounds: 2}", r"agent\.rounds needs"),
        (ONLINE + "agent: {calls: 4, editor: wise}", "informed or blind"),
        (ONLINE + "agent: {calls: -1}", "cannot be negative"),
        (ONLINE + "agent: {calls: 4, screen: 1}", "at least 2"),
        (ONLINE + "agent: {calls: 4}\nsearch: {propose: blind}", "do not apply to an agent"),
    ],
)
def test_bad_agent_settings_are_refused(tmp_path, text, message):
    path = tmp_path / "a.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match=message):
        load(path)


def test_smoke_keeps_both_halves_and_shortens_them():
    method = Method(source="online", learn="group", steps=8)
    config = Config("a", "0.5b", method=method, agent=Agent(calls=4, rounds=4, edits=1, swap=8))
    small = shrink(config)
    assert (small.agent.calls, small.agent.rounds, small.agent.edits, small.agent.swap) == (
        4,
        2,
        1,
        2,
    )
    assert (small.method.steps, small.agent.screen, small.agent.confirm) == (2, 8, 8)


def test_the_model_and_its_editor_see_the_program_that_was_run(monkeypatch):
    monkeypatch.setattr(agent, "mend", lambda code: f"MENDED {code}")
    made = [Call("", answer("broken"), False, False)]
    for mend in (True, False):
        assert ("MENDED" in agent.request(PROBLEM, Harness(fresh=1, mend=mend), made)) is mend


def test_an_editor_sees_the_test_at_the_end_of_a_long_problem():
    long = Problem("p", "Start. " + "word " * 1000 + "assert f(1) == 2", "", ("", ""))
    text = agent.ask(Harness(), 4, 0.5, [(long, "def f(): pass")], informed=True)
    assert "Start." in text
    assert "assert f(1) == 2" in text
    assert len(text) < 4000


def test_every_step_is_served_from_a_folder_of_its_own(run, tmp_path):
    _, model = run()
    assert [name.split("-")[-1] for name in model.loaded] == ["1", "2", "3", "4"]
    assert [p.name for p in (tmp_path / "w").glob("adapter-*")] == [model.loaded[-1]]


def test_a_repeated_run_does_not_reuse_folders_that_the_server_has_seen(run):
    (_, one), (_, two) = run(), run()
    assert not set(one.loaded) & set(two.loaded)


def test_a_run_that_is_cut_short_leaves_what_it_found(run, monkeypatch, tmp_path):
    def broken(self, *arguments):
        raise ConfigError("the server is gone")

    monkeypatch.setattr(agent.Loop, "cell", broken)
    with pytest.raises(ConfigError, match="gone"):
        run(edits=1)
    left = json.loads((tmp_path / "w" / "partial.json").read_text(encoding="utf-8"))
    assert (len(left["steps"]), len(left["edits"]), len(left["curve"])) == (4, 2, 2)
    assert not (tmp_path / "r.json").exists()


# Learning from repairs


class Teacher:
    """Gives the same reply to every failed program."""

    reply = None

    def __init__(self, name):
        self.name, self.asked, self.spent = name, [], Counter()
        Teacher.last = self

    def repair(self, failures):
        self.asked.append(failures)
        return [self.reply] * len(failures)

    def record(self):
        return {"id": self.name, **self.spent}


@pytest.fixture
def taught(run, monkeypatch, modeling):
    monkeypatch.setattr(agent, "Teacher", Teacher)

    def start(reply):
        monkeypatch.setattr(Teacher, "reply", reply)
        result, _ = run(learn="repair", teacher="big")
        return result, modeling.taught

    return start


def test_only_failed_programs_are_repaired_and_learned(taught, tmp_path):
    result, steps = taught("Here:\n```python\ndef right(): pass\n```\nI changed the name.")
    failures = [failure for asked in Teacher.last.asked for failure in asked]
    assert all("def wrong" in code and prompt.startswith("train") for prompt, code in failures)
    attempts = result["spent"]["training"]
    solved = sum(step["solved"] * 8 for step in result["steps"])
    assert len(failures) == attempts - solved == sum(map(len, steps))
    for lesson in (lesson for step in steps for lesson in step):
        assert " ".join(lesson.answer) == "```python def right(): pass ```"
        assert lesson.weight == 1.0
    assert result["teacher"]["passed"] == result["teacher"]["used"] == len(failures)
    (path,) = (tmp_path / "w").glob("repairs-*.jsonl")
    kept = path.read_text(encoding="utf-8").splitlines()
    assert len(kept) == len(failures)


@pytest.mark.parametrize("reply", [None, "", "```python\ndef wrong(): pass\n```", "I cannot."])
def test_a_repair_that_fails_teaches_nothing(taught, reply):
    result, steps = taught(reply)
    assert not any(steps)
    assert result["teacher"]["used"] == 0


def test_a_repair_longer_than_the_model_may_write_teaches_nothing(taught):
    result, steps = taught("def right(): " + "pass " * 600)
    assert result["teacher"]["passed"] > 0
    assert not any(steps)


def test_repairs_do_not_change_the_budget_or_the_problems(run, taught):
    plain, _ = run()
    result, _ = taught(None)
    assert result["spent"]["training"] == plain["spent"]["training"]
    assert plain["teacher"] == {}


@pytest.mark.parametrize(
    ("learn", "teacher", "message"),
    [
        ("repair", "", "need each other"),
        ("group", "deepseek-v4.1-flash-1214", "need each other"),
        ("repair", "nobody", "unknown teacher"),
        ("passing", "", "learn group or repair"),
    ],
)
def test_a_teacher_and_its_method_go_together(learn, teacher, message):
    config = Config(
        "a",
        "0.5b",
        method=Method(source="online", learn=learn, steps=1),
        agent=Agent(calls=4, rounds=1, teacher=teacher),
        train_data="acecode-train",
    )
    with pytest.raises(ConfigError, match=message):
        validate(config)
