"""One self-contained HTML page showing the graph. It loads nothing from the network."""

from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

from .graph import TENSIONS, Graph, owner
from .store import Base

SHOWN = ("paper", "claim", "concept")


def payload(base: Base, graph: Graph, papers: set[str] | None = None) -> dict[str, Any]:
    """The nodes and edges to draw. Claims appear only when another paper speaks to them."""
    linked_claims = {
        end
        for edge in graph.edges
        if owner(edge.source) != owner(edge.target)
        for end in (edge.source, edge.target)
        if "#" in end
    }
    kept: dict[str, dict[str, str]] = {}
    for node in graph.nodes.values():
        if node.kind not in SHOWN or (node.kind == "claim" and node.id not in linked_claims):
            continue
        if papers is not None and node.kind != "concept" and owner(node.id) not in papers:
            continue
        kept[node.id] = {
            "id": node.id,
            "kind": node.kind,
            "title": node.title,
            "date": base.papers[node.id]["published"] if node.kind == "paper" else "",
        }
    edges = [
        {
            "source": edge.source,
            "target": edge.target,
            "type": edge.type,
            "why": edge.why,
            "basis": edge.basis,
            "tension": edge.type in TENSIONS,
        }
        for edge in graph.edges
        if edge.source in kept and edge.target in kept
    ]
    used = {end for edge in edges for end in (edge["source"], edge["target"])}
    nodes = [n for n in kept.values() if n["kind"] != "concept" or n["id"] in used]
    return {"nodes": nodes, "edges": edges}


def render(base: Base, graph: Graph, papers: set[str] | None = None) -> str:
    """Embed the graph in the page template."""
    # "<" is escaped so no title or quote can close the script element it is embedded in.
    data = json.dumps(payload(base, graph, papers), ensure_ascii=False).replace("<", "\\u003c")
    template = files("lab").joinpath("graph.html").read_text(encoding="utf-8")
    return template.replace("__GRAPH__", data)
