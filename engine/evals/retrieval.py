"""Measure how much the graph adds to plain text search on this repository's own base.

Run with ``uv run python engine/evals/retrieval.py``. Hits are reduced to the paper they belong to,
so a claim counts for its paper, and only the first ten distinct papers are scored.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from lab import graph as graphs
from lab import store
from lab.search import GRAPH_SHARE, search

HERE = Path(__file__).parent
DEPTH = 10


def ranked_papers(
    base: store.Base, graph: graphs.Graph, query: str, share: float, depth: int = DEPTH
) -> list[str]:
    hits = search(base, graph, query, limit=len(graph.nodes), graph_share=share)
    papers = (graphs.owner(hit.node.id) for hit in hits if hit.node.kind in ("paper", "claim"))
    return list(dict.fromkeys(papers))[:depth]


def main() -> None:
    base = store.load(store.find_root(HERE.resolve()))
    graph = graphs.build(base)
    queries = yaml.safe_load((HERE / "queries.yaml").read_text(encoding="utf-8"))
    print(f"{len(queries)} queries, {len(base.papers)} papers, default graph share {GRAPH_SHARE}")
    print("graph share   recall@5   recall@10   reciprocal rank")
    for share in (0.0, 0.2, 0.4, 0.6, 0.8):
        recall5 = recall10 = reciprocal = 0.0
        for item in queries:
            wanted = set(item["relevant"])
            found = ranked_papers(base, graph, item["query"], share)
            recall5 += len(wanted & set(found[:5])) / len(wanted)
            recall10 += len(wanted & set(found)) / len(wanted)
            reciprocal += next((1 / (i + 1) for i, p in enumerate(found) if p in wanted), 0.0)
        count = len(queries)
        print(
            f"{share:>11.1f}   {recall5 / count:>8.3f}   {recall10 / count:>9.3f}"
            f"   {reciprocal / count:>15.3f}"
        )


if __name__ == "__main__":
    main()
