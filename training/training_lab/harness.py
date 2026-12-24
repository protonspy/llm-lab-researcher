"""What surrounds the model: the words added to a problem, and how one answer is chosen."""

from __future__ import annotations

import ast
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
    mended: bool = False  # every test, once ``mend`` has gone over the answer
    mended_shown: bool = False


USUAL_IMPORTS = """\
import bisect, copy, datetime, functools, heapq, itertools, json, math, operator, random, re, string
from typing import *
from collections import *
"""
DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)


def mend(code: str) -> str:
    """The answer with the usual imports in front and nothing kept but what it defines.

    A small model often copies type hints from the question without importing their names, and adds
    tests of its own that are wrong. Either makes a correct function fail. This is the part of a
    harness that is written in code: it looks at no test and changes no complete function.
    """
    lines = code.split("\n")
    for end in range(len(lines), 0, -1):
        try:  # an answer that was cut off is read up to the last line where it is still valid
            body = ast.parse("\n".join(lines[:end])).body
            break
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            continue
    else:
        return code
    own = {node.name for node in body if isinstance(node, DEFINITIONS[:3])}

    def constant(node: ast.stmt) -> bool:
        called = {n.func.id for n in ast.walk(node)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}  # fmt: skip
        return isinstance(node, ast.Assign | ast.AnnAssign) and not called & own

    def future(node: ast.stmt) -> bool:
        return isinstance(node, ast.ImportFrom) and node.module == "__future__"

    kept = [node for node in body if isinstance(node, DEFINITIONS) or constant(node)]
    first = [ast.unparse(node) for node in kept if future(node)]
    return "\n".join([*first, USUAL_IMPORTS, *(ast.unparse(n) for n in kept if not future(n))])


def with_instruction(problem: Problem, instruction: str) -> str:
    return f"{problem.prompt}\n\n{instruction}" if instruction else problem.prompt


def judge(
    problems: list[Problem], answers: list[list[Answer]], mending: bool = False
) -> list[list[Verdict]]:
    """Run every distinct program once with all tests and once with the shown ones alone.

    With ``mending`` the mended form of every answer is judged as well. All programs go in one
    batch, so that endless loops are waited for once.
    """
    codes = [[extract_code(answer.text) for answer in group] for group in answers]
    mended = {code: mend(code) for group in codes for code in group} if mending else {}
    pairs = [(p, code) for p, group in zip(problems, codes, strict=True) for code in group]
    pairs += [(p, mended[code]) for p, code in pairs if mending]
    programs = {p.program(code) for p, code in pairs}
    programs |= {p.public_program(code) for p, code in pairs if p.public}
    ended = run_all(programs)

    def ends(problem: Problem, code: str) -> tuple[bool, bool]:
        passed = ended[problem.program(code)]
        return passed, passed or ended.get(problem.public_program(code), False)

    def verdict(problem: Problem, code: str) -> Verdict:
        after = ends(problem, mended[code]) if mending else (False, False)
        return Verdict(*ends(problem, code), *after)

    return [[verdict(p, code) for code in group] for p, group in zip(problems, codes, strict=True)]


def run_all(programs: set[str]) -> dict[str, bool]:
    """Whether each program ran to its end, tests included."""
    ordered = sorted(programs)
    return dict(zip(ordered, run_programs(ordered), strict=True))


def pick(group: list[Verdict], mended: bool = False) -> bool:
    """Whether the harness would hand in a right answer: its first that passes the shown tests."""
    if mended:
        return next((v.mended for v in group if v.mended_shown), group[0].mended)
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
        "mended_rate": fmean(fmean(v.mended for v in group) for group in verdicts),
        "mended_solved": fmean(any(v.mended for v in group) for group in verdicts),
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
