"""How deep a topic really goes, and what would deepen it most.

A survey can cite fifty papers and still be shallow. What counts here is whether the papers that
matter were read, whether their claims were compared with one another, and whether each hypothesis
rests on more than one source, was attacked, and has weighed the evidence against it.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from .graph import TENSIONS, Graph, gaps, other_end, owner
from .search import search
from .store import Base, claims_of, evidence_of, hypotheses_of


@dataclass
class Hypothesis:
    id: str
    says: str
    verdict: str
    papers: set[str]
    challenged: bool
    not_weighed: list[str]  # claims that dispute or narrow its evidence and are not part of it
    unread: list[str]  # papers its evidence rests on that were not read in full


@dataclass
class Depth:
    read: Counter[str]
    claims: int
    isolated: list[str]
    hypotheses: list[Hypothesis] = field(default_factory=list)
    unread: list[tuple[str, int]] = field(default_factory=list)
    missing: list[tuple[str, int]] = field(default_factory=list)


def measure(base: Base, graph: Graph, topic: str) -> Depth:
    """Measure one topic. Unread and missing papers come with how many papers here cite them."""
    papers = {i for i, entry in base.papers.items() if topic in entry.get("topics", [])}
    found = gaps(base, graph, papers)
    cited = Counter(c for paper in papers for c in base.papers[paper].get("references", []))
    return Depth(
        read=Counter(_read(base, paper) for paper in papers),
        claims=sum(len(claims_of(base.notes[paper])) for paper in papers if paper in base.notes),
        isolated=found.single_source,
        hypotheses=[_hypothesis(base, graph, h) for h in hypotheses_of(base.topics[topic])],
        unread=sorted(((p, cited[p]) for p in found.unread), key=lambda item: (-item[1], item[0])),
        missing=found.missing,
    )


def _read(base: Base, paper: str) -> str:
    return str(base.notes[paper].meta.get("read")) if paper in base.notes else "no note"


def _hypothesis(base: Base, graph: Graph, entry: dict[str, Any]) -> Hypothesis:
    evidence = evidence_of(entry)
    opposing = {
        end
        for claim in evidence
        for edge in graph.links.get(claim, [])
        if edge.type in TENSIONS and "#" in (end := other_end(edge, claim))
    }
    papers = {owner(claim) for claim in evidence}
    return Hypothesis(
        id=str(entry["id"]),
        says=str(entry.get("says", "")),
        verdict=str(entry.get("verdict")),
        papers=papers,
        challenged=bool(entry.get("challenged")),
        not_weighed=sorted(opposing - set(evidence)),
        unread=sorted(paper for paper in papers if _read(base, paper) != "full"),
    )


def next_steps(depth: Depth, limit: int = 3) -> list[str]:
    """What to do next. Steps that could overturn a verdict come before those that add material."""
    steps = []
    if not depth.hypotheses:
        steps.append("write rival hypotheses in the topic's frontmatter")
    for h in depth.hypotheses:
        if h.not_weighed:
            steps.append(f"{h.id}: weigh what disputes its evidence: {', '.join(h.not_weighed)}")
        if h.unread:
            steps.append(f"{h.id}: it rests on papers not read in full: {', '.join(h.unread)}")
        if h.verdict == "open":
            steps.append(f"{h.id}: open, look for evidence that separates it from its rivals")
        if not h.challenged:
            steps.append(f"{h.id}: nobody has tried to refute it yet")
        if h.verdict == "untested":
            steps.append(f"{h.id}: untested by anyone, propose an experiment")
    if depth.unread:
        steps.append(f"read what this topic cites most: {_ranked(depth.unread, limit)}")
    if depth.missing:
        steps.append(f"add what this topic cites most: {_ranked(depth.missing, limit)}")
    if depth.isolated:
        steps.append(f"compare {len(depth.isolated)} isolated claims with others: `lab pairs`")
    return steps


def _ranked(papers: list[tuple[str, int]], limit: int) -> str:
    return ", ".join(f"{paper} (cited by {count})" for paper, count in papers[:limit])


def pairs(
    base: Base, graph: Graph, papers: set[str] | None = None, each: int = 3
) -> list[tuple[str, list[str]]]:
    """For every claim that no other paper speaks to, the claims elsewhere most worth comparing.

    These are candidates found by wording and by the graph. Whether a relation exists, and which
    one, is for someone who reads both.
    """
    found = []
    for claim in gaps(base, graph, papers).single_source:
        hits = search(base, graph, graph.nodes[claim].title, kind="claim", limit=each + 10)
        others = [hit.node.id for hit in hits if owner(hit.node.id) != owner(claim)]
        found.append((claim, others[:each]))
    return found
