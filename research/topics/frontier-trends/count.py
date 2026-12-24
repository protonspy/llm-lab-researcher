"""Count arXiv papers per direction, to see where research is moving.

The words were chosen on 2026-12-24 before anything was counted. arXiv itself refused the queries,
so the same words are looked up in OpenAlex, in the titles and abstracts of works that it knows from
arXiv. A direction with a fashionable name is counted better than one without. OpenAlex covers some
periods better than others, so read shares of `all language models` and not the bare counts.

The windows are the same weeks of three years, so that conference seasons do not matter, and one
window half a year ago. The free budget without a key is about 100 requests a day, so every answer
is kept in counts.json at once and only missing ones are asked for.

Usage: uv run python research/topics/frontier-trends/count.py
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LLM = '("language model" OR "language models" OR LLM OR LLMs)'
AGENT = "(agent OR agents OR agentic)"
# direction: (hypothesis it speaks to, words)
DIRECTIONS = {
    "all computer science": ("base", ""),
    "all language models": ("base", LLM),
    "language agents": ("H1", f"{LLM} AND {AGENT}"),
    "agents trained by RL": ("H1", f'{LLM} AND {AGENT} AND "reinforcement learning"'),
    "RL for reasoning": ("H1", 'GRPO OR RLVR OR "verifiable rewards"'),
    "self-improvement": (
        "H2",
        f'{LLM} AND ("self-improving" OR "self-improvement" OR "self-evolving" OR '
        '"self-evolution")',
    ),
    "agent harness": ("H2", f"{LLM} AND (harness OR harnesses)"),
    "automated research": (
        "H2",
        '"AI scientist" OR "AI scientists" OR "automated research" OR "autonomous research" OR '
        '"autoresearch" OR "research agents"',
    ),
    "agent memory": (
        "H3",
        f'{LLM} AND ("agent memory" OR "long-term memory" OR "memory system" OR "memory systems")',
    ),
    "continual learning of language models": ("H3", f'{LLM} AND "continual learning"'),
    "test-time training": ("H3", '"test-time training"'),
    "world models": ("H4", '"world model" OR "world models"'),
    "vision-language-action": ("H4", '"vision-language-action" OR VLA'),
    "video generation": ("H4", '"video generation"'),
    "test-time compute": (
        "H5",
        f'{LLM} AND ("test-time scaling" OR "inference-time scaling" OR "test-time compute" OR '
        '"best-of-N")',
    ),
    "self- and on-policy distillation": (
        "other",
        f'{LLM} AND ("self-distillation" OR "on-policy distillation")',
    ),
    "diffusion language models": (
        "other",
        '"diffusion language model" OR "diffusion language models" OR "diffusion LLM" OR '
        '"diffusion LLMs"',
    ),
    "interpretability": (
        "other",
        f'{LLM} AND ("mechanistic interpretability" OR "sparse autoencoder" OR '
        '"sparse autoencoders")',
    ),
    "reward hacking": ("other", '"reward hacking"'),
    # Second round, for training, agents and harness. Words chosen on 2026-12-24 before counting.
    "RL environments": (
        "H1",
        f'{LLM} AND ("RL environments" OR "training environments" OR "environment synthesis" OR '
        '"task synthesis")',
    ),
    "rubric rewards": ("H1", f'{LLM} AND "reinforcement learning" AND (rubric OR rubrics)'),
    "asynchronous RL": ("H1", f'{LLM} AND ("asynchronous RL" OR "asynchronous reinforcement")'),
    "long-horizon agents": ("H1", f'{LLM} AND {AGENT} AND "long-horizon"'),
    "multi-agent systems": ("H5", f'{LLM} AND ("multi-agent" OR subagents OR "sub-agents")'),
    "computer use": (
        "H1",
        f'{LLM} AND ("computer use" OR "computer-use" OR "GUI agent" OR "GUI agents")',
    ),
    "agent skills": ("H6", f'{LLM} AND ("agent skills" OR "skill library" OR "skill libraries")'),
    "context engineering": (
        "H6",
        f'{LLM} AND ("context engineering" OR "context compaction" OR "context management")',
    ),
    "prompt injection": ("other", f'{LLM} AND "prompt injection"'),
    "Muon optimizer": ("H5", 'Muon AND (optimizer OR optimiser) AND (training OR "neural")'),
}
WINDOWS = {
    "2024 Oct-Dec": ("2024-10-01", "2024-12-20"),
    "2025 Oct-Dec": ("2025-10-01", "2025-12-20"),
    "2026 Apr-Jun": ("2026-04-01", "2026-06-20"),
    "2026 Oct-Dec": ("2026-10-01", "2026-12-20"),
}
ARXIV, COMPUTER_SCIENCE = "S4306400194", "17"


def count(words: str, first: str, last: str) -> int:
    subject = (
        f"title_and_abstract.search:{words}"
        if words
        else f"primary_topic.field.id:{COMPUTER_SCIENCE}"
    )
    asked = urllib.parse.urlencode(
        {
            "filter": f"locations.source.id:{ARXIV},{subject},"
            f"from_publication_date:{first},to_publication_date:{last}",
            "per-page": 1,
            "select": "id",
        }
    )
    request = urllib.request.Request(
        f"https://api.openalex.org/works?{asked}", headers={"User-Agent": "paper-counts/1.0"}
    )
    with urllib.request.urlopen(request, timeout=25) as reply:  # noqa: S310
        return json.load(reply)["meta"]["count"]


def main() -> None:
    out = Path(__file__).with_name("counts.json")
    table = json.loads(out.read_text("utf-8")) if out.exists() else {}
    missing = [
        (name, window)
        for window in reversed(WINDOWS)  # the newest first, in case the budget runs out
        for name in DIRECTIONS
        if window not in table.setdefault(name, {})
    ]

    def ask(cell: tuple[str, str]) -> int | OSError:
        name, window = cell
        try:
            return count(DIRECTIONS[name][1], *WINDOWS[window])
        except OSError as error:  # refused or too slow: the next run asks again
            return error

    with ThreadPoolExecutor(4) as pool:
        for (name, window), answer in zip(missing, pool.map(ask, missing), strict=True):
            if isinstance(answer, OSError):
                print(f"{name}, {window}: {answer}")
                continue
            table[name][window] = answer
            out.write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
    base, (_, before, _, now) = table["all language models"], WINDOWS
    print(f"{'':<38}", *(f"{w:>13}" for w in WINDOWS), "  share x in a year")
    for name, row in table.items():
        cells = " ".join(f"{row.get(w, '-'):>13}" for w in WINDOWS)
        known = all(w in table[n] for n in (name, "all language models") for w in (before, now))
        growth = (row[now] / base[now]) / (row[before] / base[before]) if known else float("nan")
        print(f"{name:<38} {cells} {growth:>10.2f}")


if __name__ == "__main__":
    main()
