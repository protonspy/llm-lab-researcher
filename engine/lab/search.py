"""Search: by words, by links in the evidence graph and, where a model is available, by meaning."""

from __future__ import annotations

import re
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from typing import TypeVar

from .graph import WEIGHTS, Graph, Node, other_end, rank
from .semantic import Scorer
from .store import Base, claims_of, paper_text

SEEDS = 10
GRAPH_SHARE = 0.6
WEAK = 0.05  # best fit below which half of the unanswerable questions of our benchmark fall
FUSION = 20  # how fast a rank loses weight when two rankings are merged
RERANKED = 40  # a reranker reads this many of the best results, and the rest stay below them
PASSAGE = 1200  # characters, about one long paragraph
YEAR = re.compile(r"\b(?:19|20)\d\d\b")
CITED_YEARS = 8  # a passage naming this many years is a list of references


Item = TypeVar("Item")


@dataclass(frozen=True)
class Hit:
    node: Node
    score: float
    snippet: str
    via: str  # the neighbour that brought in a result the words did not match
    similarity: float | None = None  # closeness in meaning to the query, when it was measured
    fit: float | None = None  # the reranker's score, when it read this result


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


def gists(base: Base) -> dict[str, str]:
    """What each searchable item says in a paragraph, for comparing meanings."""
    texts = {
        i: f"{entry['title']}\n{entry.get('abstract', '')}" for i, entry in base.papers.items()
    }
    for paper_id, note in base.notes.items():
        for claim in claims_of(note):
            texts[f"{paper_id}#{claim['id']}"] = str(claim.get("text", ""))
    for concept, entry in base.concepts.items():
        name = entry.get("name", concept)
        texts[f"concept:{concept}"] = f"{name}\n{entry.get('definition', '')}"
    for prefix, group in (("topic", base.topics), ("experiment", base.experiments)):
        for name, document in group.items():
            title = document.meta.get("title", name)
            texts[f"{prefix}:{name}"] = f"{title}\n{document.meta.get('question', '')}"
    return texts


def merge(*rankings: list[Item]) -> dict[Item, float]:
    """Reciprocal rank fusion, scaled so that 1 means first in every ranking."""
    scores: dict[Item, float] = defaultdict(float)
    for ranking in rankings:
        for position, item in enumerate(ranking):
            scores[item] += FUSION / (FUSION + position) / len(rankings)
    return dict(scores)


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


@dataclass(frozen=True)
class Passage:
    paper: str
    text: str


def split_passages(text: str, size: int = PASSAGE) -> list[str]:
    """Cut a paper into passages at line ends, leaving out its bibliography."""
    passages: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        current.append(line)
        if sum(map(len, current)) >= size:
            passages.append("\n".join(current))
            current = []
    if current:
        passages.append("\n".join(current))
    return [passage for passage in passages if len(YEAR.findall(passage)) < CITED_YEARS]


def search_passages(
    base: Base,
    query: str,
    *,
    papers: set[str] | None = None,
    limit: int = 10,
    each: int = 2,
    similar: Scorer | None = None,
    rerank: Scorer | None = None,
) -> list[Passage]:
    """Search inside the cached full texts, read or not, with at most ``each`` hits per paper.

    ``similar`` and ``rerank`` work as in ``search``.
    """
    rows = [
        Passage(paper_id, text)
        for paper_id in sorted(base.papers if papers is None else papers)
        for text in split_passages(paper_text(base, paper_id) or "")
    ]
    order = _passages_by_words(rows, expand(base, query))
    if similar and rows and query.strip():
        closeness = similar([row.text for row in rows], query)
        nearest = sorted(range(len(rows)), key=lambda i: -closeness[i])
        merged = merge(order, nearest)
        order = sorted(merged, key=lambda i: (-merged[i], i))
    if rerank and order:
        top = order[:RERANKED]
        fit = dict(zip(top, rerank([rows[i].text for i in top], query), strict=True))
        merged = merge(order, sorted(top, key=lambda i: -fit[i]))
        order = sorted(order, key=lambda i: (-merged[i], i))
    found: list[Passage] = []
    taken: Counter[str] = Counter()
    for i in order:
        if len(found) == limit:
            break
        if taken[rows[i].paper] < each:
            taken[rows[i].paper] += 1
            found.append(rows[i])
    return found


def _passages_by_words(rows: list[Passage], expression: str) -> list[int]:
    if not expression:
        return []
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            "CREATE VIRTUAL TABLE passages USING fts5(body, tokenize='porter unicode61')"
        )
        connection.executemany(
            "INSERT INTO passages (rowid, body) VALUES (?, ?)",
            ((i, row.text) for i, row in enumerate(rows)),
        )
        matches = connection.execute(
            "SELECT rowid FROM passages WHERE passages MATCH ? ORDER BY rank, rowid", (expression,)
        )
        return [row for (row,) in matches]
    finally:
        connection.close()


def search(
    base: Base,
    graph: Graph,
    query: str,
    *,
    limit: int = 10,
    kind: str | None = None,
    topic: str | None = None,
    graph_share: float = GRAPH_SHARE,
    similar: Scorer | None = None,
    rerank: Scorer | None = None,
) -> list[Hit]:
    """Rank nodes by their words blended with the relevance that reaches them through the graph.

    With ``similar``, that ranking is merged with one by meaning. With ``rerank``, the best results
    are read again next to the query, and that order is merged in too.
    """
    texts = gists(base) if similar or rerank else {}
    hits = _by_words_and_links(base, graph, query, graph_share)
    if similar and query.strip():
        closeness = dict(zip(texts, similar(list(texts.values()), query), strict=True))
        merged = merge(
            [hit.node.id for hit in hits], sorted(closeness, key=lambda n: -closeness[n])
        )
        known = {hit.node.id: hit for hit in hits}
        hits = []
        for node_id, score in merged.items():
            hit = known.get(node_id) or Hit(graph.nodes[node_id], 0.0, "", "")
            snippet = hit.snippet or " ".join(texts[node_id].split()[:24])
            hits.append(Hit(hit.node, score, snippet, hit.via, closeness[node_id]))
    kept = [
        hit
        for hit in hits
        if (not kind or hit.node.kind == kind) and (not topic or _in_topic(base, hit.node, topic))
    ]
    kept.sort(key=lambda hit: (-hit.score, hit.node.id))
    if rerank and kept:
        top = kept[:RERANKED]
        scores = rerank([texts[hit.node.id] for hit in top], query)
        fit = {hit.node.id: score for hit, score in zip(top, scores, strict=True)}
        merged = merge([hit.node.id for hit in kept], sorted(fit, key=lambda n: -fit[n]))
        kept = [replace(h, score=merged[h.node.id], fit=fit.get(h.node.id)) for h in kept]
        kept.sort(key=lambda hit: (-hit.score, hit.node.id))
    return kept[:limit]


def _by_words_and_links(base: Base, graph: Graph, query: str, graph_share: float) -> list[Hit]:
    """Every node the words or the links reach, best first."""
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
        score, snippet = matches.get(node_id, (0.0, ""))
        blended = (1 - graph_share) * score / best + graph_share * spread.get(node_id, 0.0) / peak
        via = "" if node_id in matches else _strongest_neighbour(graph, spread, node_id)
        hits.append(Hit(node, blended, snippet, via))
    return sorted(hits, key=lambda hit: (-hit.score, hit.node.id))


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
