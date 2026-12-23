"""Search: full-text ranking, then the graph pulls in what the words alone would miss."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass

from .graph import WEIGHTS, Graph, Node, other_end, rank
from .store import Base, claims_of

SEEDS = 10
GRAPH_SHARE = 0.6


@dataclass(frozen=True)
class Hit:
    node: Node
    score: float
    snippet: str
    via: str  # the neighbour that brought in a result the words did not match


def documents(base: Base) -> list[tuple[str, str, str]]:
    """Every searchable item as ``(node id, title, body)``."""
    rows: list[tuple[str, str, str]] = []
    for paper_id, entry in base.papers.items():
        note = base.notes.get(paper_id)
        body = entry.get("abstract", "") + "\n" + (note.body if note else "")
        rows.append((paper_id, entry["title"], body))
        for claim in claims_of(note) if note else []:
            rows.append(
                (f"{paper_id}#{claim['id']}", str(claim.get("text", "")), str(claim.get("quote")))
            )
    for concept, entry in base.concepts.items():
        names = " ".join([str(entry.get("name", concept)), *(entry.get("aliases") or [])])
        rows.append((f"concept:{concept}", names, str(entry.get("definition", ""))))
    for prefix, group in (("topic", base.topics), ("experiment", base.experiments)):
        for name, document in group.items():
            title = str(document.meta.get("title", name))
            rows.append((f"{prefix}:{name}", title, document.body))
    return rows


def expand(base: Base, query: str) -> str:
    """Build the full-text query: every word, plus the other names of any concept it mentions."""
    terms = re.findall(r"\w+", query)
    padded = f" {' '.join(terms).casefold()} "
    for concept, entry in base.concepts.items():
        names = [str(entry.get("name", concept)), *map(str, entry.get("aliases") or [])]
        plain = [" ".join(re.findall(r"\w+", name)) for name in names]
        if any(f" {name.casefold()} " in padded for name in plain if name):
            terms += plain
    # Quoting makes every term a literal, so FTS5 operators in a query stay plain words.
    return " OR ".join(dict.fromkeys(f'"{term}"' for term in terms if term))


def text_scores(base: Base, query: str) -> dict[str, tuple[float, str]]:
    """BM25 score and snippet per matching node. Higher is better.

    The index is rebuilt in memory on every call: it cannot go stale, and a base of a few
    thousand papers is small enough for that to be quick.
    """
    expression = expand(base, query)
    if not expression:
        return {}
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            "CREATE VIRTUAL TABLE docs USING fts5("
            "node UNINDEXED, title, body, tokenize='porter unicode61')"
        )
        connection.executemany("INSERT INTO docs VALUES (?, ?, ?)", documents(base))
        rows = connection.execute(
            "SELECT node, -bm25(docs, 0, 3.0, 1.0), snippet(docs, -1, '', '', '…', 24)"
            " FROM docs WHERE docs MATCH ?",
            (expression,),
        ).fetchall()
    finally:
        connection.close()
    return {node: (score, " ".join(snippet.split())) for node, score, snippet in rows}


def search(
    base: Base,
    graph: Graph,
    query: str,
    *,
    limit: int = 10,
    kind: str | None = None,
    topic: str | None = None,
    graph_share: float = GRAPH_SHARE,
) -> list[Hit]:
    """Rank nodes by text match blended with the relevance that reaches them through the graph."""
    matches = text_scores(base, query)
    if not matches:
        return []
    best = max(score for score, _ in matches.values())
    seeds = dict(
        sorted(((n, s) for n, (s, _) in matches.items()), key=lambda item: -item[1])[:SEEDS]
    )
    spread = rank(graph, seeds) if graph_share else {}
    peak = max(spread.values(), default=1.0)

    hits = []
    for node_id in matches.keys() | spread.keys():
        node = graph.nodes[node_id]
        if (kind and node.kind != kind) or (topic and not _in_topic(base, node, topic)):
            continue
        score, snippet = matches.get(node_id, (0.0, ""))
        blended = (1 - graph_share) * score / best + graph_share * spread.get(node_id, 0.0) / peak
        via = "" if node_id in matches else _strongest_neighbour(graph, spread, node_id)
        hits.append(Hit(node, blended, snippet, via))
    return sorted(hits, key=lambda hit: (-hit.score, hit.node.id))[:limit]


def _in_topic(base: Base, node: Node, topic: str) -> bool:
    if node.kind in ("paper", "claim"):
        return topic in base.papers[node.id.split("#")[0]].get("topics", [])
    return node.id == f"topic:{topic}"


def _strongest_neighbour(graph: Graph, spread: dict[str, float], node_id: str) -> str:
    links = [edge for edge in graph.links[node_id] if WEIGHTS.get(edge.type)]
    return max(
        (other_end(edge, node_id) for edge in links),
        key=lambda other: (spread.get(other, 0.0), other),
        default="",
    )
