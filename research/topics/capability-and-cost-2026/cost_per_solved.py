"""Recompute the cost tables of this dossier from the leaderboard rows beside it.

Run with `uv run python research/topics/capability-and-cost-2026/cost_per_solved.py`.
ARC-AGI-2 rows hold the mean cost of one task and the share solved, so they count as one task tried.
Copilot Fusion is left out of the records, because it is a product and not one model.
"""

import csv
from datetime import date
from math import exp, log
from pathlib import Path

ROWS = Path(__file__).with_name("cost-per-solved-2026-12-24.csv")
TERMINAL, ARC = "terminal-bench-4.1", "arc-agi-2"
STEPS = [
    ("Opus 4.8", "Opus 5.6"),
    ("Sonnet 5", "Sonnet 5.6"),
    ("Fable 5", "Fable 5.2"),
    ("GPT-5.6 Sol", "GPT-6.2 Sol"),
    ("GPT-6 Astra", "GPT-6.3 Astra"),
    ("DeepSeek V4 Pro 0813", "DeepSeek V4.1 Flash 1214"),
    ("DeepSeek V4.1 Flash 1017", "DeepSeek V4.1 Flash 1214"),
    ("Kimi K3", "Kimi K3.1 Pro"),
]


def load(board: str) -> list[dict[str, str]]:
    with ROWS.open(encoding="utf-8", newline="") as file:
        return [row for row in csv.DictReader(file) if row["board"] == board]


def share(row: dict[str, str]) -> float:
    return float(row["solved"]) / float(row["tasks_tried"])


def per_solved(row: dict[str, str]) -> float:
    return float(row["cost_usd"]) / float(row["solved"])


def records(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Return the best row of each release date that beats every earlier date."""
    best, found = 0.0, []
    for day in sorted({row["release_date"] for row in rows}):
        top = max((row for row in rows if row["release_date"] == day), key=share)
        if share(top) > best:
            best = share(top)
            found.append(top)
    return found


def split(old: dict[str, str], new: dict[str, str]) -> dict[str, float]:
    """Split the change of cost per solved task into factors whose product is the whole."""

    def tokens(row: dict[str, str]) -> float:
        return float(row["total_tokens"]) / float(row["tasks_tried"])

    def price(row: dict[str, str]) -> float:
        return float(row["cost_usd"]) / float(row["total_tokens"])

    return {
        "cheaper": per_solved(old) / per_solved(new),
        "more solved": share(new) / share(old),
        "fewer tokens": tokens(old) / tokens(new),
        "cheaper token": price(old) / price(new),
    }


def yearly_factor(rows: list[dict[str, str]]) -> float:
    """Return by how much cost per solved task divides in a year, from a line through the logs."""

    days = [date.fromisoformat(row["release_date"]).toordinal() / 365.25 for row in rows]
    logs = [log(per_solved(row)) for row in rows]
    middle, level = sum(days) / len(days), sum(logs) / len(logs)
    slope = sum((x - middle) * (y - level) for x, y in zip(days, logs, strict=True))
    return exp(-slope / sum((x - middle) ** 2 for x in days))


def main() -> None:
    terminal, arc = load(TERMINAL), load(ARC)
    single = [row for row in terminal if row["model"] != "Copilot Fusion"]
    for name, rows in ((TERMINAL, single), (ARC, arc)):
        print(f"\n{name}: record holders")
        for row in records(rows):
            print(
                f"  {row['release_date']} {row['model']:<44} {row['effort']:<6} {share(row):6.1%}"
                f"  ${per_solved(row):7.2f} per solved task"
            )
    recent = [row for row in records(single) if row["release_date"] >= "2026-05"]
    print(f"\nTerminal-Bench records since May: divided by {yearly_factor(recent):.0f} a year")
    print("\nfrom -> to, at maximum effort: factors that multiply to the whole")
    at_max = {row["model"]: row for row in terminal if row["effort"] == "max"}
    for old, new in STEPS:
        parts = split(at_max[old], at_max[new])
        print(f"  {old} -> {new}: " + ", ".join(f"{k} {v:.2f}" for k, v in parts.items()))


if __name__ == "__main__":
    main()
