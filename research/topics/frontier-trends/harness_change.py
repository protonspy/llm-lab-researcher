"""Does the lead of a harness survive a change of model? A test on the runs HarnessTax released.

The paper (2612.05657) compares harnesses within one model. It does not test the change from Claude
Opus 4.8 to Opus 5.5. We do, on its table of results and without running an agent.

Fixed before the test ran, though its table of success rates had been seen:
- for each pair of harnesses and each benchmark, the change of the gap in success and of the cost
  ratio, with tasks as the unit of resampling and the same tasks drawn for both models;
- Holm correction over the 12 changes in success and, apart, over the 12 in cost.

Added after the first result:
- the same cost test with the tokens of both models at the prices of Opus 4.8, because Opus 5.5 has
  a deeper discount for cached input, which alone would favour a harness that reads more from cache;
- one figure per pair of harnesses, the mean over the four benchmarks.

Added after an independent check, which reproduced the figures and rejected our first explanation:
- the mean over Terminal-Bench 4 and Terminal-Bench Science alone. On the other two benchmarks Codex
  reached Opus 4.8 through a translated API format that lost cached input, and Opus 5.5 through its
  own format (Appendix G.1 of the paper), so there the model is not the only change;
- cost ratios over the tasks for which both harnesses have a cost, as the paper does.

Codex keeps one release throughout. Pi does too, except on Terminal-Bench 2.0. Claude Code is newer
with Opus 5.5, except on Terminal-Bench Science. At equal prices all cache writes count as 5-minute
writes, though Claude Code used the dearer 1-hour ones with Opus 4.8 on Terminal-Bench 2.0.

Usage: uv run --with numpy python research/topics/frontier-trends/harness_change.py
"""

from __future__ import annotations

import csv
import hashlib
import urllib.request
import warnings
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

SITE = "https://huggingface.co/datasets/melissapan/harnesstax/resolve/main/"
FOLDER = Path(__file__).parents[3] / ".lab" / "data" / "harnesstax"
SHA256 = {
    "runs.csv": "410a143f257eececc3a3f63061a549ad2a75749850c1cbab4d4f1172e5a83e03",
    "percall/end_to_end_runs.csv": (
        "e47b78d06ac028d11a95418411ecaa949c754a95087bd864f62c297d4f0840fc"
    ),
    "percall/tb_science_runs.csv": (
        "5cfe0f331d0180d6c6f4a94340974d2a13e00cfd829410f66b32c862ab6a34cf"
    ),
}
# Dollars per million tokens of Opus 4.8: fresh input, cache write (5 minutes), cache read, output.
PRICES = np.array([5.0, 6.25, 0.5, 25.0])
MODELS = ("opus48", "opus55")
HARNESSES = ("cc", "codex", "pi")
BENCHMARKS = ("swe", "tb2", "tb4", "science")
SAME_SETUP = ("tb4", "science")
PAIRS = list(combinations(range(len(HARNESSES)), 2))
SCORE, COST, REPRICED = range(3)
DRAWS = 20_000


def rows(name: str) -> list[dict]:
    """Read one table of the release, downloading it once and checking that it is the same one."""
    file = FOLDER / name
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(SITE + name, timeout=60) as answer:  # noqa: S310
            file.write_bytes(answer.read())
    if hashlib.sha256(file.read_bytes()).hexdigest() != SHA256[name]:
        raise SystemExit(f"{file} is not the release this script was written for")
    with file.open(encoding="utf-8", newline="") as text:
        return list(csv.DictReader(text))


def repriced() -> dict[str, float]:
    """Cost of each run at the prices of Opus 4.8, from its tokens."""
    names = {
        "percall/end_to_end_runs.csv": ("uncached_input", "cache_write", "cache_read", "output"),
        "percall/tb_science_runs.csv": (
            "rec_fresh_input",
            "rec_cache_write",
            "rec_cache_read",
            "rec_output",
        ),
    }
    return {
        row["run_key"]: float(np.dot([float(row[c]) for c in columns], PRICES)) / 1e6
        for name, columns in names.items()
        for row in rows(name)
        if all(row[c] for c in columns)
    }


def load() -> dict[str, np.ndarray]:
    """Per benchmark, an array of tasks x models x harnesses x (score, cost, repriced cost)."""
    same_price = repriced()
    cells = defaultdict(list)
    for row in rows("runs.csv"):
        if row["study"] == "end-to-end" and row["model"] in MODELS:
            values = (row["score"], row["cost_usd"] or "nan", same_price.get(row["run_key"], "nan"))
            key = row["benchmark"], row["task"], row["model"], row["harness"]
            cells[key].append([float(v) for v in values])
    tasks = {b: sorted({task for bench, task, *_ in cells if bench == b}) for b in BENCHMARKS}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # a task whose runs all lack a cost
        return {
            b: np.array(
                [
                    [[np.nanmean(cells[b, t, m, h], axis=0) for h in HARNESSES] for m in MODELS]
                    for t in tasks[b]
                ]
            )
            for b in BENCHMARKS
        }


def gaps(data: np.ndarray, weights: np.ndarray, kind: int) -> np.ndarray:
    """Difference in success, or log of the cost ratio, as draws x models x pairs of harnesses.

    `weights` holds how often each draw takes each task. A task counts for a pair of harnesses only
    when both have a value.
    """
    values = data[..., kind]
    out = []
    for a, b in PAIRS:
        both = ~np.isnan(values[:, :, a] + values[:, :, b])
        sums = [weights @ np.where(both, values[:, :, h], 0) for h in (a, b)]
        if kind == SCORE:
            out.append((sums[0] - sums[1]) / (weights @ both))
        else:
            out.append(np.log(sums[0] / sums[1]))
    return np.stack(out, axis=-1)


def holm(p: np.ndarray) -> np.ndarray:
    order = np.argsort(p)
    out = np.empty(len(p))
    out[order] = np.minimum(np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)), 1)
    return out


def report(names: list[str], seen: np.ndarray, drawn: np.ndarray, kind: int) -> None:
    """One line per comparison. `seen` is models x comparisons, `drawn` has the draws in front."""

    def show(value: float) -> str:
        return f"{100 * value:+6.1f}" if kind == SCORE else f"{np.exp(value):6.2f}"

    def digits(value: float) -> str:
        return "<0.001" if value < 0.001 else f"{value:6.3f}"

    change, draws = seen[1] - seen[0], drawn[:, 1] - drawn[:, 0]
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    p = (1 + np.sum(np.abs(draws - change) >= np.abs(change), axis=0)) / (1 + len(draws))
    for i, corrected in enumerate(holm(p)):
        interval = f"{show(change[i])} [{show(low[i])}, {show(high[i])}]"
        print(
            f"  {names[i]:22}{show(seen[0, i])} {show(seen[1, i])}  {interval}"
            f"  {digits(p[i])} {digits(corrected)}"
        )


def main() -> None:
    data, rng = load(), np.random.default_rng(0)
    means = {b: np.nanmean(d, axis=0) for b, d in data.items()}
    weights = {
        b: rng.multinomial(len(d), np.full(len(d), 1 / len(d)), size=DRAWS).astype(float)
        for b, d in data.items()
    }
    print("Success in %, dollars per run, dollars at the prices of Opus 4.8 (runs without tokens)")
    for b in BENCHMARKS:
        for m, model in enumerate(MODELS):
            cells = "  ".join(
                f"{h} {100 * s:5.1f} ${c:5.2f} ${r:5.2f} ({np.isnan(data[b][:, m, i, 2]).sum()})"
                for i, (h, (s, c, r)) in enumerate(zip(HARNESSES, means[b][m], strict=True))
            )
            print(f"  {b:8}{model:7} {len(data[b])} tasks  {cells}")

    pairs = [f"{HARNESSES[a]} - {HARNESSES[b]}" for a, b in PAIRS]
    titles = ("Gap in success, points", "Cost ratio", "Cost ratio at the prices of Opus 4.8")
    for kind, title in enumerate(titles):
        print(f"\n{title}: {MODELS[0]}, {MODELS[1]}, change [95% interval], p, p after Holm")
        seen = {b: gaps(d, np.ones((1, len(d))), kind)[0] for b, d in data.items()}
        drawn = {b: gaps(d, weights[b], kind) for b, d in data.items()}
        names = [f"{b:8}{pair}" for b in BENCHMARKS for pair in pairs]
        both = [np.concatenate([x[b] for b in BENCHMARKS], axis=-1) for x in (seen, drawn)]
        report(names, *both, kind)
        for title_mean, group in (("four benchmarks", BENCHMARKS), ("tb4 and science", SAME_SETUP)):
            print(f"  mean over {title_mean}")
            report(pairs, *(np.mean([x[b] for b in group], axis=0) for x in (seen, drawn)), kind)


if __name__ == "__main__":
    main()
