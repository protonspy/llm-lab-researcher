"""What surrounds the model: the words added to a problem, and how one answer is chosen."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from statistics import fmean
from typing import Any

from .problems import Answer, Problem, extract_code, shape
from .sandbox import run_programs

Draw = Callable[[list[str], int], list[list[Answer]]]


@dataclass(frozen=True)
class Verdict:
    passed: bool  # every test
    shown: bool  # the tests that the prompt shows, which a harness may look at


def with_instruction(problem: Problem, instruction: str) -> str:
    return f"{problem.prompt}\n\n{instruction}" if instruction else problem.prompt


def judge(problems: list[Problem], answers: list[list[Answer]]) -> list[list[Verdict]]:
    """Run every distinct program once with all tests and once with the shown ones alone.

    Both go in one batch, so that endless loops are waited for once and not twice.
    """
    codes = [[extract_code(answer.text) for answer in group] for group in answers]
    pairs = [(p, code) for p, group in zip(problems, codes, strict=True) for code in group]
    programs = {p.program(code) for p, code in pairs}
    programs |= {p.public_program(code) for p, code in pairs if p.public}
    ended = _run(programs)

    def verdict(problem: Problem, code: str) -> Verdict:
        passed = ended[problem.program(code)]
        return Verdict(passed, passed or ended.get(problem.public_program(code), False))

    return [[verdict(p, code) for code in group] for p, group in zip(problems, codes, strict=True)]


def _run(programs: set[str]) -> dict[str, bool]:
    ordered = sorted(programs)
    return dict(zip(ordered, run_programs(ordered), strict=True))


def pick(group: list[Verdict]) -> bool:
    """Whether the harness would hand in a right answer: its first that passes the shown tests."""
    return next((verdict.passed for verdict in group if verdict.shown), group[0].passed)


def summarise(
    problems: list[Problem], answers: list[list[Answer]], verdicts: list[list[Verdict]], picks: int
) -> dict[str, Any]:
    """Scores of a set. ``picked`` is the harness that chooses one of ``picks`` answers."""
    flat = [answer for group in answers for answer in group]
    chunks = [
        [pick(group[i : i + picks]) for i in range(0, len(group) - picks + 1, picks)]
        for group in verdicts
    ]
    scores = {
        "pass_rate": fmean(fmean(v.passed for v in group) for group in verdicts),
        "picked": fmean(fmean(chunk) for chunk in chunks) if all(chunks) else 0.0,
        "solved_by_any": fmean(any(v.passed for v in group) for group in verdicts),
        "shown_rate": fmean(fmean(v.shown for v in group) for group in verdicts),
        "distinct": fmean(
            len({shape(extract_code(answer.text)) for answer in group}) / len(group)
            for group in answers
        ),
        "tokens": fmean(answer.tokens for answer in flat),
        "cut_off": fmean(not answer.finished for answer in flat),
    }
    return {
        "problems": len(problems),
        "samples": len(answers[0]),
        **{key: round(value, 4) for key, value in scores.items()},
    }


def repair_prompt(problem: Problem, instruction: str, code: str) -> str:
    return (
        f"{with_instruction(problem, instruction)}\n\nThis earlier answer fails the test above:\n"
        f"```python\n{code}\n```\n\nWrite a corrected function."
    )


def retry(
    problems: list[Problem], instruction: str, draw: Draw, first: int, second: int, repair: bool
) -> list[bool]:
    """Draw ``first`` answers; where none passes the shown tests, draw ``second`` more.

    With ``repair`` each new call sees one failed answer. Without it the call is simply repeated, so
    the two differ only in what the model is shown.
    """
    prompts = [with_instruction(problem, instruction) for problem in problems]
    answers = draw(prompts, first)
    verdicts = judge(problems, answers)
    results = [pick(group) for group in verdicts]
    open_ = [i for i, group in enumerate(verdicts) if not any(v.shown for v in group)]
    if not open_:
        return results
    if repair:
        texts = [
            repair_prompt(problems[i], instruction, extract_code(answers[i][k % first].text))
            for i in open_
            for k in range(second)
        ]
        flat = [group[0] for group in draw(texts, 1)]
        again = [flat[i : i + second] for i in range(0, len(flat), second)]
    else:
        again = draw([prompts[i] for i in open_], second)
    fixed = judge([problems[i] for i in open_], again)
    for i, group in zip(open_, fixed, strict=True):
        results[i] = pick(group) if any(v.shown for v in group) else results[i]
    return results
