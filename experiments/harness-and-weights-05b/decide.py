"""Apply the decision rules of README.md to the files in results/.

Usage, from training/: uv run python ../experiments/harness-and-weights-05b/decide.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

SEEDS = (0, 1, 2)
DRAWS = 10_000
WIDTH = 1 - 0.05 / 7
TEST, WORDS = "acecode-test", "acecode-test with harness"


class Results:
    """Scores of every problem in every seed, and differences between them with intervals."""

    def __init__(self, folder: Path) -> None:
        self.runs = {p.stem: json.loads(p.read_text("utf-8")) for p in folder.glob("*.json")}
        dice = np.random.default_rng(0)
        count = len(self.runs["base-s0"]["test"][TEST]["single"]["passes"])
        self.problems = dice.integers(0, count, (DRAWS, count))
        self.seeds = dice.integers(0, len(SEEDS), (DRAWS, len(SEEDS)))

    def get(self, name: str, measure: str, words: bool = False, stage: str = "") -> np.ndarray:
        """One row per seed and one column per problem, between 0 and 1."""
        rows = []
        for seed in SEEDS:
            run = self.runs[f"{name}-s{seed}"]
            run = run["stages"][stage] if stage else run
            scores = run["test"][WORDS if words else TEST]
            one, eight = scores["single"], scores["several"]
            rows.append(
                {
                    "one": lambda one=one: np.array(one["passes"]) / one["samples"],
                    "chosen": lambda eight=eight: np.array(eight["chosen"], float),
                    "solved": lambda eight=eight: np.array(eight["passes"]) > 0,
                }[measure]()
            )
        return np.stack(rows).astype(float)

    def interval(self, scores: np.ndarray) -> tuple[float, float, float]:
        """Mean and interval in points, resampling problems and seeds together."""
        means = np.zeros(DRAWS)
        for column in range(len(SEEDS)):
            rows = scores[self.seeds[:, column]]
            means += np.take_along_axis(rows, self.problems, axis=1).mean(axis=1) / len(SEEDS)
        low, high = np.quantile(means, [(1 - WIDTH) / 2, (1 + WIDTH) / 2])
        return 100 * scores.mean(), 100 * low, 100 * high


def show(label: str, found: tuple[float, float, float]) -> None:
    mean, low, high = found
    print(f"  {label:<58} {mean:+5.1f}  [{low:+.1f}, {high:+.1f}]")


def decide(r: Results) -> dict[str, str]:
    verdicts = {}
    base, base_words = r.get("base", "one"), r.get("base", "one", words=True)
    grpo = r.get("grpo", "one", stage="48")

    def tell(name: str, supports: bool, contradicts: bool) -> None:
        verdict = "supports" if supports else "contradicts" if contradicts else "not detected"
        verdicts[name] = verdict
        print(f"  => {name}: {verdict}\n")

    def difference(label: str, a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
        found = r.interval(a - b)
        show(label, found)
        return found

    print("Scores (mean of the seeds, %): one answer | chosen | solved | with the words: same")
    arms = [("base", ""), ("grpo", "48"), ("grpo", ""), ("passing", ""), ("shuffled", "")]
    arms += [("self-harness", ""), ("self-distill", "")]
    for name, stage in arms:
        cells = [
            100 * r.get(name, m, w, stage).mean() for w in (False, True) for m in
            ("one", "chosen", "solved")
        ]  # fmt: skip
        print(f"  {name + ' ' + stage:<18}" + " ".join(f"{cell:6.1f}" for cell in cells))
    searches = [(f"search-{k}", s) for k, s in (("informed", "4"), ("informed", ""), ("blind", ""),
                ("list", ""), ("swap", ""), ("loop", ""))]  # fmt: skip
    for name, stage in searches:
        cells = [100 * r.get(name, m, False, stage).mean() for m in ("one", "chosen", "solved")]
        print(f"  {name + ' ' + stage:<18}" + " ".join(f"{cell:6.1f}" for cell in cells))

    print("\nPlacebo")
    placebo = difference("shuffled - base", r.get("shuffled", "one"), base)
    real = difference("grpo - shuffled", grpo, r.get("shuffled", "one"))
    credited = placebo[1] <= 0 and real[1] > 0
    verdicts["placebo"] = "verdicts matter" if credited else "gain not credited to the verdicts"
    print(f"  => {verdicts['placebo']}\n")

    print("H1, gains add up (harness = words and choice)")
    harness = r.get("base", "chosen", words=True)
    both = r.get("grpo", "chosen", words=True, stage="48")
    before = difference("harness on the starting weights", harness, base)
    after = difference("harness on the trained weights", both, grpo)
    show("change in what it adds", r.interval((both - grpo) - (harness - base)))
    over_harness = difference("both - harness alone", both, harness)
    over_weights = difference("both - weights alone", both, grpo)
    together = over_harness[1] > 0 and over_weights[1] > 0
    kept = before[0] > 0 and after[0] >= 0.75 * before[0]
    tell("H1", together and kept, min(over_harness[0], over_weights[0]) <= 0)

    print("H2, substitutes (words, one answer)")
    trained, trained_words = r.get("self-harness", "one"), r.get("self-harness", "one", words=True)
    words = difference("words on the starting weights", base_words, base)
    left = difference("words on the trained weights", trained_words, trained)
    change = r.interval((trained_words - trained) - (base_words - base))
    show("change in what they add", change)
    reached = difference("trained, no words - starting, words", trained, base_words)
    # A better model leaves less to gain whatever it was trained on. Only a larger loss than after
    # training without the words is a sign that the words themselves were absorbed.
    plain, plain_words = r.get("passing", "one"), r.get("passing", "one", words=True)
    difference("words on weights trained without them", plain_words, plain)
    extra = r.interval((trained_words - trained) - (plain_words - plain))
    show("change beyond that of weights trained without them", extra)
    if words[1] <= 0:
        verdicts["H2"] = "cannot be tested, the words do not help"
        print(f"  => H2: {verdicts['H2']}\n")
    else:
        shrunk = left[0] <= 0.5 * words[0] and change[2] < 0 and reached[0] >= -1
        tell("H2", shrunk and extra[2] < 0, left[0] >= 0.75 * words[0])
        if shrunk and extra[2] >= 0:
            verdicts["H2"] = (
                "not detected, the words lose value but no more than after any training"
            )
            print(f"     {verdicts['H2']}\n")

    print("H3, the model cannot write its harness")
    informed, blind = r.get("search-informed", "one", stage="4"), r.get("search-blind", "one")
    gap = difference("informed - blind", informed, blind)
    gains = [difference("informed - base", informed, base), difference("blind - base", blind, base)]
    difference("written by hand - base", r.get("search-list", "one"), base)
    unable = gap[1] <= 0 and all(gain[1] <= 0 for gain in gains)
    tell("H3", unable, gap[1] > 0 and gains[0][1] > 0)

    print("H4, failures matter")
    gap = difference("grpo - passing", grpo, r.get("passing", "one"))
    tell("H4", gap[1] > 0, gap[2] < 0 or (gap[1] > -1.5 and gap[2] < 1.5))

    print("H5, only sharpening")
    first = difference("grpo - base, one answer", grpo, base)
    solved = difference(
        "grpo - base, solved in eight",
        r.get("grpo", "solved", stage="48"),
        r.get("base", "solved"),
    )
    tell("H5", first[1] <= 0 and solved[1] <= 0, first[1] > 0 and solved[1] > 0)

    print("H6, a better model improves better")
    gap = difference("trained writer - starting writer", r.get("search-swap", "one"), informed)
    tell("H6", gap[1] > 0, gap[2] < 0)

    print("The loop, at equal samples")
    loop = r.get("search-loop", "one")
    gaps = [
        difference("loop - weights alone, twice", loop, r.get("grpo", "one")),
        difference("loop - harness alone, twice", loop, r.get("search-informed", "one")),
    ]
    tell("loop", all(g[1] > 0 for g in gaps), any(g[2] < 0 for g in gaps))
    return verdicts


if __name__ == "__main__":
    default = Path(__file__).parent / "results"
    print(json.dumps(decide(Results(Path(sys.argv[1]) if sys.argv[1:] else default)), indent=1))
