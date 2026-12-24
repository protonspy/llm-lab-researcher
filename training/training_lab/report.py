"""Compare the runs of an experiment, with the spread across seeds."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from statistics import fmean, stdev
from typing import Any

SEEDS_NEEDED = 3


def read_results(folder: Path) -> dict[str, list[dict[str, Any]]]:
    """Result files grouped by configuration name, ordered by seed."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for path in sorted((folder / "results").glob("*.json")):
        result = json.loads(path.read_text(encoding="utf-8"))
        groups[result["name"]].append(result)
    return {name: sorted(runs, key=lambda run: run["seed"]) for name, runs in groups.items()}


def spread(values: list[float]) -> str:
    """Percentage points as ``mean ± standard deviation``, or the bare value for one seed."""
    mean = f"{100 * fmean(values):.1f}"
    return f"{mean} ± {100 * stdev(values):.1f}" if len(values) > 1 else mean


def compare(groups: dict[str, list[dict[str, Any]]]) -> str:
    """Markdown tables: the test sets first, then every round on the development sets."""
    lines = ["| Run | Seeds | Test set | Before | After | Change | Distinct before, after |"]
    lines.append("|---|---|---|---|---|---|---|")
    warnings = []
    others = [name for name, runs in groups.items() if "rounds" not in runs[0]]
    warnings += [
        f"{name}: not in the tables; the script of its experiment reads it" for name in others
    ]
    groups = {name: runs for name, runs in groups.items() if name not in others}
    for name, runs in groups.items():
        if len(runs) < SEEDS_NEEDED:
            warnings.append(f"{name}: {len(runs)} of {SEEDS_NEEDED} seeds, too few to conclude")
        if any(run["config"] != runs[0]["config"] for run in runs):
            warnings.append(f"{name}: its runs used different settings and should not be averaged")
        if any(run["uncommitted_changes"] for run in runs):
            warnings.append(f"{name}: run with uncommitted changes, so it cannot be repeated")
        for test in runs[0]["test"]["before"]:
            before = [run["test"]["before"][test] for run in runs]
            after = [run["test"]["after"][test] for run in runs]
            pairs = list(zip(before, after, strict=True))
            change = spread([b["pass_rate"] - a["pass_rate"] for a, b in pairs])
            distinct = f"{fmean(b['distinct'] for b in before):.2f}, "
            distinct += f"{fmean(a['distinct'] for a in after):.2f}"
            lines.append(
                f"| {name} | {len(runs)} | {test} | {spread([b['pass_rate'] for b in before])}"
                f" | {spread([a['pass_rate'] for a in after])} | {change} | {distinct} |"
            )
    lines += ["", "| Run | Development set | Pass rate by round, from round 0 |", "|---|---|---|"]
    for name, runs in groups.items():
        for dev in runs[0]["rounds"][0]["dev"]:
            rounds = range(min(len(run["rounds"]) for run in runs))
            path = [
                spread([run["rounds"][number]["dev"][dev]["pass_rate"] for run in runs])
                for number in rounds
            ]
            lines.append(f"| {name} | {dev} | {', '.join(path)} |")
    if warnings:
        lines += ["", *(f"- {warning}" for warning in warnings)]
    return "\n".join(lines)
