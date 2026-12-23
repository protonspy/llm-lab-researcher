import json
import urllib.error

import pytest

from lab import cli, sources, store

FEED = b"""<?xml version='1.0'?>
<feed xmlns="http://www.w3.org/2005/Atom">
 <entry><id>http://arxiv.org/abs/2601.20802v2</id><title>Reinforcement
  Learning</title><published>2026-01-28T00:00:00Z</published>
  <updated>2026-02-16T00:00:00Z</updated><summary> A  summary </summary>
  <author><name>Jonas H</name></author><category term="cs.LG"/></entry>
 <entry><id>http://arxiv.org/api/errors</id><title>Error</title></entry>
</feed>"""


class Response:
    def __init__(self, content):
        self.content = content

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def read(self, _limit):
        return self.content


def test_parse_feed_drops_versions_and_errors():
    entries = sources.parse_feed(FEED)
    assert list(entries) == ["2601.20802"]
    assert entries["2601.20802"]["title"] == "Reinforcement Learning"
    assert entries["2601.20802"]["abstract"] == "A summary"
    assert entries["2601.20802"]["published"] == "2026-01-28"


def test_unknown_ids_are_an_error(monkeypatch):
    monkeypatch.setattr(sources, "request", lambda url, body=None: FEED)
    with pytest.raises(store.BaseError, match=r"does not know: 2601\.00009"):
        sources.fetch_metadata(["2601.20802", "2601.00009"])


def test_references_keep_only_arxiv_ids(monkeypatch):
    answer = [
        {"references": [{"externalIds": {"ArXiv": "2501.00001"}}, {"externalIds": None}]},
        None,
    ]
    monkeypatch.setattr(sources, "request", lambda url, body=None: json.dumps(answer).encode())
    assert sources.fetch_references(["2601.20802", "2601.00009"]) == {
        "2601.20802": ["2501.00001"],
        "2601.00009": [],
    }


def test_html_to_text_keeps_formulas_and_drops_scripts():
    page = (
        "<nav>menu</nav><p>Loss <math alttext='\\alpha'><mi>a</mi></math> falls"
        "<script>x()</script></p><table><tr><td>GRPO</td><td>41.2</td></tr></table>"
    )
    text = sources.html_to_text(page)
    assert "Loss \\alpha falls" in text
    assert "| GRPO | 41.2" in text
    assert "menu" not in text and "x()" not in text


def test_cited_ids():
    text = "arXiv:2501.00001, arXiv preprint arXiv:2402.03300 arxiv.org/abs/2601.20802"
    assert sources.cited_ids(text, ["2601.20802"]) == ["2402.03300", "2501.00001"]


def test_request_retries_then_gives_up(monkeypatch):
    calls = []

    def busy(call, timeout):
        calls.append(call)
        raise urllib.error.HTTPError(call.full_url, 429, "busy", {}, None)

    monkeypatch.setattr(sources.urllib.request, "urlopen", busy)
    monkeypatch.setattr(sources.time, "sleep", lambda _: None)
    with pytest.raises(store.BaseError, match="HTTP 429"):
        sources.request("https://example.org")
    assert len(calls) == 4


def test_request_does_not_retry_a_missing_page_or_leave_https(monkeypatch):
    def missing(call, timeout):
        raise urllib.error.HTTPError(call.full_url, 404, "no", {}, None)

    monkeypatch.setattr(sources.urllib.request, "urlopen", missing)
    with pytest.raises(store.BaseError, match="HTTP 404"):
        sources.request("https://example.org")
    with pytest.raises(store.BaseError, match="refusing"):
        sources.request("file:///etc/passwd")


def test_request_returns_the_body(monkeypatch):
    monkeypatch.setattr(sources.urllib.request, "urlopen", lambda call, timeout: Response(b"ok"))
    assert sources.request("https://example.org", b"{}") == b"ok"


@pytest.fixture
def offline(monkeypatch):
    entry = {**sources.parse_feed(FEED)["2601.20802"]}
    monkeypatch.setattr(sources, "fetch_metadata", lambda ids: {i: dict(entry) for i in ids})
    monkeypatch.setattr(sources, "fetch_references", lambda ids: {i: ["2601.00001"] for i in ids})
    monkeypatch.setattr(sources, "fetch_text", lambda i: "See arXiv:2402.03300.")
    monkeypatch.setattr(sources.time, "sleep", lambda _: None)


def run(root, *arguments):
    return cli.main(["--root", str(root), *arguments])


def test_add_then_text_builds_up_one_entry(root, offline):
    assert run(root, "add", "2601.20802v2", "--topic", "loops") == 0
    assert run(root, "add", "2601.20802") == 0
    assert run(root, "text", "2601.20802") == 0
    entry = store.load(root).papers["2601.20802"]
    assert entry["topics"] == ["loops"]
    assert entry["references"] == ["2402.03300", "2601.00001"]


def test_add_survives_missing_references(root, offline, monkeypatch, capsys):
    def down(ids):
        raise store.BaseError("HTTP 429")

    monkeypatch.setattr(sources, "fetch_references", down)
    assert run(root, "add", "2601.20802") == 0
    assert "warning" in capsys.readouterr().err


def no_html(paper_id):
    raise store.BaseError("HTTP 404")


def test_text_falls_back_to_the_pdf(root, monkeypatch, capsys):
    monkeypatch.setattr(sources, "fetch_text", no_html)
    monkeypatch.setattr(sources, "fetch_pdf", lambda i: b"%PDF")
    monkeypatch.setattr(sources, "pdf_reader", lambda: lambda content, name: "| arXiv:2402.03300 |")
    assert run(root, "text", "2601.00001") == 0
    base = store.load(root)
    assert (base.text_cache / "2601.00001.pdf.md").is_file()
    assert "2402.03300" in base.papers["2601.00001"]["references"]
    assert "2601.00001.pdf.md" in capsys.readouterr().out


def test_pdf_is_read_on_request_and_loaded_once(root, monkeypatch):
    loaded = []
    monkeypatch.setattr(sources, "ARXIV_DELAY", 0)
    monkeypatch.setattr(sources, "fetch_text", lambda i: "html text")
    monkeypatch.setattr(sources, "fetch_pdf", lambda i: b"%PDF")
    monkeypatch.setattr(
        sources, "pdf_reader", lambda: loaded.append(1) or (lambda content, name: "pdf table")
    )
    assert run(root, "text", "2601.00001", "2601.00002", "--pdf") == 0
    assert loaded == [1]
    assert store.paper_text(store.load(root), "2601.00001") == "html text\npdf table"


def test_text_says_what_to_do_when_nothing_can_be_read(root, monkeypatch, capsys):
    def no_reader():
        raise store.BaseError("reading PDFs needs the gpu extra")

    monkeypatch.setattr(sources, "fetch_text", no_html)
    monkeypatch.setattr(sources, "pdf_reader", no_reader)
    assert run(root, "text", "2601.00001") == 1
    assert "save the text as" in capsys.readouterr().err


def test_a_page_that_is_not_a_pdf_is_refused(monkeypatch):
    monkeypatch.setattr(sources, "request", lambda url: b"<html>wait</html>")
    with pytest.raises(store.BaseError, match="did not return a PDF"):
        sources.fetch_pdf("2601.00001")


def test_text_saved_by_hand_is_used_instead_of_downloading(root, monkeypatch):
    def unexpected(paper_id):
        raise AssertionError("should not download")

    monkeypatch.setattr(sources, "fetch_text", unexpected)
    cache = root / ".lab" / "text"
    cache.mkdir(parents=True)
    (cache / "2601.00003.txt").write_text("Follows arXiv:2402.03300.", encoding="utf-8")
    assert run(root, "text", "2601.00003") == 0
    assert "2402.03300" in store.load(root).papers["2601.00003"]["references"]


@pytest.mark.parametrize(
    "arguments",
    [
        ("add", "../../etc/passwd"),
        ("add", "2601.20802", "--topic", "nope"),
        ("text", "2601.55555"),
        ("show", "nope"),
        ("bib", "nope"),
    ],
)
def test_bad_requests_exit_with_one(root, offline, arguments, capsys):
    assert run(root, *arguments) == 1
    assert capsys.readouterr().err.startswith("error:")


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        (("search", "OPSD"), "concept:opsd"),
        (("search", "OPSD", "--json"), '"kind": "concept"'),
        (("search", "unmatchedword"), "no match"),
        (("show", "2601.00001#C1"), "<- contradicts"),
        (("show", "opsd"), "One model is teacher and student."),
        (("show", "2601.00003"), "read: no note"),
        (("path", "opsd", "2601.00001#C1"), "asserts"),
        (("path", "opsd", "2601.00003"), "not connected"),
        (("tensions", "--topic", "loops"), "[stated] Gains vanish"),
        (("gaps",), "2501.09999"),
        (("check",), "0 problems"),
        (("bib", "loops"), "eprint = {2601.00001}"),
        (("graph",), "graph.html"),
    ],
)
def test_commands_print_what_they_promise(root, capsys, arguments, expected):
    assert run(root, *arguments) == 0
    assert expected in capsys.readouterr().out


def test_check_exits_with_two_on_problems(root):
    (root / "research" / "concepts.yaml").write_text("{}", encoding="utf-8")
    assert run(root, "check") == 2


def test_init_creates_a_working_base(tmp_path):
    assert run(tmp_path, "init") == 0
    assert run(tmp_path, "check") == 0


def test_a_page_that_breaks_off_is_not_a_paper(monkeypatch):
    monkeypatch.setattr(sources, "request", lambda url: b"<html><p>Abstract</p></html>")
    with pytest.raises(store.BaseError, match="stops after"):
        sources.fetch_text("2505.11855")
    page = b"<html><p>" + b"word " * 3000 + b"</p></html>"
    monkeypatch.setattr(sources, "request", lambda url: page)
    assert len(sources.fetch_text("2505.11855")) > sources.SHORTEST_PAPER
