"""Runs that sample from the server: training a step at a time, and searching for an instruction.

Every method here shares the problems, their order, the number of samples and steps, the judge and
the way it is scored. Only what is learned from a batch of samples differs.
"""

from __future__ import annotations

import dataclasses
import json
import random
import re
import time
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path
from statistics import fmean, pstdev
from typing import Any

from .config import Config, ConfigError
from .harness import Verdict, judge, pick, retry, summarise, with_instruction
from .loop import Places, provenance, write_rows
from .problems import Answer, Problem, check_overlap, extract_code, load_problems
from .sandbox import check_ready
from .serving import Server

EVERY_STEPS = 8  # how often a line of progress is printed


@dataclasses.dataclass(frozen=True)
class Bench:
    """Everything needed to score one model in one harness."""

    server: Server
    config: Config
    work: Path
    shared: str = ""  # the harness instruction that every model is scored with

    def draw(
        self, prompts: list[str], samples: int, heat: float, adapter: str | None
    ) -> list[list[Answer]]:
        return self.server.sample(
            prompts,
            samples=samples,
            temperature=heat,
            top_p=self.config.evaluation.top_p,
            max_new_tokens=self.config.evaluation.max_new_tokens,
            adapter=adapter,
        )

    def score(
        self,
        problems: list[Problem],
        samples: int,
        heat: float,
        adapter: str | None = None,
        instruction: str = "",
        label: str = "",
    ) -> dict[str, Any]:
        prompts = [with_instruction(problem, instruction) for problem in problems]
        answers = self.draw(prompts, samples, heat, adapter)
        verdicts = judge(problems, answers, mending=True)
        if label:
            write_rows(self.work / f"{label}.jsonl", rows(problems, answers, verdicts))
        picks = min(self.config.evaluation.picks, samples)
        summary = summarise(problems, answers, verdicts, picks)
        # Kept for every problem, because runs are compared problem by problem.
        each = {
            "passes": [sum(verdict.passed for verdict in group) for group in verdicts],
            "chosen": [int(pick(group[:picks])) for group in verdicts],
            "mended": [sum(verdict.mended for verdict in group) for group in verdicts],
            "mended_chosen": [int(pick(group[:picks], mended=True)) for group in verdicts],
        }
        return {"temperature": heat, **summary, **each}

    def heats(self) -> tuple[float, ...]:
        return self.config.evaluation.temperatures or (self.config.evaluation.temperature,)

    def full(
        self,
        dev: dict[str, list[Problem]],
        test: dict[str, list[Problem]],
        adapter: str | None = None,
        instruction: str = "",
        label: str = "final",
    ) -> dict[str, Any]:
        """Choose the temperature on the first development set, then score the test sets once.

        One answer, the best of several and the number of problems within reach want different
        temperatures, so each gets its own. The first test set is scored with the shared harness
        instruction too, at the same temperatures.
        """
        settings = self.config.evaluation
        name, problems = next(iter(dev.items()))
        curve = [self.score(problems, 4, heat, adapter, instruction) for heat in self.heats()]
        single = max(curve, key=lambda s: s["pass_rate"])["temperature"]
        several = max(curve, key=lambda s: s["picked"])["temperature"]
        wide = max(curve, key=lambda s: s["mended_solved"])["temperature"]
        lists = ("passes", "chosen", "mended", "mended_chosen")
        result: dict[str, Any] = {
            "dev": {name: [{k: v for k, v in s.items() if k not in lists} for s in curve]},
            "test": {},
        }

        def both(name: str, instruction: str, tag: str) -> dict[str, Any]:
            problems, mark = test[name], f"{label}-{name}{tag}"
            scored = self.score(problems, settings.samples, single, adapter, instruction, mark)
            result = {"single": scored}
            if any(problem.public for problem in problems):
                mark += "-several"
                result["several"] = self.score(
                    problems, settings.picks, several, adapter, instruction, mark
                )
                result["wide"] = result["several"]
                if wide != several:
                    result["wide"] = self.score(
                        problems, settings.picks, wide, adapter, instruction, f"{mark}-wide"
                    )
            return result

        for name in test:
            result["test"][name] = both(name, instruction, "")
        if not test:
            print(
                label, [(c["temperature"], c["pass_rate"], c["picked"]) for c in curve], flush=True
            )
            return result
        first = next(iter(test))
        if self.shared and not instruction:
            result["test"][f"{first} with harness"] = both(first, self.shared, "-harness")
        if settings.retries:
            result["retries"] = compare_retries(self, test[first], several, adapter)
        print(label, {n: brief(s) for n, s in result["test"].items()}, flush=True)
        return result


def brief(scores: dict[str, Any]) -> str:
    text = f"{100 * scores['single']['pass_rate']:.1f} at {scores['single']['temperature']}"
    if "several" in scores:
        picked, heat = scores["several"]["picked"], scores["several"]["temperature"]
        text += f", picked {100 * picked:.1f} at {heat}"
    return text


def rows(
    problems: list[Problem], answers: list[list[Answer]], verdicts: list[list[Verdict]]
) -> list[dict[str, Any]]:
    return [
        {"id": p.id, **dataclasses.asdict(v), "text": a.text, "finished": a.finished}
        for p, group, judged in zip(problems, answers, verdicts, strict=True)
        for a, v in zip(group, judged, strict=True)
    ]


# What to learn from one batch


def accepted(
    verdicts: list[Verdict], answers: list[Answer], kind: str, dice: random.Random
) -> list[bool]:
    """Which answers of one problem count as good.

    An answer cut off by the length limit does not, with two exceptions. ``mend`` can read one, so
    ``mended`` follows its verdict. And ``shuffled`` deals the marks out blindly: held against the
    answers that were cut off, they would teach the placebo to be brief.
    """
    if kind == "mended":
        return [verdict.mended for verdict in verdicts]
    good = [
        (verdict.shown if kind == "shown" else verdict.passed) and answer.finished
        for verdict, answer in zip(verdicts, answers, strict=True)
    ]
    if kind == "shuffled":
        dice.shuffle(good)
    return good


def weigh(good: list[bool], learn: str) -> list[float]:
    """How strongly to imitate each answer of one problem."""
    if learn == "group":
        spread = pstdev(good)
        return [(g - fmean(good)) / spread if spread else 0.0 for g in good]
    return [float(g) for g in good]


def hint_text(problem: Problem, solution: str) -> str:
    return (
        f"{problem.prompt}\n\nHere is a solution that passes:\n```python\n{solution}\n```\n\n"
        "Now solve the problem again."
    )


def lessons(
    server: Server,
    problems: list[Problem],
    answers: list[list[Answer]],
    good: list[list[bool]],
    learn: str,
) -> list[Any]:
    """Turn one batch of judged samples into training examples."""
    from .modeling import Lesson

    result = []
    for problem, group, marks in zip(problems, answers, good, strict=True):
        prompt = server.encode(problem.prompt)
        if learn != "hint":
            weights = weigh(marks, learn)
            result += [Lesson(prompt, a.ids, w) for a, w in zip(group, weights, strict=True)]
            continue
        for i, answer in enumerate(group):
            # An answer is never its own hint: the teacher would only confirm it.
            others = [a for k, a in enumerate(group) if k != i and marks[k] and a.finished]
            if others and answer.finished:
                hint = server.encode(hint_text(problem, extract_code(others[0].text)))
                result.append(Lesson(prompt, answer.ids, 1.0, hint))
    return result


# Runs


def room(config: Config) -> int:
    """Tokens that a problem needs beside itself: an answer, and what a harness adds to it."""
    answer = config.evaluation.max_new_tokens
    # An agent may be shown its failed program, with 80 words of advice and as many on repairing.
    return 2 * answer + 512 if config.agent.calls else answer + 256


def prepare(config: Config, smoke: bool) -> tuple[Any, ...]:
    from . import modeling

    gpu = modeling.require_gpu()
    check_ready()
    server = Server(modeling.load_tokenizer(config))
    from .config import registry

    version = server.check(registry("models")["models"][config.model]["id"])
    dev = {name: load_problems(name, config.limit) for name in config.evaluation.dev}
    test = {name: load_problems(name, config.limit) for name in config.evaluation.test}
    scored = [p.prompt for group in (*dev.values(), *test.values()) for p in group]
    server.check_room(scored, room(config))
    return modeling, server, dev, test, {**provenance(config, gpu), "server": version}


def execute_online(
    config: Config, seed: int, where: Places, smoke: bool, folder: Path
) -> dict[str, Any]:
    """Train step by step on fresh samples, then score the result."""
    modeling, server, dev, test, origin = prepare(config, smoke)
    where.work.mkdir(parents=True, exist_ok=True)
    began, method = time.monotonic(), config.method
    record: dict[str, Any] = {
        "name": config.name,
        "seed": seed,
        "smoke": smoke,
        "config": dataclasses.asdict(config),
        **origin,
        "steps": [],
    }
    instruction = shared_instruction(config, folder)
    record["harness_words"] = instruction
    bench = Bench(server, config, where.work, instruction)
    if method.steps:
        train = band_problems(config, folder)
        check_overlap(train, [p for group in (*dev.values(), *test.values()) for p in group])
        name = f"{config.name}-s{seed}"

        def score(step: int) -> None:
            stage = bench.full(dev, test, name, label=f"step{step}")
            record.setdefault("stages", {})[str(step)] = stage

        words = instruction if method.instructed else ""
        train_online(config, seed, modeling, server, train, where.work, record, name, words, score)
        record |= record["stages"].pop(str(method.steps))
        server.unload(name)
    else:
        record |= bench.full(dev, test)
    return finish(record, began, where)


def shared_instruction(config: Config, folder: Path) -> str:
    if not config.harness:
        return ""
    words = (folder / config.harness).read_text(encoding="utf-8").strip()
    if not words:
        raise ConfigError(f"{config.harness} is empty, so there is no harness to score with")
    return words


def train_online(
    config: Config,
    seed: int,
    modeling: Any,
    server: Server,
    train: list[Problem],
    work: Path,
    record: dict[str, Any],
    name: str,
    instruction: str,
    score: Callable[[int], None],
) -> None:
    """Take every step, saving the adapter and calling ``score`` at each stage and at the end."""
    method, dice = config.method, random.Random(seed)  # noqa: S311
    needed = method.steps * method.prompts
    if len(train) < needed:
        raise ConfigError(f"{needed} training problems are needed and {len(train)} are there")
    # The whole list is shuffled and then cut. A sample of the size needed would give a longer run
    # another order than a shorter one.
    order = dice.sample(train, len(train))[:needed]
    with modeling.loaded(config, None) as model:
        learner = modeling.Learner(config, model, seed)
        for step in range(method.steps):
            done = step + 1
            staged = done in method.stages or done == method.steps
            batch = order[step * method.prompts : (step + 1) * method.prompts]
            clock = [time.monotonic()]
            answers = server.sample(
                [with_instruction(problem, instruction) for problem in batch],
                samples=method.samples,
                temperature=method.temperature,
                top_p=method.top_p,
                max_new_tokens=config.evaluation.max_new_tokens,
                adapter=name if step and method.refresh else None,
            )
            clock.append(time.monotonic())
            verdicts = judge(batch, answers, mending=method.verdict == "mended")
            clock.append(time.monotonic())
            good = [
                accepted(judged, group, method.verdict, dice)
                for judged, group in zip(verdicts, answers, strict=True)
            ]
            report = learner.step(lessons(server, batch, answers, good, method.learn))
            clock.append(time.monotonic())
            if method.refresh or staged:
                folder = work / (f"adapter-{done}" if staged else "adapter")
                learner.save(folder)
                server.load(name, folder)
            clock.append(time.monotonic())
            flat = [v for group in verdicts for v in group]
            record["steps"].append(
                {
                    "pass_rate": round(fmean(v.passed for v in flat), 4),
                    "shown_rate": round(fmean(v.shown for v in flat), 4),
                    "tokens": round(fmean(a.tokens for group in answers for a in group), 1),
                    **report,
                    "seconds": [round(b - a, 1) for a, b in pairwise(clock)],
                }
            )
            if step % EVERY_STEPS == 0:
                print(name, "step", step, record["steps"][-1], flush=True)
            if staged:
                score(done)
        record["peak_gigabytes"] = round(modeling.torch.cuda.max_memory_allocated() / 2**30, 2)


def finish(record: dict[str, Any], began: float, where: Places) -> dict[str, Any]:
    record["minutes"] = round((time.monotonic() - began) / 60, 1)
    where.result.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record, separators=(",", ":"))
    where.result.write_text(text + "\n", encoding="utf-8", newline="\n")
    return record


def band_problems(config: Config, folder: Path) -> list[Problem]:
    problems = load_problems(config.train_data)
    if not config.band:
        return problems[: config.limit]
    wanted = set(json.loads((folder / config.band).read_text(encoding="utf-8"))["ids"])
    return [problem for problem in problems if problem.id in wanted][: config.limit]


def find_band(config: Config, folder: Path, count: int) -> dict[str, Any]:
    """List the training problems that the starting model solves in some attempts and not in all.

    The others teach little: one kind gives no accepted answer, the other nothing to tell apart.
    """
    if not config.band:
        raise ConfigError("set `band` to the file name to write")
    from . import modeling

    check_ready()
    server, method = Server(modeling.load_tokenizer(config)), config.method
    problems = load_problems(config.train_data)[:count]
    answers = server.sample(
        [problem.prompt for problem in problems],
        samples=method.samples,
        temperature=method.temperature,
        top_p=method.top_p,
        max_new_tokens=config.evaluation.max_new_tokens,
    )
    verdicts = judge(problems, answers)
    solved = [sum(v.passed for v in group) for group in verdicts]
    ids = [p.id for p, n in zip(problems, solved, strict=True) if 0 < n < method.samples]
    counts = [solved.count(n) for n in range(method.samples + 1)]
    result = {"looked_at": len(problems), "problems_by_passes": counts, "ids": ids}
    (folder / config.band).write_text(json.dumps(result) + "\n", encoding="utf-8", newline="\n")
    return {**result, "ids": len(ids)}


# Searching for an instruction


OPENING = "When you write the function,"


def propose(
    kind: str,
    current: str,
    score: float,
    failures: list[tuple[Problem, str]],
) -> str:
    """What the proposer is asked. The two kinds differ only in the evidence they are given."""
    text = (
        "A programmer solves many different Python problems. One piece of general advice is added "
        "to every problem. Your job is to write better advice.\n\n"
        f"Current advice: {current or '(none)'}\n"
    )
    if kind == "informed":
        text += f"With it, {100 * score:.0f}% of the programs are correct. Two wrong ones:\n"
        for problem, code in failures:
            text += f"\nProblem: {problem.prompt[:900]}\n\nWrong program:\n```python\n"
            text += f"{code[:900]}\n```\n"
        text += "\nThink about what such mistakes have in common.\n"
    return text + (
        "\nThe advice must help on any problem, so do not mention one problem or function, "
        "and do not write code. Reply with the new advice only, in one to three sentences that "
        f'begin with "{OPENING}".'
    )


def clean(text: str) -> str:
    """The instruction inside a proposer's reply, or nothing when it holds code instead."""
    if "```" in text or "def " in text:
        return ""
    label = r"^\W*(?:(?:better|new|improved|revised) )?instruction\W*:\W*"
    text = re.sub(label, "", text, flags=re.IGNORECASE)
    return " ".join(text.strip().strip("\"'`*").split()[:80])


def execute_search(
    config: Config, seed: int, where: Places, smoke: bool, folder: Path
) -> dict[str, Any]:
    """Look for a better instruction by trial, then score the one found on problems never tried."""
    _, server, dev, test, origin = prepare(config, smoke)
    where.work.mkdir(parents=True, exist_ok=True)
    began, search, dice = time.monotonic(), config.search, random.Random(seed)  # noqa: S311
    problems = load_problems(search.data, config.limit)
    names = {}
    for role in ("proposer", "solver"):
        path = getattr(search, role)
        names[role] = f"{config.name}-{role}-s{seed}" if path else None
        if path:
            server.load(names[role], folder / path.format(seed=seed))
    bench = Bench(server, config, where.work)
    written = []
    if search.propose == "list":
        lines = (folder / search.written).read_text(encoding="utf-8").splitlines()
        written = [line.strip() for line in lines if line.strip()]
        dice.shuffle(written)
    # Every measurement of an instruction is kept, and it is judged by their mean. Keeping only the
    # best single measurement would mostly reward luck.
    seen: dict[str, list[float]] = {}
    history: list[dict[str, Any]] = []
    current = ""
    failures: list[tuple[Problem, str]] = []

    def measure(instruction: str) -> list[tuple[Problem, str]]:
        prompts = [with_instruction(problem, instruction) for problem in problems]
        answers = bench.draw(prompts, search.samples, search.temperature, names["solver"])
        verdicts = judge(problems, answers)
        seen.setdefault(instruction, []).append(fmean(v.passed for g in verdicts for v in g))
        return [
            (problem, extract_code(answer.text))
            for problem, group, judged in zip(problems, answers, verdicts, strict=True)
            for answer, verdict in zip(group, judged, strict=True)
            if not verdict.passed
        ]

    def outcome(number: int) -> dict[str, Any]:
        """What the search believes it gained, and the scores on problems it never tried."""
        gain = round(fmean(seen[current]) - fmean(seen[""]), 4)
        scores = bench.full(dev, test, names["solver"], current, f"round{number}")
        return {"instruction": current, "believed_gain": gain, **scores}

    record: dict[str, Any] = {
        "name": config.name,
        "seed": seed,
        "smoke": smoke,
        "config": dataclasses.asdict(config),
        **origin,
        "stages": {},
    }
    failures = measure(current)
    for number in range(1, search.rounds + 1):
        if search.propose == "list":
            fresh = [written.pop() for _ in range(min(search.candidates, len(written)))]
        else:
            fresh = invent(server, config, names["proposer"], current, fmean(seen[current]),
                           failures, set(seen), dice)  # fmt: skip
        lost = {instruction: measure(instruction) for instruction in (*fresh, current)}
        best = max(lost, key=lambda text: fmean(seen[text]))
        history.append(
            {
                "round": number,
                "tried": {text: [round(x, 4) for x in seen[text]] for text in lost},
                "kept": best,
            }
        )
        print(config.name, seed, number, round(fmean(seen[best]), 4), best[:90], flush=True)
        current, failures = best, lost[best]
        if number in search.stages:
            record["stages"][str(number)] = outcome(number)
    record |= {"search": history, **outcome(search.rounds)}
    for name in filter(None, names.values()):
        server.unload(name)
    return finish(record, began, where)


def invent(
    server: Server,
    config: Config,
    adapter: str | None,
    current: str,
    score: float,
    failures: list[tuple[Problem, str]],
    known: set[str],
    dice: random.Random,
) -> list[str]:
    """Ask the proposer until it has written enough new instructions, or has had enough tries."""
    fresh: list[str] = []
    for _ in range(6):
        prompts = [
            propose(config.search.propose, current, score, dice.sample(failures, 2))
            for _ in range(config.search.candidates)
        ]
        replies = server.sample(
            prompts,
            samples=1,
            temperature=1.0,
            top_p=0.95,
            max_new_tokens=160,
            adapter=adapter,
            stop=[],
        )
        for (reply,) in replies:
            text = clean(reply.text)
            if text and text not in known and text not in fresh:
                fresh.append(text)
        if len(fresh) >= config.search.candidates:
            break
    return fresh[: config.search.candidates]


def compare_retries(
    bench: Bench, problems: list[Problem], heat: float, adapter: str | None, instruction: str = ""
) -> dict[str, float]:
    """Spend up to eight calls a problem in three ways and report how often each is right."""

    def draw(prompts: list[str], samples: int) -> list[list[Answer]]:
        return bench.draw(prompts, samples, heat, adapter)

    ways = {"resample": False, "repair": True}
    return {
        way: round(fmean(retry(problems, instruction, draw, 4, 4, repair)), 4)
        for way, repair in ways.items()
    }
