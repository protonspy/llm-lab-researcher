"""Apply the decision rules of README.md to the files in results/.

Usage: uv run --project training python experiments/coding-harness-loop/decide.py
With ``--power`` it reports instead how large a difference this design can detect, on made-up data.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

SEEDS = (0, 1, 2)
DRAWS = 10_000
QUESTIONS = 5
WIDTH = 1 - 0.05 / QUESTIONS
FRAGILE = 3.0  # points of spread between seeds, see README.md
ABSENT = 5.0  # points; a gain counts as absent when the whole interval is below this
SAME_BUDGET = 0.02  # largest difference between arms in attempts spent
TEST = "acecode-hard-test"
ARMS = ("base", "weights", "harness", "harness-blind", "loop")

Interval = tuple[float, float, float]


class Bootstrap:
    """Mean and interval of a table of seeds by problems, resampling both."""

    def __init__(self, problems: int, draws: int = DRAWS) -> None:
        dice = np.random.default_rng(0)
        # How often each problem is drawn, so that one product gives the mean of every draw.
        self.counts = dice.multinomial(problems, np.full(problems, 1 / problems), draws) / problems
        self.seeds = dice.integers(0, len(SEEDS), (draws, len(SEEDS)))

    def __call__(self, scores: np.ndarray) -> Interval:
        means = np.take_along_axis(self.counts @ scores.T, self.seeds, axis=1).mean(axis=1)
        low, high = np.quantile(means, [(1 - WIDTH) / 2, (1 + WIDTH) / 2])
        return 100 * scores.mean(), 100 * low, 100 * high


def table(runs: dict[str, dict], arm: str, cell: str, test: str = TEST) -> np.ndarray:
    """Share of attempts that solve each problem, one row per seed.

    A loop that never kept an edit has no cell for its harness, which is then the starting one, so
    the starting model in it is ``base``. Its trained weights in that harness are then ``final``.
    """
    rows = []
    for seed in SEEDS:
        cells = runs[f"{arm}-s{seed}"]["cells"]
        if cell not in cells:
            cells = runs[f"base-s{seed}"]["cells"] if cell == "harness" else cells
            cell_scores = cells["final"]
        else:
            cell_scores = cells[cell]
        scores = cell_scores["test"][test]
        rows.append(np.array(scores["passes"]) / scores["samples"])
    return np.stack(rows)


def decide(runs: dict[str, dict]) -> dict[str, str]:
    missing = [f"{a}-s{s}" for a in ARMS for s in SEEDS if f"{a}-s{s}" not in runs]
    if missing:
        raise SystemExit(f"no verdict before every run is there; missing: {', '.join(missing)}")
    spent = {
        arm: [sum(runs[f"{arm}-s{s}"]["spent"].get(k, 0) for k in ("training", "editing"))
              for s in SEEDS] for arm in ARMS[1:]
    }  # fmt: skip
    print("Attempts spent, by seed:", spent)
    counts = [n for each in spent.values() for n in each]
    if max(counts) - min(counts) > SAME_BUDGET * max(counts):
        print("  WARNING: the arms did not spend the same, so no arm may be called better")

    bootstrap = Bootstrap(table(runs, "base", "final").shape[1])
    verdicts: dict[str, str] = {}

    def gap(label: str, a: np.ndarray, b: np.ndarray) -> Interval:
        found = bootstrap(a - b)
        seeds = 100 * (a - b).mean(axis=1).std(ddof=1)
        mark = "  fragile" if seeds > FRAGILE else ""
        print(f"  {label:<52} {found[0]:+5.1f}  [{found[1]:+.1f}, {found[2]:+.1f}]  "
              f"seeds {seeds:.1f}{mark}")  # fmt: skip
        return found

    def tell(name: str, supports: bool, contradicts: bool) -> None:
        verdicts[name] = (
            "supports" if supports else "contradicts" if contradicts else "not detected"
        )
        print(f"  => {name}: {verdicts[name]}\n")

    print("\nSolved, mean of the seeds (%)")
    for arm in ARMS:
        cells = runs[f"{arm}-s0"]["cells"]
        parts = [f"{t} {100 * table(runs, arm, 'final', t).mean():.1f}"
                 for t in cells["final"]["test"]]  # fmt: skip
        parts += [f"[{c}] {100 * table(runs, arm, c).mean():.1f}" for c in cells if c != "final"]
        print(f"  {arm:<14}", " | ".join(parts))

    base, weights = table(runs, "base", "final"), table(runs, "weights", "final")
    harness, loop = table(runs, "harness", "final"), table(runs, "loop", "final")
    blind = table(runs, "harness-blind", "final")

    print("\nQ1, the loop beats either half at equal attempts")
    over_weights = gap("loop - weights alone", loop, weights)
    over_harness = gap("loop - harness alone", loop, harness)
    tell("Q1", over_weights[1] > 0 and over_harness[1] > 0,
         over_weights[2] < 0 or over_harness[2] < 0)  # fmt: skip

    print("Q2, the model improves its own harness")
    gained = gap("harness alone - start", harness, base)
    informed = gap("informed editor - blind editor", harness, blind)
    tell("Q2", gained[1] > 0 and informed[1] > 0, gained[1] <= 0 and gained[2] < ABSENT)

    # Shown beside the verdicts, which do not rest on them.
    print("Beside the verdicts")
    gap("weights alone - start", weights, base)
    gap("loop - start with 16 calls", loop, table(runs, "base", "more"))
    gap("loop, its weights in the starting harness - start", table(runs, "loop", "weights"), base)
    gap("loop, its harness on the starting weights - start", table(runs, "loop", "harness"), base)
    gap("weights alone - start, one call and no harness",
        table(runs, "weights", "bare"), table(runs, "base", "bare"))  # fmt: skip
    editors(runs)
    return verdicts


def editors(runs: dict[str, dict]) -> None:
    """The mean effect of an edit by the starting and by the trained model, for each seed."""
    print("\nEdits of the starting harness, solved by the starting model (points over no edit)")
    for seed in SEEDS:
        found = runs[f"loop-s{seed}"]["editors"]
        for who in ("starting", "trained"):
            if who in found:
                rates = [100 * (e["solved"] - found["unedited"]) for e in found[who]["edits"]]
                usable = f"{found[who]['usable']}/{found[who]['asked']}"
                mean = f"{np.mean(rates):+.1f}" if rates else "none"
                print(f"  seed {seed} {who:<9} mean {mean}, usable replies {usable}")


def power() -> None:
    """How often a true gain is detected when problems differ in difficulty as they do here."""
    dice, problems, samples, trials = np.random.default_rng(1), 400, 4, 200
    bootstrap = Bootstrap(problems, 1000)
    print("true gain, spread of seeds: share of 200 made-up experiments whose interval excludes 0")
    for spread in (0.0, 1.5, 3.0):
        for gain in (0, 3, 5, 7, 10):
            hits = 0
            for _ in range(trials):
                skill = dice.beta(0.5, 0.5, problems)
                shift = (gain + dice.normal(0, spread, (len(SEEDS), 1))) / 100
                rates = np.clip(skill + shift * 8 * skill * (1 - skill), 0, 1)
                a = dice.binomial(samples, rates) / samples
                b = dice.binomial(samples, np.tile(skill, (len(SEEDS), 1))) / samples
                _, low, high = bootstrap(a - b)
                hits += low > 0 or high < 0
            print(f"  {gain:>2} points, seeds {spread:.1f}: {hits / trials:.2f}")


if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    else:
        folder = Path(__file__).parent / "results"
        found = {p.stem: json.loads(p.read_text("utf-8")) for p in folder.glob("*.json")}
        print(json.dumps(decide(found), indent=1))
