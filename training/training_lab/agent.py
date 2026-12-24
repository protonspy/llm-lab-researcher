"""A coding agent in a harness that it can edit, and the loop that improves both.

One attempt at a problem: the model writes a program, the harness cleans it up and runs the test
that the prompt shows, and while that test fails the model is called again. The last program is
handed in, and the hidden tests judge only that one.

A round of the loop has two halves. In the first the model proposes changes to the harness, and one
is kept only if it does better on problems that played no part in choosing it. In the second the
weights are trained on attempts made inside the harness of the moment.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import random
import shutil
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean, stdev
from typing import Any

from .config import Config, ConfigError
from .harness import mend, run_all, with_instruction
from .loop import Places, write_rows
from .online import EVERY_STEPS, Bench, band_problems, finish, prepare, room, weigh
from .problems import Answer, Problem, check_overlap, extract_code
from .serving import Server
from .teacher import Teacher

SHOW = ("program", "notice")
WORDS = 80  # the longest text an edit may add
EXCERPT = 900  # characters of a problem or program that the editor is shown
TRIES = 6  # times the editor is asked before a round goes on with fewer edits

MEANING = {
    "advice": "text added to every problem",
    "repair": "text added when the agent is told that its program failed",
    "fresh": "how many calls see the problem alone before the agent is told about a failure, "
    "from 1 to {calls}",
    "show": '"program" shows the agent its failed program, "notice" only says that it failed',
    "mend": "true adds the usual imports and removes everything but definitions",
}


@dataclass(frozen=True)
class Harness:
    """The settings that an edit may change. The code that carries them out stays as it is."""

    advice: str = ""
    repair: str = ""
    fresh: int = 1
    show: str = "program"
    mend: bool = True


@dataclass(frozen=True)
class Call:
    prompt: str
    answer: Answer
    shown: bool  # its program passes the test in the prompt
    passed: bool  # and all the others


Attempt = list[Call]
Draw = Callable[[list[str]], list[Answer]]


def ran(answer: Answer, harness: Harness) -> str:
    """The program of an answer as the harness ran it."""
    code = extract_code(answer.text)
    return mend(code) if harness.mend else code


def request(problem: Problem, harness: Harness, made: Attempt) -> str:
    """What the model is asked next, given its earlier calls in the same attempt."""
    text = with_instruction(problem, harness.advice)
    if len(made) < harness.fresh:
        return text
    text += "\n\nYour earlier program fails the test above."
    if harness.show == "program":
        text += f"\n```python\n{ran(made[-1].answer, harness)}\n```"
    if harness.repair:
        text += f"\n\n{harness.repair}"
    return text + "\n\nWrite a corrected function."


def attempt(problems: list[Problem], harness: Harness, calls: int, draw: Draw) -> list[Attempt]:
    """Make one attempt at every problem, all of them side by side.

    A problem that shows no test gets a single call, since nothing the agent may look at could tell
    it to try again.
    """
    made: list[Attempt] = [[] for _ in problems]
    for _ in range(calls):
        open_ = [
            i
            for i, attempt_ in enumerate(made)
            if not attempt_ or (problems[i].public and not attempt_[-1].shown)
        ]
        if not open_:
            break
        prompts = [request(problems[i], harness, made[i]) for i in open_]
        answers = draw(prompts)
        codes = [ran(answer, harness) for answer in answers]
        pairs = [(problems[i], code) for i, code in zip(open_, codes, strict=True)]
        ended = run_all(
            {p.program(code) for p, code in pairs}
            | {p.public_program(code) for p, code in pairs if p.public}
        )
        for i, prompt, answer, (problem, code) in zip(open_, prompts, answers, pairs, strict=True):
            passed = ended[problem.program(code)]
            shown = passed or ended.get(problem.public_program(code), False)
            made[i].append(Call(prompt, answer, shown, passed))
    return made


def solved(attempts: list[Attempt]) -> list[bool]:
    return [made[-1].passed for made in attempts]


def lessons(server: Server, groups: list[list[Attempt]]) -> list[Any]:
    """Training examples from several attempts at each problem.

    Every call is marked by its own program and compared with the other calls at that problem. If a
    whole attempt shared one mark, the failed calls before a success would be rewarded.
    """
    from .modeling import Lesson

    result = []
    for group in groups:
        calls = [call for made in group for call in made]
        weights = weigh([call.passed for call in calls], "group")
        result += [
            Lesson(server.encode(call.prompt), call.answer.ids, weight)
            for call, weight in zip(calls, weights, strict=True)
            if weight
        ]
    return result


# Editing the harness


def settle(harness: Harness, calls: int) -> Harness:
    """The same harness without settings that never come into play, so that equals compare equal."""
    if harness.fresh < calls:
        return harness
    return dataclasses.replace(harness, repair="", show=SHOW[0])


def excerpt(text: str) -> str:
    """A long text without its middle. A problem ends with the test that its program failed."""
    if len(text) <= EXCERPT:
        return text
    return f"{text[: EXCERPT // 2]}\n[...]\n{text[-EXCERPT // 2 :]}"


def ask(
    harness: Harness, calls: int, rate: float, failures: list[tuple[Problem, str]], informed: bool
) -> str:
    """What the editor is asked. A blind editor gets neither the score nor the failures."""
    settings = json.dumps(dataclasses.asdict(harness), indent=1)
    text = (
        "A programming agent solves Python problems. Its harness sends it a problem, runs one test "
        f"on its program and calls it again while that test fails, up to {calls} calls. The "
        "harness has these settings:\n"
        + "\n".join(f'- "{name}": {text.format(calls=calls)}' for name, text in MEANING.items())
        + f"\n\nThey are now:\n```json\n{settings}\n```\n"
    )
    if informed:
        text += f"With them the agent solves {100 * rate:.0f}% of the problems. It failed these:\n"
        for problem, code in failures:
            text += f"\nProblem: {excerpt(problem.prompt)}\n\nWrong program:\n```python\n"
            text += f"{excerpt(code)}\n```\n"
        text += "\nThink about what such mistakes have in common.\n"
    return text + (
        "\nChange the settings so that the agent solves more problems of every kind. Do not "
        "mention one problem or function. Reply only with a JSON object that holds the settings "
        "you change and their new values."
    )


def read_edit(text: str, current: Harness, calls: int) -> Harness | None:
    """The harness that a reply describes, or None when it changes nothing that can be changed."""
    try:
        values, _ = json.JSONDecoder(strict=False).raw_decode(text[text.index("{") :])
    except ValueError:
        return None
    changes: dict[str, Any] = {}
    for name, value in values.items():
        words = isinstance(value, str) and "```" not in value and "def " not in value
        if name in ("advice", "repair") and words:
            changes[name] = " ".join(value.split()[:WORDS])
        elif (
            (name == "fresh" and type(value) is int and 1 <= value <= calls)
            or (name == "show" and value in SHOW)
            or (name == "mend" and type(value) is bool)
        ):
            changes[name] = value
    edit = settle(dataclasses.replace(current, **changes), calls)
    return None if edit == settle(current, calls) else edit


def propose(
    server: Server,
    current: Harness,
    calls: int,
    adapter: str | None,
    evidence: tuple[float, list[tuple[Problem, str]]],
    informed: bool,
    count: int,
    dice: random.Random,
) -> tuple[list[Harness], dict[str, int]]:
    """Ask until there are enough different edits, and count how many replies were usable."""
    rate, failures = evidence
    edits: list[Harness] = []
    tally = {"asked": 0, "usable": 0}
    for _ in range(TRIES):
        texts = [
            ask(current, calls, rate, dice.sample(failures, min(2, len(failures))), informed)
            for _ in range(count)
        ]
        replies = server.sample(
            texts,
            samples=1,
            temperature=1.0,
            top_p=0.95,
            max_new_tokens=256,
            adapter=adapter,
            stop=[],
        )
        for (reply,) in replies:
            edit = read_edit(reply.text, current, calls)
            tally["asked"] += 1
            tally["usable"] += edit is not None
            if edit and edit not in edits:
                edits.append(edit)
        if len(edits) >= count:
            break
    return edits[:count], tally


def clearly_better(new: list[bool], old: list[bool]) -> bool:
    """Whether the gain on the same problems is larger than its own standard error."""
    gaps = [int(a) - int(b) for a, b in zip(new, old, strict=True)]
    return fmean(gaps) > stdev(gaps) / len(gaps) ** 0.5


# The loop


class Loop:
    """The state of one run: a harness, perhaps an adapter, and what both have cost so far."""

    def __init__(
        self, config: Config, seed: int, bench: Bench, problems: list[Problem], work: Path
    ) -> None:
        self.config, self.agent, self.bench, self.work = config, config.agent, bench, work
        self.dice = random.Random(seed)  # noqa: S311
        # Training reads this list from the front and the editing half from the back. Runs with the
        # same seed therefore train on the same problems in the same order, however much they edit.
        self.practice = self.dice.sample(problems, len(problems))
        self.trials = list(self.practice)
        self.start = settle(Harness(fresh=self.agent.calls), self.agent.calls)
        self.harness = self.start
        self.name = f"{config.name}-s{seed}"
        # Tells the files of this run from those of one that was cut short.
        self.stamp = f"{time.time_ns() // 10**6:x}"
        self.adapter: str | None = None
        self.spent: Counter[str] = Counter()
        self.steps: list[dict[str, Any]] = []
        self.edits: list[dict[str, Any]] = []
        self.teacher = Teacher(self.agent.teacher) if self.agent.teacher else None

    def draw(self, adapter: str | None, heat: float) -> Draw:
        return lambda prompts: [a for (a,) in self.bench.draw(prompts, 1, heat, adapter)]

    def spend(self, attempts: list[Attempt], on: str) -> None:
        self.spent[on] += len(attempts)
        self.spent["calls"] += sum(map(len, attempts))
        self.spent["tokens"] += sum(call.answer.tokens for made in attempts for call in made)

    def trial(self, count: int) -> list[Problem]:
        return [self.trials.pop() for _ in range(count)]

    def evidence(
        self, harness: Harness, problems: list[Problem], attempts: list[Attempt]
    ) -> tuple[float, list[tuple[Problem, str]]]:
        """The score of a harness and the programs with which it failed."""
        marks = solved(attempts)
        failures = [
            (problem, ran(made[-1].answer, harness))
            for problem, made, mark in zip(problems, attempts, marks, strict=True)
            if not mark
        ]
        return fmean(marks), failures

    def edit(self, number: int) -> None:
        """Propose, screen, then test the best proposal on new problems against what is there."""
        agent, heat = self.agent, self.config.method.temperature
        draw = self.draw(self.adapter, heat)

        def run(harness: Harness, problems: list[Problem]) -> list[Attempt]:
            attempts = attempt(problems, harness, agent.calls, draw)
            self.spend(attempts, "editing")
            return attempts

        screen = self.trial(agent.screen)
        now = run(self.harness, screen)
        evidence = self.evidence(self.harness, screen, now)
        edits, tally = propose(
            self.bench.server, self.harness, agent.calls, self.adapter, evidence,
            agent.editor == "informed", agent.candidates, self.dice,
        )  # fmt: skip
        entry: dict[str, Any] = {"round": number, **tally, "screened": [], "kept": False}
        self.edits.append(entry)
        if edits:
            rates = [fmean(solved(run(edit, screen))) for edit in edits]
            entry["screened"] = [
                {"harness": dataclasses.asdict(e), "solved": round(r, 4)}
                for e, r in zip(edits, rates, strict=True)
            ]
            best = edits[rates.index(max(rates))]
            # What a missing proposal would have cost goes into the test, so that an editor with few
            # ideas does not leave its arm with a smaller budget.
            unused = (agent.candidates - len(edits)) * agent.screen // 2
            confirm = self.trial(agent.confirm + unused)
            new, old = solved(run(best, confirm)), solved(run(self.harness, confirm))
            entry |= {"new": round(fmean(new), 4), "old": round(fmean(old), 4)}
            if clearly_better(new, old):
                self.harness, entry["kept"] = best, True
        entry["harness"] = dataclasses.asdict(self.harness)
        entry["screened_now"] = round(evidence[0], 4)
        print(self.name, "edit", {k: v for k, v in entry.items() if k != "screened"}, flush=True)

    def train(self, learner: Any) -> None:
        """Take the steps of one round inside the harness of the moment."""
        method = self.config.method
        for _ in range(method.steps):
            batch = [self.practice.pop(0) for _ in range(method.prompts)]
            repeated = [problem for problem in batch for _ in range(method.samples)]
            began = time.monotonic()
            attempts = attempt(
                repeated,
                self.harness,
                self.agent.calls,
                self.draw(self.adapter, method.temperature),
            )
            self.spend(attempts, "training")
            sampled = time.monotonic()
            size = method.samples
            groups = [attempts[i : i + size] for i in range(0, len(attempts), size)]
            if self.teacher:
                report = learner.step(self.repaired(self.teacher, repeated, attempts))
            else:
                report = learner.step(lessons(self.bench.server, groups))
            # A new folder every time: the server keeps what it computed for a prompt under the name
            # and the folder of an adapter, and would go on using it with the new weights.
            count = len(self.steps)
            old, new = (self.work / f"adapter-{self.stamp}-{n}" for n in (count, count + 1))
            learner.save(new)
            self.bench.server.load(self.name, new)
            shutil.rmtree(old, ignore_errors=True)
            self.adapter = self.name
            self.steps.append(
                {
                    "solved": round(fmean(solved(attempts)), 4),
                    "calls": round(fmean(map(len, attempts)), 2),
                    **report,
                    "seconds": [round(sampled - began, 1), round(time.monotonic() - sampled, 1)],
                }
            )
            if (len(self.steps) - 1) % EVERY_STEPS == 0:
                print(self.name, "step", len(self.steps), self.steps[-1], flush=True)

    def repaired(
        self, teacher: Teacher, problems: list[Problem], attempts: list[Attempt]
    ) -> list[Any]:
        """A target for every failed attempt whose program the teacher could repair.

        The repair answers the prompt of the call that failed. It has to pass all tests in the same
        harness, and to be short enough for the model to have written it.
        """
        from .modeling import Lesson

        failed = [
            (problem, made[-1], ran(made[-1].answer, self.harness))
            for problem, made in zip(problems, attempts, strict=True)
            if not made[-1].passed
        ]
        replies = teacher.repair([(problem.prompt, code) for problem, _, code in failed])
        repairs = [extract_code(reply or "") for reply in replies]
        programs = [
            problem.program(mend(code) if self.harness.mend else code)
            for (problem, _, _), code in zip(failed, repairs, strict=True)
        ]
        ended = run_all(set(programs))
        result, kept = [], []
        for (problem, call, code), reply, repair, program in zip(
            failed, replies, repairs, programs, strict=True
        ):
            passed = bool(reply) and ended[program]
            # Written as the model writes, up to where its own answers stop.
            answer = self.bench.server.tokens(f"```python\n{repair}\n```\n") if passed else ()
            used = 0 < len(answer) <= self.config.evaluation.max_new_tokens
            if used:
                result.append(Lesson(self.bench.server.encode(call.prompt), answer, 1.0))
            kept.append(
                {"step": len(self.steps) + 1, "id": problem.id, "failed": code, "reply": reply,
                 "passed": passed, "used": used}
            )  # fmt: skip
        path = self.work / f"repairs-{self.stamp}.jsonl"
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in kept)
        teacher.spent["passed"] += sum(row["passed"] for row in kept)
        teacher.spent["used"] += len(result)
        return result

    # Scoring, which is outside the budget

    def score(
        self,
        problems: list[Problem],
        harness: Harness,
        calls: int,
        adapter: str | None,
        heat: float,
        samples: int,
        label: str = "",
    ) -> dict[str, Any]:
        repeated = [problem for problem in problems for _ in range(samples)]
        attempts = attempt(repeated, harness, calls, self.draw(adapter, heat))
        marks = solved(attempts)
        if label:
            write_rows(self.work / f"{label}.jsonl", rows(repeated, attempts))
        made = [call for one in attempts for call in one]
        passes = [sum(marks[i : i + samples]) for i in range(0, len(marks), samples)]
        scores = {
            "solved": fmean(marks),
            "solved_by_any": fmean(map(bool, passes)),
            "shown": fmean(one[-1].shown for one in attempts),
            "calls": fmean(map(len, attempts)),
            "tokens": sum(call.answer.tokens for call in made) / len(attempts),
            "cut_off": fmean(not call.answer.finished for call in made),
        }
        return {
            "temperature": heat,
            "samples": samples,
            **{key: round(value, 4) for key, value in scores.items()},
            # Kept for every problem, because runs are compared problem by problem.
            "passes": passes,
        }

    def cell(
        self,
        dev: list[Problem],
        test: dict[str, list[Problem]],
        harness: Harness,
        adapter: str | None,
        label: str,
        calls: int,
    ) -> dict[str, Any]:
        """Score one pair of weights and harness, at the temperature that suits it on ``dev``."""
        curve = [self.score(dev, harness, calls, adapter, h, 2) for h in self.bench.heats()]
        heat = max(curve, key=lambda scores: scores["solved"])["temperature"]
        samples = self.config.evaluation.samples
        result = {
            "harness": dataclasses.asdict(harness),
            "calls": calls,
            "dev": [{k: v for k, v in scores.items() if k != "passes"} for scores in curve],
            "test": {
                name: self.score(
                    problems, harness, calls, adapter, heat, samples, f"{label}-{name}"
                )
                for name, problems in test.items()
            },
        }
        print(self.name, label, {n: s["solved"] for n, s in result["test"].items()}, flush=True)
        return result

    def compare_editors(self) -> dict[str, Any]:
        """Edits by the starting and by the trained model, with everything else held fixed.

        Both edit the starting harness after seeing the same failures, and the starting model solves
        the problems. A trained model that solves more is not thereby shown to edit better.
        """
        agent, heat = self.agent, self.config.method.temperature
        draw = self.draw(None, heat)
        screen, confirm = self.trial(agent.screen), self.trial(agent.confirm)
        failing = attempt(screen, self.start, agent.calls, draw)
        evidence = self.evidence(self.start, screen, failing)
        unedited = fmean(solved(attempt(confirm, self.start, agent.calls, draw)))
        result: dict[str, Any] = {"unedited": round(unedited, 4)}
        for label, adapter in {"starting": None, "trained": self.adapter}.items():
            edits, tally = propose(
                self.bench.server, self.start, agent.calls, adapter, evidence, True,
                agent.swap, self.dice,
            )  # fmt: skip
            rates = [fmean(solved(attempt(confirm, e, agent.calls, draw))) for e in edits]
            result[label] = {
                **tally,
                "edits": [
                    {"harness": dataclasses.asdict(e), "solved": round(r, 4)}
                    for e, r in zip(edits, rates, strict=True)
                ],
            }
        return result


def rows(problems: list[Problem], attempts: list[Attempt]) -> list[dict[str, Any]]:
    return [
        {
            "id": problem.id,
            "calls": [
                {"text": c.answer.text, "finished": c.answer.finished, "shown": c.shown,
                 "passed": c.passed}
                for c in made
            ],
        }
        for problem, made in zip(problems, attempts, strict=True)
    ]  # fmt: skip


def problems_needed(config: Config) -> int:
    """Training problems that a run may use up; none is used twice."""
    agent, method = config.agent, config.method
    editing = agent.screen + agent.confirm + (agent.candidates - 1) * agent.screen // 2
    rounds = agent.rounds * (method.steps * method.prompts + agent.edits * editing)
    return rounds + (agent.screen + agent.confirm if agent.swap else 0)


def execute_agent(
    config: Config, seed: int, where: Places, smoke: bool, folder: Path
) -> dict[str, Any]:
    """Run the rounds, then score weights and harness together and apart."""
    modeling, server, dev, test, origin = prepare(config, smoke)
    where.work.mkdir(parents=True, exist_ok=True)
    began, agent, method = time.monotonic(), config.agent, config.method
    # ``limit`` cuts the scored sets in a smoke run. The training problems are only drawn from.
    train = band_problems(dataclasses.replace(config, limit=None), folder)
    check_overlap(train, [p for group in (*dev.values(), *test.values()) for p in group])
    needed = problems_needed(config)
    if len(train) < needed:
        raise ConfigError(f"{needed} training problems are needed and {len(train)} are there")
    server.check_room([problem.prompt for problem in train], room(config))
    bench = Bench(server, config, where.work)
    loop = Loop(config, seed, bench, train, where.work)
    first = next(iter(dev.values()))
    curve: list[dict[str, Any]] = []
    cells: dict[str, Any] = {}

    def record() -> dict[str, Any]:
        """All that is known so far, also left in the work folder in case the run is cut short."""
        found = {
            "name": config.name,
            "seed": seed,
            "smoke": smoke,
            "config": dataclasses.asdict(config),
            **origin,
            "spent": dict(loop.spent),
            "edits": loop.edits,
            "steps": loop.steps,
            "curve": curve,
            "cells": cells,
            "teacher": loop.teacher.record() if loop.teacher else {},
        }
        (where.work / "partial.json").write_text(json.dumps(found, indent=1), encoding="utf-8")
        return found

    def score(label: str, tests: Any, harness: Harness, adapter: str | None, calls: int) -> None:
        cells[label] = loop.cell(first, tests, harness, adapter, label, calls)
        record()

    training = agent.rounds * method.steps
    with modeling.loaded(config, None) if training else contextlib.nullcontext() as model:
        learner = modeling.Learner(config, model, seed) if training else None
        for number in range(1, agent.rounds + 1):
            for _ in range(agent.edits):
                loop.edit(number)
            loop.train(learner)
            scores = loop.score(
                first, loop.harness, agent.calls, loop.adapter, method.temperature, 1
            )
            curve.append({k: v for k, v in scores.items() if k != "passes"})
            record()
        peak = modeling.torch.cuda.max_memory_allocated() / 2**30 if training else 0.0
    rounds_took = round((time.monotonic() - began) / 60, 1)

    trained, edited = loop.adapter is not None, loop.harness != loop.start
    main = dict(list(test.items())[:1])  # none in a pilot, which is read on ``dev`` alone
    score("final", test, loop.harness, loop.adapter, agent.calls)
    if trained and edited:
        score("weights", main, loop.start, loop.adapter, agent.calls)
        score("harness", main, loop.harness, None, agent.calls)
    if trained or not agent.rounds:
        score("bare", main, Harness(mend=False), loop.adapter, 1)
    if agent.more:
        score("more", main, Harness(fresh=agent.more), loop.adapter, agent.more)
    result = {
        **record(),
        "editors": loop.compare_editors() if agent.swap and trained else {},
        "peak_gigabytes": round(peak, 2),
        "minutes_of_rounds": rounds_took,
    }
    if trained:
        server.unload(loop.name)
    return finish(result, began, where)
