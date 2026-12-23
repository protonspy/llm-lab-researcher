"""Command line for the research base."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from . import graph as graphs
from . import semantic, sources, store
from .depth import measure, next_steps, pairs
from .search import WEAK, search, search_passages
from .view import render


def main(argv: list[str] | None = None) -> int:
    """Run one command. Exit codes: 0 fine, 1 error, 2 findings from ``check``."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    arguments = _parser().parse_args(argv)
    try:
        root = Path(arguments.root).resolve() if arguments.root else Path.cwd()
        if arguments.command == "init":
            store.init(root)
            print(f"research base ready in {root}")
            return 0
        base = store.load(root if arguments.root else store.find_root(root))
        return int(arguments.run(base, arguments) or 0)
    except store.BaseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lab", description=__doc__)
    parser.add_argument("--root", help="directory holding research/ (default: search upwards)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="create an empty research base here")

    def command(name: str, run: Any, text: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=text, description=text)
        sub.set_defaults(run=run)
        return sub

    sub = command("add", _add, "add papers to the corpus with arXiv metadata and references")
    sub.add_argument("papers", nargs="+", metavar="arxiv-id")
    sub.add_argument("--topic", help="also file the papers under this topic")

    sub = command(
        "text",
        _text,
        "cache full texts in .lab/text (never committed) and collect the papers they cite",
    )
    sub.add_argument("papers", nargs="+", metavar="arxiv-id")
    sub.add_argument(
        "--pdf", action="store_true", help="also read the PDF, whose tables the HTML may lack"
    )

    quick = "match words and links only: instant, but blind to paraphrase and other languages"
    sub = command("search", _search, "search papers, claims, concepts, topics and experiments")
    sub.add_argument("query")
    sub.add_argument("-n", "--limit", type=int, default=10)
    sub.add_argument("--kind", choices=("paper", "claim", "concept", "topic", "experiment"))
    sub.add_argument("--topic")
    sub.add_argument("--quick", action="store_true", help=quick)
    sub.add_argument("--json", action="store_true")

    sub = command("passages", _passages, "search inside the cached full texts, read or not")
    sub.add_argument("query")
    sub.add_argument("-n", "--limit", type=int, default=8)
    scope = sub.add_mutually_exclusive_group()
    scope.add_argument("--topic")
    scope.add_argument("--paper", metavar="arxiv-id")
    sub.add_argument("--quick", action="store_true", help=quick)

    sub = command("depth", _depth, "measure how deep a topic goes and what would deepen it")
    sub.add_argument("topic")

    sub = command("pairs", _pairs, "for each isolated claim, claims elsewhere to compare it with")
    sub.add_argument("--topic")

    sub = command("show", _show, "show a node and everything linked to it")
    sub.add_argument("node")

    sub = command("path", _path, "show how two nodes are connected")
    sub.add_argument("start")
    sub.add_argument("goal")

    sub = command("tensions", _tensions, "list claims that contradict or qualify each other")
    sub.add_argument("--topic")

    sub = command("gaps", _gaps, "list missing papers, unread papers and single-source claims")
    sub.add_argument("--topic")
    sub.add_argument("--min-citations", type=int, default=3)

    command("check", _check, "validate ids, claims, relations, quotes and citations")

    sub = command("graph", _graph, "write an interactive view of the graph to one HTML file")
    sub.add_argument("--topic")
    sub.add_argument("-o", "--output", default=".lab/graph.html")

    sub = command("bib", _bib, "print BibTeX for a topic")
    sub.add_argument("topic")
    return parser


def _checked_ids(values: list[str]) -> list[str]:
    ids = [re.sub(r"v\d+$", "", value) for value in values]
    for paper_id in ids:
        if not store.PAPER_ID.fullmatch(paper_id):
            raise store.BaseError(f"`{paper_id}` is not an arXiv id")
    return list(dict.fromkeys(ids))


def _papers_in(base: store.Base, topic: str | None) -> set[str] | None:
    if topic is None:
        return None
    if topic not in base.topics:
        raise store.BaseError(f"unknown topic `{topic}`; have: {', '.join(base.topics) or 'none'}")
    return {i for i, entry in base.papers.items() if topic in entry.get("topics", [])}


def _node(base: store.Base, graph: graphs.Graph, name: str) -> str:
    for candidate in (name, f"concept:{name}", f"topic:{name}", f"experiment:{name}"):
        if candidate in graph.nodes:
            return candidate
    raise store.BaseError(f"nothing called `{name}`; try `lab search`")


def _add(base: store.Base, arguments: argparse.Namespace) -> None:
    ids = _checked_ids(arguments.papers)
    _papers_in(base, arguments.topic)
    metadata = sources.fetch_metadata(ids)
    try:
        references = sources.fetch_references(ids)
    except store.BaseError as error:
        print(f"warning: no references from Semantic Scholar ({error})", file=sys.stderr)
        references = {}
    for paper_id, entry in metadata.items():
        old = base.papers.get(paper_id, {})
        topics = {*old.get("topics", []), *([arguments.topic] if arguments.topic else [])}
        cited = {*old.get("references", []), *references.get(paper_id, [])}
        base.papers[paper_id] = {**entry, "topics": sorted(topics), "references": sorted(cited)}
        print(f"{paper_id}  {len(cited):>3} arXiv references  {entry['title']}")
    store.save_corpus(base)


def _text(base: store.Base, arguments: argparse.Namespace) -> int:
    ids = _checked_ids(arguments.papers)
    unknown = [paper_id for paper_id in ids if paper_id not in base.papers]
    if unknown:
        raise store.BaseError(f"not in the corpus, `lab add` first: {', '.join(unknown)}")
    base.text_cache.mkdir(parents=True, exist_ok=True)
    read_pdf = None
    failed = downloads = 0

    def cache(paper_id: str, suffix: str) -> None:
        """Fetch one form of a paper unless it is there already."""
        nonlocal read_pdf, downloads
        target = base.text_cache / f"{store.file_stem(paper_id)}{suffix}"
        if target.is_file():
            return
        if suffix == ".pdf.md" and read_pdf is None:
            read_pdf = sources.pdf_reader()
        if downloads:
            time.sleep(sources.ARXIV_DELAY)
        downloads += 1
        if suffix == ".txt":
            text = sources.fetch_text(paper_id)
        else:
            text = read_pdf(sources.fetch_pdf(paper_id), paper_id)
        target.write_text(text, encoding="utf-8", newline="\n")

    for paper_id in ids:
        try:
            try:
                cache(paper_id, ".txt")
            except store.BaseError as error:
                print(f"{paper_id}: no HTML, reading the PDF ({error})", file=sys.stderr)
                cache(paper_id, ".pdf.md")
            if arguments.pdf:
                cache(paper_id, ".pdf.md")
        except store.BaseError as error:
            failed += 1
            stem = base.text_cache / store.file_stem(paper_id)
            print(f"{error}; or save the text as {stem}.txt", file=sys.stderr)
        text = store.paper_text(base, paper_id)
        if text is None:
            continue
        entry = base.papers[paper_id]
        cited = {*entry.get("references", []), *sources.cited_ids(text, [paper_id])}
        entry["references"] = sorted(cited)
        stem = store.file_stem(paper_id)
        have = [
            f"{stem}{end}" for end in store.TEXTS if (base.text_cache / f"{stem}{end}").is_file()
        ]
        print(f"{paper_id}  {len(text):>7} characters  {base.text_cache}: {', '.join(have)}")
    store.save_corpus(base)
    return 1 if failed else 0


def _models(base: store.Base, arguments: argparse.Namespace) -> dict[str, Any]:
    """The search models, or nothing when they are unwanted or not installed."""
    if arguments.quick:
        return {}
    if not semantic.available():
        print("matching words only; for meaning too: uv sync --extra gpu", file=sys.stderr)
        return {}
    directory = base.root / ".lab"
    return {"similar": semantic.embedder(directory), "rerank": semantic.reranker(directory)}


def _search(base: store.Base, arguments: argparse.Namespace) -> None:
    _papers_in(base, arguments.topic)
    hits = search(
        base,
        graphs.build(base),
        arguments.query,
        limit=arguments.limit,
        kind=arguments.kind,
        topic=arguments.topic,
        **_models(base, arguments),
    )
    if arguments.json:
        rows = [
            {
                "id": hit.node.id,
                "kind": hit.node.kind,
                "title": hit.node.title,
                "score": round(hit.score, 4),
                "snippet": hit.snippet,
                "via": hit.via,
                "fit": hit.fit,
            }
            for hit in hits
        ]
        print(json.dumps(rows, indent=1, ensure_ascii=False))
        return
    if not hits:
        print("no match")
    fits = [hit.fit for hit in hits if hit.fit is not None]
    if fits and max(fits) < WEAK:
        print("weak match: the base may not cover this, so judge these before using them")
    for hit in hits:
        print(f"{hit.score:.2f}  {hit.node.kind:<10} {hit.node.id}  {hit.node.title}")
        print(f"      {hit.snippet}" if hit.snippet else f"      linked through {hit.via}")


def _passages(base: store.Base, arguments: argparse.Namespace) -> None:
    papers = _papers_in(base, arguments.topic)
    if arguments.paper:
        papers = set(_checked_ids([arguments.paper]))
        if not papers <= base.papers.keys():
            raise store.BaseError(f"`{arguments.paper}` is not in the corpus")
    scope = set(base.papers) if papers is None else papers
    hits = search_passages(
        base,
        arguments.query,
        papers=scope,
        limit=arguments.limit,
        each=arguments.limit if arguments.paper else 2,
        **_models(base, arguments),
    )
    for hit in hits:
        print(f"## {hit.paper}  {base.papers[hit.paper]['title']}\n{hit.text}\n")
    texts = sum(store.paper_text(base, paper_id) is not None for paper_id in scope)
    print(f"searched {texts} of {len(scope)} papers; `lab text <id>` caches a missing one")


def _depth(base: store.Base, arguments: argparse.Namespace) -> None:
    _papers_in(base, arguments.topic)
    depth = measure(base, graphs.build(base), arguments.topic)
    print(f"papers: {', '.join(f'{count} {name}' for name, count in depth.read.most_common())}")
    print(f"claims: {depth.claims}, of which {len(depth.isolated)} no other paper speaks to")
    for h in depth.hypotheses:
        print(f"{h.id}  {h.verdict}, evidence from {len(h.papers)} papers  {h.says}")
    print("next:")
    for step in next_steps(depth):
        print(f"  - {step}")


def _pairs(base: store.Base, arguments: argparse.Namespace) -> None:
    graph = graphs.build(base)
    for claim, others in pairs(base, graph, _papers_in(base, arguments.topic)):
        print(f"{claim}  {graph.nodes[claim].title}")
        for other in others:
            print(f"    ? {other}  {graph.nodes[other].title}")


def _show(base: store.Base, arguments: argparse.Namespace) -> None:
    graph = graphs.build(base)
    node = graph.nodes[_node(base, graph, arguments.node)]
    print(f"{node.kind} {node.id}\n{node.title}")
    if node.kind == "claim":
        paper_id, claim_id = node.id.split("#")
        claim = next(c for c in store.claims_of(base.notes[paper_id]) if c["id"] == claim_id)
        print(f"{claim.get('kind')}, {claim.get('where')}\n> {claim.get('quote')}")
    elif node.kind == "concept":
        print(base.concepts[node.id.removeprefix("concept:")].get("definition", ""))
    elif node.kind == "paper":
        entry = base.papers[node.id]
        note = base.notes.get(node.id)
        print(f"{entry['published']}  {', '.join(entry['authors'][:4])}")
        print(f"read: {note.meta.get('read') if note else 'no note'}")
    for edge in sorted(graph.links[node.id], key=lambda edge: (edge.type, edge.source)):
        arrow = "->" if edge.source == node.id else "<-"
        other = graph.nodes[graphs.other_end(edge, node.id)]
        detail = " ".join(
            part for part in (f"[{edge.basis}]" if edge.basis else "", edge.why) if part
        )
        print(f"  {arrow} {edge.type:<11} {other.id}  {detail or other.title}")


def _path(base: store.Base, arguments: argparse.Namespace) -> None:
    graph = graphs.build(base)
    node = _node(base, graph, arguments.start)
    path = graphs.shortest_path(graph, node, _node(base, graph, arguments.goal))
    if path is None:
        print("not connected")
        return
    print(f"{node}  {graph.nodes[node].title}")
    for edge in path:
        arrow = "->" if edge.source == node else "<-"
        node = graphs.other_end(edge, node)
        print(f"  {arrow} {edge.type}  {node}  {graph.nodes[node].title}")


def _tensions(base: store.Base, arguments: argparse.Namespace) -> None:
    graph = graphs.build(base)
    found = graphs.tensions(graph, _papers_in(base, arguments.topic))
    for edge in found:
        print(f"{edge.source} {edge.type} {edge.target}  [{edge.basis}] {edge.why}")
    if not found:
        print("none recorded")


def _gaps(base: store.Base, arguments: argparse.Namespace) -> None:
    found = graphs.gaps(
        base, graphs.build(base), _papers_in(base, arguments.topic), arguments.min_citations
    )
    print(f"cited by at least {arguments.min_citations} papers here, not in the corpus:")
    for paper_id, count in found.missing:
        print(f"  {count:>3}  {paper_id}")
    print("in the corpus, not read beyond the abstract:")
    for paper_id in found.unread:
        print(f"  {paper_id}  {base.papers[paper_id]['title']}")
    print(f"claims no other paper or experiment speaks to: {len(found.single_source)}")
    for claim in found.single_source:
        print(f"  {claim}")


def _check(base: store.Base, arguments: argparse.Namespace) -> int:
    report = store.check(base)
    for problem in report.problems:
        print(problem)
    claims = sum(len(store.claims_of(note)) for note in base.notes.values())
    print(
        f"{len(base.papers)} papers, {len(base.notes)} notes, {claims} claims; quotes: "
        f"{report.quotes_verified} verified, {report.quotes_unverified} without cached text; "
        f"{len(report.problems)} problems"
    )
    return 2 if report.problems else 0


def _graph(base: store.Base, arguments: argparse.Namespace) -> None:
    output = base.root / arguments.output
    output.parent.mkdir(parents=True, exist_ok=True)
    page = render(base, graphs.build(base), _papers_in(base, arguments.topic))
    output.write_text(page, encoding="utf-8", newline="\n")
    print(output)


def _bib(base: store.Base, arguments: argparse.Namespace) -> None:
    for paper_id in sorted(_papers_in(base, arguments.topic) or ()):
        print(bibtex(paper_id, base.papers[paper_id]))


def bibtex(paper_id: str, entry: dict[str, Any]) -> str:
    """One BibTeX entry, built only from arXiv metadata."""
    surname = re.sub(r"\W", "", entry["authors"][0].split()[-1]).lower()
    year = entry["published"][:4]
    title = re.sub(r"([&%#_])", r"\\\1", entry["title"])
    return (
        f"@misc{{{surname}{year}_{paper_id.replace('.', '_').replace('/', '_')},\n"
        f"  title = {{{{{title}}}}},\n"
        f"  author = {{{' and '.join(entry['authors'])}}},\n"
        f"  year = {{{year}}},\n"
        f"  eprint = {{{paper_id}}},\n"
        f"  archivePrefix = {{arXiv}},\n"
        f"  primaryClass = {{{entry['categories'][0]}}}\n"
        f"}}"
    )


if __name__ == "__main__":
    sys.exit(main())
