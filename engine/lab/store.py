"""The research base on disk: reading it, writing the corpus, and checking it is sound."""

from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

PAPER_ID = re.compile(r"(?:\d{4}\.\d{4,5}|[a-z][a-z-]*(?:\.[A-Z]{2})?/\d{7})")
CLAIM_ID = re.compile(r"C\d+")
HYPOTHESIS_ID = re.compile(r"H\d+")
DATE = re.compile(r"\d{4}-\d\d-\d\d")
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CITATION = re.compile(rf"\[({PAPER_ID.pattern})(?:#({CLAIM_ID.pattern}))?\]\(([^)\s]+)\)")

# The PDF adds what arXiv's HTML loses, tables above all.
TEXTS = (".txt", ".pdf.md")
READ_DEPTHS = ("full", "partial", "abstract")
CLAIM_KINDS = ("empirical", "theoretical", "position")
RELATION_TYPES = ("extends", "uses", "evaluates", "supports", "qualifies", "contradicts")
RELATION_BASES = ("stated", "inferred")
# ``open`` means not looked into yet; ``untested`` means looked into, and nobody has measured it.
VERDICTS = ("open", "untested", "favoured", "disputed", "refuted")
EXPERIMENT_STATUSES = ("proposed", "running", "done")
OUTCOMES = ("supports", "contradicts", "inconclusive")


class BaseError(Exception):
    """The research base cannot be read, or a request against it makes no sense."""


@dataclass
class Document:
    """A Markdown file: its YAML frontmatter and its body."""

    path: Path
    meta: dict[str, Any]
    body: str


@dataclass
class Base:
    """Everything the engine knows, loaded from one research directory."""

    root: Path
    papers: dict[str, dict[str, Any]] = field(default_factory=dict)
    concepts: dict[str, dict[str, Any]] = field(default_factory=dict)
    notes: dict[str, Document] = field(default_factory=dict)
    topics: dict[str, Document] = field(default_factory=dict)
    experiments: dict[str, Document] = field(default_factory=dict)

    @property
    def research(self) -> Path:
        return self.root / "research"

    @property
    def text_cache(self) -> Path:
        return self.root / ".lab" / "text"


def file_stem(paper_id: str) -> str:
    """File name for a paper id; legacy ids such as ``cs/0309048`` hold a slash."""
    return paper_id.replace("/", "_")


def find_root(start: Path) -> Path:
    """Return the closest directory at or above ``start`` that holds a research base."""
    for candidate in (start, *start.parents):
        if (candidate / "research" / "corpus.json").is_file():
            return candidate
    raise BaseError(f"no research/corpus.json at or above {start}; run `lab init` to create one")


def init(root: Path) -> None:
    """Create an empty base in ``root``, leaving any file that already exists alone."""
    for directory in ("research/papers", "research/topics", "experiments"):
        (root / directory).mkdir(parents=True, exist_ok=True)
    corpus = root / "research" / "corpus.json"
    if not corpus.exists():
        corpus.write_text('{\n "papers": {}\n}\n', encoding="utf-8", newline="\n")
    concepts = root / "research" / "concepts.yaml"
    if not concepts.exists():
        concepts.write_text("{}\n", encoding="utf-8", newline="\n")


def parse_document(path: Path) -> Document:
    """Split a Markdown file into frontmatter and body."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
    if not match:
        raise BaseError(f"{path}: missing YAML frontmatter")
    try:
        meta = yaml.safe_load(match.group(1))
    except yaml.YAMLError as error:
        raise BaseError(f"{path}: invalid YAML frontmatter: {error}") from error
    if not isinstance(meta, dict):
        raise BaseError(f"{path}: frontmatter must be a mapping")
    return Document(path, meta, text[match.end() :])


def load(root: Path) -> Base:
    """Load the whole base. Structural problems raise; content problems are for ``check``."""
    base = Base(root)
    corpus = base.research / "corpus.json"
    try:
        base.papers = json.loads(corpus.read_text(encoding="utf-8"))["papers"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise BaseError(f"{corpus}: not a valid corpus file: {error}") from error

    concepts = base.research / "concepts.yaml"
    if concepts.exists():
        try:
            base.concepts = yaml.safe_load(concepts.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as error:
            raise BaseError(f"{concepts}: invalid YAML: {error}") from error
        if not isinstance(base.concepts, dict) or not all(
            isinstance(entry, dict) for entry in base.concepts.values()
        ):
            raise BaseError(f"{concepts}: every concept must be a mapping")

    for path in sorted((base.research / "papers").glob("*.md")):
        document = parse_document(path)
        base.notes[str(document.meta.get("paper", path.stem))] = document
    for path in sorted((base.research / "topics").glob("*/README.md")):
        base.topics[path.parent.name] = parse_document(path)
    for path in sorted((root / "experiments").glob("*/README.md")):
        base.experiments[path.parent.name] = parse_document(path)
    return base


def save_corpus(base: Base) -> None:
    """Write the corpus atomically, so an interrupted run cannot truncate it."""
    target = base.research / "corpus.json"
    payload = {"papers": dict(sorted(base.papers.items()))}
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    os.replace(temporary, target)


def claims_of(note: Document) -> list[dict[str, Any]]:
    """The well-formed claims of a paper note."""
    return [c for c in note.meta.get("claims") or [] if isinstance(c, dict) and c.get("id")]


def relations_of(note: Document) -> list[dict[str, Any]]:
    """The well-formed relations of a paper note."""
    return [r for r in note.meta.get("relations") or [] if isinstance(r, dict) and r.get("to")]


def hypotheses_of(topic: Document) -> list[dict[str, Any]]:
    """The well-formed hypotheses of a topic."""
    return [h for h in topic.meta.get("hypotheses") or [] if isinstance(h, dict) and h.get("id")]


def evidence_of(hypothesis: dict[str, Any]) -> list[str]:
    """Every claim a hypothesis was weighed against, on either side."""
    return [str(claim) for side in ("for", "against") for claim in hypothesis.get(side) or []]


def normalise(text: str) -> str:
    """Reduce text to lower-case letters and digits, so line breaks and dashes do not matter.

    Decimal points and minus signs stay, in one spelling: 3.4 is not 34, and -0.2 is not 0.2.
    """
    folded = unicodedata.normalize("NFKC", text).casefold()
    folded = re.sub(r"(?<=\d)\.(?=\d)", "·", folded)
    folded = re.sub(r"(?<![\w.)\]])[-\u2212\u2013\u2010\u2011]\s?(?=\d)", "±", folded)
    return "".join(character for character in folded if character.isalnum() or character in "·±")


def quote_in_text(quote: str, text: str) -> bool:
    """Whether every fragment of a quote, split at ellipses, occurs in ``text`` in order."""
    haystack = normalise(text)
    position = 0
    fragments = [normalise(part) for part in re.split(r"\[?(?:\.\.\.|…)\]?", quote)]
    fragments = [fragment for fragment in fragments if fragment]
    for fragment in fragments:
        found = haystack.find(fragment, position)
        if found < 0:
            return False
        position = found + len(fragment)
    return bool(fragments)


def _plain_numbers(text: str) -> str:
    """Drop thousands separators, and LaTeX commands that touch a number as in ``\\sim305``."""
    return re.sub(r",(?=\d{3}(?!\d))", "", re.sub(r"\\[a-zA-Z]+", " ", text))


def absent_numbers(claim: str, text: str) -> list[str]:
    """Numbers a claim states that its paper never prints, not even with more decimals.

    A number that is printed may still be the wrong one: this finds mistakes and proves nothing.
    """
    printed = {Decimal(number) for number in NUMBER.findall(_plain_numbers(text))}
    absent = []
    for number in dict.fromkeys(NUMBER.findall(_plain_numbers(claim))):
        stated = Decimal(number)
        half = Decimal(5).scaleb(int(stated.as_tuple().exponent) - 1)
        rounds = "." in number and any(abs(stated - other) <= half for other in printed)
        if stated not in printed and not rounds:
            absent.append(number)
    return absent


def paper_text(base: Base, paper_id: str) -> str | None:
    """The cached text of a paper: its HTML, its PDF, or both one after the other."""
    stem = base.text_cache / file_stem(paper_id)
    found = [f"{stem}{suffix}" for suffix in TEXTS if Path(f"{stem}{suffix}").is_file()]
    return "\n".join(Path(path).read_text(encoding="utf-8") for path in found) or None


@dataclass
class Report:
    """What ``check`` found, and how many quotes it could compare with a source text."""

    problems: list[str] = field(default_factory=list)
    quotes_verified: int = 0
    quotes_unverified: int = 0


def check(base: Base) -> Report:
    """Validate every reference, claim, quote and citation in the base."""
    report = Report()
    claims = {
        f"{paper}#{claim['id']}" for paper, note in base.notes.items() for claim in claims_of(note)
    }
    targets = set(base.papers) | claims

    for paper_id, entry in base.papers.items():
        if not PAPER_ID.fullmatch(paper_id):
            report.problems.append(f"corpus: `{paper_id}` is not an arXiv id")
        for topic in entry.get("topics", []):
            if topic not in base.topics:
                report.problems.append(f"corpus: {paper_id} is in unknown topic `{topic}`")
    for concept, entry in base.concepts.items():
        if not SLUG.fullmatch(str(concept)):
            report.problems.append(f"concepts: `{concept}` is not a lower-case hyphenated slug")
        if not entry.get("name") or not entry.get("definition"):
            report.problems.append(f"concepts: `{concept}` needs a name and a definition")
        for other in entry.get("related") or []:
            if other not in base.concepts:
                report.problems.append(f"concepts: `{concept}` relates to unknown `{other}`")

    for paper_id, note in base.notes.items():
        _check_note(base, paper_id, note, targets, report)
    for name, document in [*base.topics.items(), *base.experiments.items()]:
        _check_citations(name, document, targets, report)
    for name, document in base.topics.items():
        _check_hypotheses(name, document, claims, report)
    for name, document in base.experiments.items():
        _check_experiment(name, document, claims, report)
    return report


def _check_note(
    base: Base, paper_id: str, note: Document, targets: set[str], report: Report
) -> None:
    label = f"papers/{note.path.name}"

    def problem(message: str) -> None:
        report.problems.append(f"{label}: {message}")

    if paper_id not in base.papers:
        problem(f"paper `{paper_id}` is not in the corpus")
    if note.path.stem != file_stem(paper_id):
        problem(f"file name does not match paper `{paper_id}`")
    depth = note.meta.get("read")
    if depth not in READ_DEPTHS:
        problem(f"read must be one of {', '.join(READ_DEPTHS)}")
    for concept in note.meta.get("concepts") or []:
        if concept not in base.concepts:
            problem(f"unknown concept `{concept}`")

    text = paper_text(base, paper_id)
    if text is None and depth == "abstract" and paper_id in base.papers:
        text = base.papers[paper_id]["abstract"]
    seen: set[str] = set()
    for claim in note.meta.get("claims") or []:
        if not isinstance(claim, dict) or not CLAIM_ID.fullmatch(str(claim.get("id"))):
            problem("every claim needs an id such as C1")
            continue
        claim_id = claim["id"]
        if claim_id in seen:
            problem(f"duplicate claim {claim_id}")
        seen.add(claim_id)
        if claim.get("kind") not in CLAIM_KINDS:
            problem(f"{claim_id}: kind must be one of {', '.join(CLAIM_KINDS)}")
        for key in ("text", "where", "quote"):
            if not claim.get(key):
                problem(f"{claim_id}: missing {key}")
        if claim.get("quote"):
            if text is None:
                report.quotes_unverified += 1
            elif quote_in_text(str(claim["quote"]), text):
                report.quotes_verified += 1
            else:
                problem(f"{claim_id}: quote not found in the paper text")
        if text is not None and not claim.get("derived"):
            absent = absent_numbers(str(claim.get("text", "")), text)
            if absent:
                problem(
                    f"{claim_id}: {', '.join(absent)} not in the paper text; correct the claim, "
                    "or say in `derived` where the number comes from"
                )

    for relation in note.meta.get("relations") or []:
        if not isinstance(relation, dict):
            problem("every relation must be a mapping")
            continue
        name = f"relation to {relation.get('to')}"
        if relation.get("type") not in RELATION_TYPES:
            problem(f"{name}: type must be one of {', '.join(RELATION_TYPES)}")
        if relation.get("basis") not in RELATION_BASES:
            problem(f"{name}: basis must be one of {', '.join(RELATION_BASES)}")
        if relation.get("to") not in targets:
            problem(f"{name}: target does not exist")
        if relation.get("from") and relation["from"] not in seen:
            problem(f"{name}: source claim `{relation['from']}` does not exist")
        if not relation.get("why"):
            problem(f"{name}: missing why")


def _check_citations(name: str, document: Document, targets: set[str], report: Report) -> None:
    for paper_id, claim_id, link in CITATION.findall(document.body):
        target = f"{paper_id}#{claim_id}" if claim_id else paper_id
        if target not in targets:
            report.problems.append(f"{name}: cites unknown `{target}`")
        if not link.startswith(("http://", "https://")):
            resolved = document.path.parent / link.split("#")[0]
            if resolved.stem != file_stem(paper_id) or not resolved.is_file():
                report.problems.append(f"{name}: link for `{target}` points to `{link}`")


def _check_hypotheses(name: str, document: Document, claims: set[str], report: Report) -> None:
    entries = document.meta.get("hypotheses") or []
    known = [h.get("id") for h in entries if isinstance(h, dict)]
    for entry in entries:
        if not isinstance(entry, dict) or not HYPOTHESIS_ID.fullmatch(str(entry.get("id"))):
            report.problems.append(f"{name}: every hypothesis needs an id such as H1")
            continue

        def problem(message: str, label: str = f"{name}: {entry['id']}") -> None:
            report.problems.append(f"{label}: {message}")

        if known.count(entry["id"]) > 1:
            problem("id used twice")
        for key in ("says", "predicts"):
            if not entry.get(key):
                problem(f"missing {key}")
        rivals = entry.get("rivals") or []
        if not rivals or entry["id"] in rivals or not set(rivals) <= set(known):
            problem("rivals must name at least one other hypothesis of this topic")
        for claim in evidence_of(entry):
            if claim not in claims:
                problem(f"`{claim}` is not a claim")
        supporting, opposing = (set(map(str, entry.get(side) or [])) for side in ("for", "against"))
        if supporting & opposing:
            problem("a claim cannot be both for and against")
        challenged = entry.get("challenged")
        if challenged and not DATE.fullmatch(str(challenged)):
            problem("challenged must be a date, YYYY-MM-DD")
        verdict = entry.get("verdict")
        if verdict not in VERDICTS:
            problem(f"verdict must be one of {', '.join(VERDICTS)}")
        if verdict == "favoured" and len({c.split("#")[0] for c in supporting}) < 2:
            problem("favoured needs claims for it from at least two papers")
        if verdict == "favoured" and not challenged:
            problem("favoured needs the date of an attempt to refute it, in `challenged`")
        if verdict == "disputed" and not (supporting and opposing):
            problem("disputed needs claims on both sides")
        if verdict == "refuted" and not opposing:
            problem("refuted needs a claim against it")


def _check_experiment(name: str, document: Document, claims: set[str], report: Report) -> None:
    status = document.meta.get("status")
    if status not in EXPERIMENT_STATUSES:
        report.problems.append(f"{name}: status must be one of {', '.join(EXPERIMENT_STATUSES)}")
    if status == "done" and document.meta.get("outcome") not in OUTCOMES:
        report.problems.append(f"{name}: outcome must be one of {', '.join(OUTCOMES)}")
    tested = document.meta.get("tests") or []
    if not tested:
        report.problems.append(f"{name}: names no claim it tests")
    for target in tested:
        if target not in claims:
            report.problems.append(f"{name}: tests unknown claim `{target}`")
