"""A tiny research base every test can start from."""

import json
from pathlib import Path

import pytest

from lab import semantic


def paper(title: str, abstract: str, references: list[str] | None = None) -> dict:
    return {
        "title": title,
        "authors": ["Ada Lovelace", "Alan Turing"],
        "published": "2026-01-02",
        "updated": "2026-01-03",
        "categories": ["cs.LG"],
        "abstract": abstract,
        "topics": ["loops"],
        "references": references or [],
    }


NOTE_A = """---
paper: "2601.00001"
read: full
concepts: [opsd]
claims:
  - id: C1
    kind: empirical
    text: Self-teaching beats reinforcement learning on code
    where: Table 1
    quote: "outperforms the strongest baseline"
relations: []
---
Trains with a privileged teacher.
"""

NOTE_B = """---
paper: "2601.00002"
read: full
concepts: [opsd]
claims:
  - id: C1
    kind: empirical
    text: Reported gains come from overfitting
    where: Section 4
    quote: "largely explained by ... overfitting"
relations:
  - from: C1
    type: contradicts
    to: "2601.00001#C1"
    basis: stated
    why: Gains vanish on held-out problems
---
Re-evaluates earlier work.
"""

TOPIC = """---
title: Self-improving loops
---
One side [2601.00001#C1](../../papers/2601.00001.md), the other
[2601.00002](../../papers/2601.00002.md).
"""


@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    """Keep every test from loading, or downloading, gigabytes of models."""
    monkeypatch.setattr(semantic, "available", lambda: False)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    research = tmp_path / "research"
    (research / "papers").mkdir(parents=True)
    (research / "topics" / "loops").mkdir(parents=True)
    corpus = {
        "2601.00001": paper("Privileged Teachers", "A model distils itself.", ["2501.09999"]),
        "2601.00002": paper("A Second Look", "We re-evaluate.", ["2601.00001", "2501.09999"]),
        "2601.00003": paper("Zebra Migration", "Animals walk.", ["2501.09999"]),
    }
    (research / "corpus.json").write_text(json.dumps({"papers": corpus}), encoding="utf-8")
    (research / "concepts.yaml").write_text(
        "opsd:\n  name: On-policy self-distillation\n  aliases: [OPSD]\n"
        "  definition: One model is teacher and student.\n",
        encoding="utf-8",
    )
    (research / "papers" / "2601.00001.md").write_text(NOTE_A, encoding="utf-8")
    (research / "papers" / "2601.00002.md").write_text(NOTE_B, encoding="utf-8")
    (research / "topics" / "loops" / "README.md").write_text(TOPIC, encoding="utf-8")
    return tmp_path
