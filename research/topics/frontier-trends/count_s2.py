"""Count the same directions as count.py in Semantic Scholar, as a second source.

OpenAlex refused some of the counts, among them the growth of agents trained by RL. Semantic Scholar
covers all of computer science and not only arXiv, and its stemming finds other word forms, so the
numbers of the two services are not to be mixed. Only growth relative to all language model papers
inside one service means something.

Usage: uv run python research/topics/frontier-trends/count_s2.py
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from count import DIRECTIONS, WINDOWS

PERIODS = [w for w in WINDOWS if not w.startswith("2024")]
SKIP = {"all computer science", "interpretability", "Muon optimizer", "video generation"}
TRIES = 6


def count(words: str, first: str, last: str) -> int:
    asked = urllib.parse.urlencode(
        {
            "query": words.replace(" AND ", " + ").replace(" OR ", " | "),
            "publicationDateOrYear": f"{first}:{last}",
            "fieldsOfStudy": "Computer Science",
            "fields": "title",
        }
    )
    url = f"https://api.semanticscholar.org/graph/v1/paper/search/bulk?{asked}"
    request = urllib.request.Request(url, headers={"User-Agent": "paper-counts/1.0"})
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(request, timeout=40) as reply:  # noqa: S310
                return json.load(reply)["total"]
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == TRIES - 1:
                raise
            time.sleep(2 * (attempt + 1))
    raise AssertionError


def main() -> None:
    out = Path(__file__).with_name("counts-s2.json")
    table = json.loads(out.read_text("utf-8")) if out.exists() else {}
    for period in reversed(PERIODS):
        for name in DIRECTIONS:
            if name in SKIP or period in table.setdefault(name, {}):
                continue
            try:
                table[name][period] = count(DIRECTIONS[name][1], *WINDOWS[period])
            except OSError as error:  # refused or too slow: the next run asks again
                print(f"{name}, {period}: {error}")
                continue
            out.write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
            time.sleep(1.1)  # the shared limit without a key is about one request a second
    before, _, now = PERIODS
    base = table["all language models"]
    print(f"{'':<38}", *(f"{p:>13}" for p in PERIODS), "  share x in a year")
    for name, row in table.items():
        if name in SKIP:
            continue
        cells = " ".join(f"{row.get(p, '-'):>13}" for p in PERIODS)
        known = all(p in r for r in (row, base) for p in (before, now))
        growth = (row[now] / base[now]) / (row[before] / base[before]) if known else float("nan")
        print(f"{name:<38} {cells} {growth:>10.2f}")


if __name__ == "__main__":
    main()
