"""The evidence graph: papers, claims, concepts, topics and experiments, and what links them."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from collections.abc import Mapping
from dataclasses import dataclass, field

from .store import Base, claims_of, relations_of

# How much rank flows along each kind of link. Typed relations were written by a reader who
# compared two papers, so they say more than a bare citation. Topic membership is left out:
# it would connect every paper of a topic to every other one through a single hub.
WEIGHTS = {
    "asserts": 1.0,
    "about": 1.0,
    "related": 0.5,
    "cites": 0.5,
    "extends": 1.5,
    "uses": 1.0,
    "evaluates": 1.5,
    "supports": 1.5,
    "qualifies": 1.5,
    "contradicts": 1.5,
    "tests": 1.5,
    "includes": 0.0,
}
TENSIONS = ("contradicts", "qualifies")


@dataclass(frozen=True)
class Node:
    id: str
    kind: str
    title: str


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    type: str
    why: str = ""
    basis: str = ""


@dataclass
class Graph:
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)
    links: dict[str, list[Edge]] = field(default_factory=lambda: defaultdict(list))

    def connect(self, edge: Edge) -> None:
        """Add an edge when both ends exist; ``check`` reports the ones that do not."""
        if edge.source in self.nodes and edge.target in self.nodes:
            self.edges.append(edge)
            self.links[edge.source].append(edge)
            self.links[edge.target].append(edge)


def other_end(edge: Edge, node: str) -> str:
    return edge.target if edge.source == node else edge.source


def owner(node: str) -> str:
    """The paper a claim belongs to; any other node owns itself."""
    return node.split("#")[0]


def build(base: Base) -> Graph:
    """Derive the graph from the base. Concept, topic and experiment ids carry a prefix."""
    graph = Graph()

    def add(node_id: str, kind: str, title: str) -> None:
        graph.nodes[node_id] = Node(node_id, kind, title)

    for paper_id, entry in base.papers.items():
        add(paper_id, "paper", entry["title"])
    for concept, entry in base.concepts.items():
        add(f"concept:{concept}", "concept", str(entry.get("name", concept)))
    for topic, document in base.topics.items():
        add(f"topic:{topic}", "topic", str(document.meta.get("title", topic)))
    for name, document in base.experiments.items():
        add(f"experiment:{name}", "experiment", str(document.meta.get("title", name)))
    for paper_id, note in base.notes.items():
        for claim in claims_of(note):
            add(f"{paper_id}#{claim['id']}", "claim", str(claim.get("text", "")))

    for paper_id, entry in base.papers.items():
        for cited in entry.get("references", []):
            graph.connect(Edge(paper_id, cited, "cites"))
        for topic in entry.get("topics", []):
            graph.connect(Edge(f"topic:{topic}", paper_id, "includes"))
    for concept, entry in base.concepts.items():
        for other in entry.get("related") or []:
            graph.connect(Edge(f"concept:{concept}", f"concept:{other}", "related"))
    for paper_id, note in base.notes.items():
        for concept in note.meta.get("concepts") or []:
            graph.connect(Edge(paper_id, f"concept:{concept}", "about"))
        for claim in claims_of(note):
            graph.connect(Edge(paper_id, f"{paper_id}#{claim['id']}", "asserts"))
        for relation in relations_of(note):
            source = f"{paper_id}#{relation['from']}" if relation.get("from") else paper_id
            graph.connect(
                Edge(
                    source,
                    str(relation["to"]),
                    str(relation.get("type")),
                    str(relation.get("why", "")),
                    str(relation.get("basis", "")),
                )
            )
    for name, document in base.experiments.items():
        for target in document.meta.get("tests") or []:
            graph.connect(
                Edge(f"experiment:{name}", target, "tests", str(document.meta.get("outcome") or ""))
            )
    return graph


def rank(
    graph: Graph, seeds: Mapping[str, float], damping: float = 0.5, rounds: int = 30
) -> dict[str, float]:
    """Personalised PageRank: how much of the seeds' relevance reaches each node."""
    total = sum(seeds.values())
    if total <= 0:
        return {}
    restart = {node: weight / total for node, weight in seeds.items()}
    strength = {
        node: sum(WEIGHTS.get(edge.type, 0.0) for edge in edges)
        for node, edges in graph.links.items()
    }
    scores = dict(restart)
    for _ in range(rounds):
        following: dict[str, float] = defaultdict(float)
        for node, weight in restart.items():
            following[node] += (1 - damping) * weight
        for node, score in scores.items():
            if not strength.get(node):
                for seed, weight in restart.items():
                    following[seed] += damping * score * weight
                continue
            for edge in graph.links[node]:
                share = WEIGHTS.get(edge.type, 0.0) / strength[node]
                if share:
                    following[other_end(edge, node)] += damping * score * share
        scores = dict(following)
    return scores


def shortest_path(graph: Graph, start: str, goal: str) -> list[Edge] | None:
    """The fewest links between two nodes, ignoring topic membership."""
    came_from: dict[str, Edge | None] = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            break
        for edge in graph.links.get(node, []):
            neighbour = other_end(edge, node)
            if WEIGHTS.get(edge.type, 0.0) and neighbour not in came_from:
                came_from[neighbour] = edge
                queue.append(neighbour)
    if goal not in came_from:
        return None
    path: list[Edge] = []
    node = goal
    while (edge := came_from[node]) is not None:
        path.append(edge)
        node = other_end(edge, node)
    return path[::-1]


def tensions(graph: Graph, papers: set[str] | None = None) -> list[Edge]:
    """Links where one source disputes or narrows another, disputes first."""
    found = [
        edge
        for edge in graph.edges
        if edge.type in TENSIONS
        and (papers is None or owner(edge.source) in papers or owner(edge.target) in papers)
    ]
    return sorted(found, key=lambda edge: (TENSIONS.index(edge.type), edge.source, edge.target))


@dataclass
class Gaps:
    missing: list[tuple[str, int]]
    unread: list[str]
    single_source: list[str]


def gaps(base: Base, graph: Graph, papers: set[str] | None = None, minimum: int = 3) -> Gaps:
    """Where the base is thin.

    ``missing`` are papers cited at least ``minimum`` times but absent from the corpus, ``unread``
    have no note beyond the abstract, and ``single_source`` are claims no other paper or
    experiment speaks to.
    """
    scope = set(base.papers) if papers is None else papers
    counts = Counter(
        cited
        for paper_id in scope
        for cited in base.papers[paper_id].get("references", [])
        if cited not in base.papers
    )
    unread = sorted(
        paper_id
        for paper_id in scope
        if paper_id not in base.notes or base.notes[paper_id].meta.get("read") == "abstract"
    )
    single = [
        node.id
        for node in graph.nodes.values()
        if node.kind == "claim"
        and owner(node.id) in scope
        and not any(
            owner(other_end(edge, node.id)) != owner(node.id) for edge in graph.links[node.id]
        )
    ]
    missing = [(i, count) for i, count in counts.most_common() if count >= minimum]
    return Gaps(missing, unread, single)
