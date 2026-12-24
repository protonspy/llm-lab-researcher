"""Coding problems with tests, in one shape whatever dataset they come from."""

from __future__ import annotations

import ast
import hashlib
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .config import ConfigError, registry


@dataclass(frozen=True)
class Answer:
    text: str
    tokens: int
    finished: bool  # False when the length limit cut it off
    ids: tuple[int, ...] = ()


@dataclass(frozen=True)
class Problem:
    id: str
    prompt: str
    reference: str
    # What goes before the answer, and the tests that go after it.
    harness: tuple[str, str]
    # The tests that the prompt shows. Choosing between answers may use these and no others.
    public: str = ""

    def program(self, code: str) -> str:
        before, after = self.harness
        return f"{before}\n{code}\n{after}\n"

    def public_program(self, code: str) -> str:
        return f"{self.harness[0]}\n{code}\n{self.public}\n"


def from_mbpp(row: Mapping[str, Any]) -> Problem:
    # The setup code may use classes that the answer defines, so it goes after the answer.
    tests = "\n".join([row["test_setup_code"], *row["test_list"]]).strip()
    prompt = (
        f"{row['text'].strip()}\n\nWrite a Python function that passes these tests:\n"
        f"```python\n{tests}\n```"
    )
    return Problem(f"mbpp/{row['task_id']}", prompt, row["code"].strip(), ("", tests), tests)


def from_humaneval(row: Mapping[str, Any]) -> Problem:
    prompt = f"Complete this Python function.\n\n```python\n{row['prompt'].rstrip()}\n```"
    # The original prompt ends in a docstring, so it is a valid stub: it brings the imports and
    # helpers an answer may rely on, and the answer then redefines the function.
    tests = f"{row['test']}\ncheck({row['entry_point']})"
    reference = row["prompt"] + row["canonical_solution"]
    return Problem(row["task_id"], prompt, reference, (row["prompt"], tests))


def from_acecode(row: Mapping[str, Any]) -> Problem:
    shown, *_ = tests = row["test_cases"]
    question = row["question"].strip()
    prompt = f"{question}\n\nYour function must pass this test:\n```python\n{shown}\n```"
    best = max(row["inferences"], key=lambda answer: answer["pass_rate"])
    reference = extract_code(best["completion"])
    return Problem(row["id"], prompt, reference, ("", "\n".join(tests)), shown)


CALL = re.compile(r"assert (\w+)\(")


def tested_function(row: Mapping[str, Any]) -> str | None:
    """The one function an AceCode row tests, or None when the row cannot judge an answer.

    The tests were written by a model. A row is used only when all of its tests call the same
    function, they expect more than one value, and some program is known to pass every one.
    """
    calls = {match and match[1] for match in map(CALL.match, row["test_cases"])}
    expected = {test.rsplit("==", 1)[-1].strip() for test in row["test_cases"]}
    solved = max((answer["pass_rate"] for answer in row["inferences"]), default=0) == 1
    usable = len(row["test_cases"]) >= 5 and len(expected) > 1 and solved and len(calls) == 1
    return calls.pop() if usable else None


def solved_by_others(row: Mapping[str, Any]) -> float:
    """Share of the answers recorded in AceCode, all by other models, that pass every test."""
    return sum(answer["pass_rate"] == 1 for answer in row["inferences"]) / len(row["inferences"])


ACECODE_PARTS = {"test": 400, "dev": 200, "select": 96}


def split_acecode(
    rows: Iterable[Mapping[str, Any]], part: str, others: tuple[float, float] | None = None
) -> list[Mapping[str, Any]]:
    """Divide AceCode by a hash of the id. A function held out for measuring is never trained on.

    ``others`` keeps the problems of which other models solved a share in this range.
    """
    named = {
        row["id"]: (tested_function(row), row)
        for row in rows
        if others is None or others[0] <= solved_by_others(row) <= others[1]
    }
    usable = sorted(
        (item for item in named.values() if item[0]),
        key=lambda item: hashlib.sha256(item[1]["id"].encode()).hexdigest(),
    )
    first: dict[str, Mapping[str, Any]] = {}
    for name, row in usable:
        first.setdefault(name, row)
    held = list(first.items())[: sum(ACECODE_PARTS.values())]
    if part == "train":
        names = {name for name, _ in held}
        return [row for name, row in usable if name not in names]
    start = sum(size for name, size in ACECODE_PARTS.items() if name in _before(part))
    return [row for _, row in held[start : start + ACECODE_PARTS[part]]]


def _before(part: str) -> list[str]:
    names = list(ACECODE_PARTS)
    return names[: names.index(part)]


FORMATS = {"mbpp": from_mbpp, "humaneval": from_humaneval, "acecode": from_acecode}


def load_problems(name: str, limit: int | None = None) -> list[Problem]:
    """Load a registered dataset at its pinned revision."""
    from datasets import load_dataset

    entry = registry("datasets")[name]
    rows = load_dataset(
        entry["id"],
        entry.get("config"),
        data_files=entry.get("files"),
        split=entry["split"],
        revision=entry["revision"],
    )
    if "part" in entry:
        rows = split_acecode(rows, entry["part"], entry.get("others"))
    problems = [FORMATS[entry["format"]](row) for row in rows]
    return problems[:limit]


def fingerprint(problem: Problem) -> str:
    return " ".join(re.findall(r"\w+", problem.prompt.casefold()))


def check_overlap(train: Iterable[Problem], held_out: Iterable[Problem]) -> None:
    """Refuse to train on a problem that is also used to measure."""
    ids, prints = set(), set()
    for problem in train:
        ids.add(problem.id)
        prints.add(fingerprint(problem))
    shared = [p.id for p in held_out if p.id in ids or fingerprint(p) in prints]
    if shared:
        raise ConfigError(f"evaluation problems found in the training set: {', '.join(shared[:5])}")


def extract_code(answer: str) -> str:
    """The first fenced block of an answer, even when it was cut off, or the whole answer."""
    match = re.search(r"```(?:python|py)?[ \t]*\n(.*?)(?:\n```|\Z)", answer, re.DOTALL)
    return (match.group(1) if match else answer).strip()


def shape(code: str) -> str:
    """A form in which two programs are equal when they differ only in layout or comments."""
    try:
        return ast.dump(ast.parse(code))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return " ".join(code.split())
