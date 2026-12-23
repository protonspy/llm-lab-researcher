"""arXiv and Semantic Scholar: metadata, full text and references.

Only paper ids leave the machine. The User-Agent is deliberately generic.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Iterable
from html.parser import HTMLParser
from io import BytesIO
from typing import Any

from .store import PAPER_ID, BaseError

ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV_DELAY = 3.0  # arXiv asks for at most one request every three seconds
MAX_BYTES = 30_000_000
SHORTEST_PAPER = 10_000  # characters; arXiv serves the pages whose conversion broke off as well
_SKIPPED = {"script", "style", "nav", "header", "footer", "svg", "button"}
_BLOCKS = {"p", "div", "section", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "figcaption"}


def request(url: str, body: bytes | None = None, attempts: int = 4) -> bytes:
    """Fetch an HTTPS URL, retrying the responses that ask for patience."""
    if not url.startswith("https://"):
        raise BaseError(f"refusing to fetch {url}")
    headers = {"User-Agent": "research-corpus-tool/0.1"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    for attempt in range(attempts):
        try:
            call = urllib.request.Request(url, data=body, headers=headers)  # noqa: S310
            with urllib.request.urlopen(call, timeout=60) as response:  # noqa: S310
                content: bytes = response.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                raise BaseError(f"{url}: response is larger than {MAX_BYTES} bytes")
            return content
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503) or attempt == attempts - 1:
                raise BaseError(f"{url}: HTTP {error.code}") from error
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == attempts - 1:
                raise BaseError(f"{url}: {error}") from error
        time.sleep(ARXIV_DELAY * 2**attempt)
    raise BaseError(f"{url}: no response")


def parse_feed(feed: bytes) -> dict[str, dict[str, Any]]:
    """Turn an arXiv Atom feed into corpus entries keyed by versionless id."""
    entries: dict[str, dict[str, Any]] = {}
    for node in ElementTree.fromstring(feed).iter(f"{ATOM}entry"):  # noqa: S314
        match = re.search(rf"/abs/({PAPER_ID.pattern})(?:v\d+)?$", node.findtext(f"{ATOM}id") or "")
        if not match:
            continue

        def text(tag: str, parent: ElementTree.Element = node) -> str:
            return " ".join((parent.findtext(f"{ATOM}{tag}") or "").split())

        entries[match.group(1)] = {
            "title": text("title"),
            "authors": [text("name", author) for author in node.iter(f"{ATOM}author")],
            "published": text("published")[:10],
            "updated": text("updated")[:10],
            "categories": [c.get("term", "") for c in node.iter(f"{ATOM}category")],
            "abstract": text("summary"),
        }
    return entries


def fetch_metadata(paper_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Fetch authoritative metadata; every requested id must resolve."""
    found: dict[str, dict[str, Any]] = {}
    for start in range(0, len(paper_ids), 50):
        if start:
            time.sleep(ARXIV_DELAY)
        batch = paper_ids[start : start + 50]
        url = f"https://export.arxiv.org/api/query?max_results={len(batch)}&id_list="
        found |= parse_feed(request(url + ",".join(batch)))
    missing = [paper_id for paper_id in paper_ids if paper_id not in found]
    if missing:
        raise BaseError(f"arXiv does not know: {', '.join(missing)}")
    return found


def fetch_references(paper_ids: list[str]) -> dict[str, list[str]]:
    """Fetch the arXiv ids each paper cites, from Semantic Scholar."""
    url = (
        "https://api.semanticscholar.org/graph/v1/paper/batch"
        "?fields=externalIds,references.externalIds"
    )
    body = json.dumps({"ids": [f"ARXIV:{paper_id}" for paper_id in paper_ids]}).encode()
    answer = json.loads(request(url, body))
    references: dict[str, list[str]] = {}
    for paper_id, paper in zip(paper_ids, answer, strict=True):
        cited = (paper or {}).get("references") or []
        ids = {(item.get("externalIds") or {}).get("ArXiv") for item in cited}
        references[paper_id] = sorted(i for i in ids if i and PAPER_ID.fullmatch(i))
    return references


class _TextExtractor(HTMLParser):
    """Readable text from an arXiv HTML page, with formulas kept as their LaTeX source."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skipping = 0
        self.in_math = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIPPED:
            self.skipping += 1
        elif tag == "math":
            self.in_math += 1
            if not self.skipping:
                self.parts.append(dict(attrs).get("alttext") or "")
        elif tag in _BLOCKS or tag == "br":
            self.parts.append("\n")
        elif tag in ("td", "th"):
            self.parts.append(" | ")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED:
            self.skipping = max(0, self.skipping - 1)
        elif tag == "math":
            self.in_math = max(0, self.in_math - 1)

    def handle_data(self, data: str) -> None:
        if not self.skipping and not self.in_math:
            self.parts.append(data)


def html_to_text(page: str) -> str:
    """Flatten an arXiv HTML page into plain text."""
    extractor = _TextExtractor()
    extractor.feed(page)
    lines = (" ".join(line.split()) for line in "".join(extractor.parts).splitlines())
    return "\n".join(line for line in lines if line) + "\n"


def fetch_text(paper_id: str) -> str:
    """Fetch the full text of a paper from its arXiv HTML rendering, or fail if it is cut short."""
    url = f"https://arxiv.org/html/{paper_id}"
    text = html_to_text(request(url).decode("utf-8", "replace"))
    if len(text) < SHORTEST_PAPER:
        raise BaseError(f"{url}: the page stops after {len(text)} characters")
    return text


def pdf_reader() -> Callable[[bytes, str], str]:
    """Load Docling once, and return what turns a PDF into Markdown with its tables intact."""
    try:
        from docling.datamodel.base_models import DocumentStream, InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
    except ImportError as error:
        raise BaseError("reading PDFs needs the gpu extra: uv sync --extra gpu") from error
    # arXiv PDFs carry their text, so recognising characters would only add mistakes.
    options = PdfFormatOption(pipeline_options=PdfPipelineOptions(do_ocr=False))
    converter = DocumentConverter(
        allowed_formats=[InputFormat.PDF], format_options={InputFormat.PDF: options}
    )

    def read(content: bytes, name: str) -> str:
        stream = DocumentStream(name=f"{name}.pdf", stream=BytesIO(content))
        try:
            return converter.convert(stream).document.export_to_markdown()
        except Exception as error:  # Docling raises many kinds, and one bad file is not fatal
            raise BaseError(f"{name}: Docling could not read the PDF: {error}") from error

    return read


def fetch_pdf(paper_id: str) -> bytes:
    content = request(f"https://arxiv.org/pdf/{paper_id}")
    if not content.startswith(b"%PDF"):
        raise BaseError(f"{paper_id}: arXiv did not return a PDF")
    return content


def cited_ids(text: str, own_ids: Iterable[str] = ()) -> list[str]:
    """arXiv ids written out in a paper's text, minus the paper's own."""
    ids = set(re.findall(r"(?i:arxiv(?:\.org/(?:abs|pdf)/|[:\s]\s*))(\d{4}\.\d{4,5})", text))
    return sorted(ids - set(own_ids))
