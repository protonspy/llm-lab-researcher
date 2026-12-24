"""Does the gain from the same skills last from one model to the next?

Hypothesis H6 says that what is written outside the weights outlives its model. SkillsBench ran
three Claude Opus releases in Claude Code and two GPT releases in Codex, with and without the skills
of the task. We take the runs that the reanalysis 2611.33943 published, keep the tasks that both
models of a pair ran both ways, and compare the gain task by task.

The gain can shrink in two ways: the skills stop helping, or the model solves more without them. So
besides the points gained we print the share of the failures without skills that the skills remove.

What an independent check on 2026-12-24 found about the data:
- Opus 4.5 and 4.6 are a clean pair: same version of Claude Code, same limits, tasks and skills.
  The published table keeps the first three runs that did not time out, out of five. With all five
  runs the fall is 11.3 points, and 9.1 if a timeout counts as a failure.
- The other pairs join a round of January and February 2026 with one of May. Harness, effort and
  some time limits changed in between, and tests or build files in part of the tasks (the skills in
  one). A change there is not due to the model alone.
- "GPT-5.2" is gpt-5.2-codex.
- Tasks were admitted because skills visibly helped, and Opus 4.5 was among the models used for it.
  At most about 8 points of its fall to Opus 4.6 could come from that; the direct test finds none
  but is too weak to exclude it.

Usage: uv run --with numpy python research/topics/frontier-trends/skill_lift.py
"""

from __future__ import annotations

import csv
import hashlib
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np

COMMIT = "f031f04ed50d089d99473d6ead0d1c6fa19157ec"
SOURCE = (
    f"https://raw.githubusercontent.com/rrrrr4788/skillsbench-lift-reanalysis/{COMMIT}"
    "/data/provenance_tables/S02/normalized_trials.csv"
)
SHA256 = "a59e586ed0676c19f71bbe8b1470105d4329d54f6a3d5cd35e15f5a630fe7e1f"
CACHE = Path(__file__).resolve().parents[3] / ".lab" / "data" / "skillsbench"
CONFIG = {
    "Opus 4.5": "v1.0|v1-harness|Claude Code Opus 4.5",
    "Opus 4.6": "v1.0|v1-harness|Claude Code Opus 4.6",
    "Opus 4.7": "v1.1|claude-code|claude-opus-4-7",
    "GPT-5.2": "v1.0|v1-harness|Codex GPT-5.2",
    "GPT-5.5": "v1.1|codex|gpt-5.5",
}
PAIRS = [
    ("Opus 4.5", "Opus 4.6"),
    ("Opus 4.6", "Opus 4.7"),
    ("Opus 4.5", "Opus 4.7"),
    ("GPT-5.2", "GPT-5.5"),
]
# Their skills state scoring rules that the task text leaves out (2611.33943#C2).
LEAKY = {"earthquake-plate-calculation", "protein-expression-analysis", "flood-risk-analysis"}
DRAWS = 20_000

Cells = dict[tuple[str, str, str], list[float]]


def load() -> list[dict[str, str]]:
    path = CACHE / "normalized_trials.csv"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(SOURCE, timeout=120) as reply:
            path.write_bytes(reply.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{path} is not the file this analysis was written for")
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def cells(rows: list[dict[str, str]], *, timeouts: bool, leaky: bool) -> Cells:
    """Rewards by model, task and mode. A timeout without a reward is a failure."""
    names = {config: name for name, config in CONFIG.items()}
    found: Cells = defaultdict(list)
    for row in rows:
        if row["config_id"] not in names or row["included_in_standard"] != "True":
            continue
        if (not timeouts and row["is_timeout"] == "True") or (not leaky and row["task"] in LEAKY):
            continue
        key = names[row["config_id"]], row["task"], row["normalized_mode"]
        found[key].append(float(row["reward_float"] or 0))
    return found


def compare(found: Cells, old: str, new: str, rng: np.random.Generator) -> float:
    keys = [(m, mode) for m in (old, new) for mode in ("without", "with")]
    tasks = sorted({t for _, t, _ in found if all((m, t, mode) in found for m, mode in keys)})
    # columns: old without, old with, new without, new with
    score = np.array([[np.mean(found[m, t, mode]) for m, mode in keys] for t in tasks]) * 100
    change = (score[:, 3] - score[:, 2]) - (score[:, 1] - score[:, 0])
    picked = rng.integers(len(tasks), size=(DRAWS, len(tasks)))
    mean = score[picked].mean(axis=1)
    lift = mean[:, [1, 3]] - mean[:, [0, 2]]
    removed = lift / (100 - mean[:, [0, 2]]) * 100
    flips = rng.choice([-1.0, 1.0], size=(DRAWS, len(tasks)))
    p = (1 + np.sum(np.abs((flips * change).mean(axis=1)) >= abs(change.mean()) - 1e-9)) / (
        DRAWS + 1
    )

    def interval(draws: np.ndarray) -> str:
        low, high = np.quantile(draws, [0.025, 0.975])
        return f"[{low:+6.1f}, {high:+6.1f}]"

    bare = score.mean(axis=0)
    gain = bare[[1, 3]] - bare[[0, 2]]
    share = gain / (100 - bare[[0, 2]]) * 100
    print(f"  {old} to {new}, {len(tasks)} tasks")
    for i, name in enumerate((old, new)):
        print(
            f"    {name:<9} without {bare[2 * i]:5.1f}  with {bare[2 * i + 1]:5.1f}  "
            f"gain {gain[i]:5.1f} {interval(lift[:, i])}  failures removed {share[i]:5.1f}%"
        )
    print(
        f"    change of the gain {change.mean():+6.1f} {interval(lift[:, 1] - lift[:, 0])} "
        f"p = {p:.3f}; of the failures removed {share[1] - share[0]:+6.1f} "
        f"{interval(removed[:, 1] - removed[:, 0])}"
    )
    return float(p)


def holm(values: list[float]) -> list[float]:
    """Correct p values for having been tested together."""
    corrected, highest = [0.0] * len(values), 0.0
    for rank, i in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        highest = max(highest, min(1.0, (len(values) - rank) * values[i]))
        corrected[i] = highest
    return corrected


def main() -> None:
    rows = load()
    for title, options in {
        "All tasks, a timeout counts as a failure": {"timeouts": True, "leaky": True},
        "Without timeouts": {"timeouts": False, "leaky": True},
        "Without three tasks whose skills state scoring rules": {"timeouts": True, "leaky": False},
    }.items():
        print(title)
        rng, found = np.random.default_rng(0), cells(rows, **options)
        p = [compare(found, old, new, rng) for old, new in PAIRS]
        print("  p after Holm:", ", ".join(f"{x:.3f}" for x in holm(p)))


if __name__ == "__main__":
    main()
