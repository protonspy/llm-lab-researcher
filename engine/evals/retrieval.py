"""Measure search on this repository's own base, one way of searching against another.

Run with ``uv run --extra gpu python engine/evals/retrieval.py``. The argument ``rerank`` measures
the reranker instead, and ``passages`` the search inside full texts. Without the extra, only the
ways that need no model are measured. Hits are reduced to the paper they belong to, so a claim
counts for its paper. The questions were written and labelled by an agent that read every abstract
and never saw the engine. Tune on ``dev`` and report ``test``.
"""

from __future__ import annotations

import hashlib
import sys
from collections import defaultdict
from pathlib import Path
from statistics import fmean

import yaml

from lab import graph as graphs
from lab import semantic, store
from lab.search import search, search_passages

HERE = Path(__file__).parent
DEPTH = 10
COLUMNS = ("all", "dev", "test", "named", "paraphrase", "analytic", "portuguese")


def ranked_papers(base: store.Base, graph: graphs.Graph, query: str, **options) -> list[str]:
    hits = search(base, graph, query, limit=len(graph.nodes), **options)
    papers = (graphs.owner(hit.node.id) for hit in hits if hit.node.kind in ("paper", "claim"))
    return list(dict.fromkeys(papers))


def half(query: str) -> str:
    return "dev" if hashlib.sha256(query.encode()).digest()[-1] % 2 else "test"


def main() -> None:
    base = store.load(store.find_root(HERE.resolve()))
    graph = graphs.build(base)
    questions = yaml.safe_load((HERE / "queries.yaml").read_text(encoding="utf-8"))
    answerable = [item for item in questions if item["relevant"]]
    ways: dict[str, dict] = {"words": {"graph_share": 0.0}, "words, graph": {}}
    if semantic.available():
        similar = semantic.embedder(base.root / ".lab")
        ways["words, meaning"] = {"graph_share": 0.0, "similar": similar}
        ways["words, graph, meaning"] = {"similar": similar}
        if "passages" in sys.argv:
            ways = {"passages, words": {}, "passages, meaning": {"similar": similar}}
        if "rerank" in sys.argv:
            place = "passages" if "passages" in sys.argv else "all three"
            rerank = semantic.reranker(base.root / ".lab")
            ways = {f"{place}, reranked": {"similar": similar, "rerank": rerank}}

    print(
        f"{len(answerable)} questions, {len(base.papers)} papers; recall@{DEPTH} / reciprocal rank"
    )
    print(" " * 22 + "".join(f"{column:>12}" for column in COLUMNS))
    for name, options in ways.items():
        found = defaultdict(list)
        for item in answerable:
            wanted = set(item["relevant"])
            if name.startswith("passages"):
                hits = search_passages(base, item["query"], limit=DEPTH, each=1, **options)
                papers = [hit.paper for hit in hits]
            else:
                papers = ranked_papers(base, graph, item["query"], **options)
            recall = len(wanted & set(papers[:DEPTH])) / len(wanted)
            first = next((1 / (i + 1) for i, paper in enumerate(papers) if paper in wanted), 0.0)
            for column in ("all", half(item["query"]), item["kind"]):
                found[column].append((recall, first))
        cells = (tuple(map(fmean, zip(*found[column], strict=True))) for column in COLUMNS)
        print(f"{name:<22}" + "".join(f"{f'{r:.2f} / {m:.2f}':>12}" for r, m in cells), flush=True)


if __name__ == "__main__":
    main()
