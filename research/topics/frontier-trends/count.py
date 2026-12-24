"""Count arXiv papers per direction and quarter, to see where research is moving.

The words were chosen on 2026-12-24 before anything was counted. They are matched in abstracts, so a
direction with a fashionable name is counted better than one without. Read the growth of a direction
against that of `all language models`, not alone.

Usage: uv run python research/topics/frontier-trends/count.py
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

LLM = 'abs:"language model" OR abs:"language models" OR abs:LLM OR abs:LLMs'
FIELDS = "cat:cs.CL OR cat:cs.LG OR cat:cs.AI OR cat:cs.CV OR cat:cs.RO OR cat:cs.MA OR cat:cs.SE"
# direction: (hypothesis it speaks to, query)
DIRECTIONS = {
    "all AI papers": ("base", FIELDS),
    "all language models": ("base", LLM),
    "language agents": ("H1", f"({LLM}) AND (abs:agent OR abs:agents OR abs:agentic)"),
    "agents trained by RL": (
        "H1",
        f'({LLM}) AND (abs:agent OR abs:agents OR abs:agentic) AND abs:"reinforcement learning"',
    ),
    "RL for reasoning": ("H1", 'abs:GRPO OR abs:RLVR OR abs:"verifiable rewards"'),
    "self-improvement": (
        "H2",
        f'({LLM}) AND (abs:"self-improving" OR abs:"self-improvement" OR abs:"self-evolving" OR '
        'abs:"self-evolution")',
    ),
    "agent harness": ("H2", f"({LLM}) AND (abs:harness OR abs:harnesses)"),
    "automated research": (
        "H2",
        'abs:"AI scientist" OR abs:"AI scientists" OR abs:"automated research" OR '
        'abs:"autonomous research" OR abs:"autoresearch" OR abs:"research agents"',
    ),
    "agent memory": (
        "H3",
        f'({LLM}) AND (abs:"agent memory" OR abs:"long-term memory" OR abs:"memory system" OR '
        'abs:"memory systems")',
    ),
    "continual learning of language models": ("H3", f'({LLM}) AND abs:"continual learning"'),
    "test-time training": ("H3", 'abs:"test-time training"'),
    "world models": ("H4", 'abs:"world model" OR abs:"world models"'),
    "vision-language-action": ("H4", 'abs:"vision-language-action" OR abs:VLA'),
    "video generation": ("H4", 'abs:"video generation"'),
    "test-time compute": (
        "H5",
        f'({LLM}) AND (abs:"test-time scaling" OR abs:"inference-time scaling" OR '
        'abs:"test-time compute" OR abs:"best-of-N")',
    ),
    "self- and on-policy distillation": (
        "other",
        f'({LLM}) AND (abs:"self-distillation" OR abs:"on-policy distillation")',
    ),
    "diffusion language models": (
        "other",
        'abs:"diffusion language model" OR abs:"diffusion language models" OR '
        'abs:"diffusion LLM" OR abs:"diffusion LLMs"',
    ),
    "interpretability": (
        "other",
        f'({LLM}) AND (abs:"mechanistic interpretability" OR abs:"sparse autoencoder" OR '
        'abs:"sparse autoencoders")',
    ),
    "reward hacking": ("other", 'abs:"reward hacking"'),
}
QUARTERS = [(y, q) for y in (2024, 2025, 2026) for q in (1, 2, 3, 4)][3:]
LAST_DAY = "20261220"  # the newest papers are still being announced


def window(year: int, quarter: int) -> str:
    first = 3 * quarter - 2
    end = f"{year}{first + 2:02d}{(31, 30, 30, 31)[quarter - 1]}"
    return f"submittedDate:[{year}{first:02d}010000 TO {min(end, LAST_DAY)}2359]"


def count(query: str) -> int:
    asked = urllib.parse.urlencode({"search_query": query, "max_results": 0})
    request = urllib.request.Request(
        f"https://export.arxiv.org/api/query?{asked}", headers={"User-Agent": "paper-counts/1.0"}
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=60) as reply:  # noqa: S310
                found = re.search(r"totalResults[^>]*>(\d+)<", reply.read().decode())
                if found:
                    return int(found[1])
        except OSError:
            pass
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"no answer for {query[:80]}")


def main() -> None:
    out = Path(__file__).with_name("counts.json")
    done = json.loads(out.read_text("utf-8")) if out.exists() else {}
    for name, (_, query) in DIRECTIONS.items():
        row = done.setdefault(name, {})
        for year, quarter in QUARTERS:
            key = f"{year}Q{quarter}"
            if key not in row:
                row[key] = count(f"({query}) AND {window(year, quarter)}")
                out.write_text(json.dumps(done, indent=1) + "\n", encoding="utf-8", newline="\n")
                time.sleep(3)  # what arXiv asks of automated clients
        print(f"{name:<38}", *row.values(), flush=True)


if __name__ == "__main__":
    main()
