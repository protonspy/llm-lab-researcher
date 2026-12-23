import pytest

from lab import graph as graphs
from lab import store
from lab.search import expand, search
from lab.view import payload, render


@pytest.fixture
def base(root):
    return store.load(root)


def ids(base, query, **options):
    return [hit.node.id for hit in search(base, graphs.build(base), query, **options)]


def test_words_find_their_document(base):
    assert ids(base, "zebra")[0] == "2601.00003"


def test_an_alias_finds_the_concept_and_the_graph_finds_its_papers(base):
    hits = search(base, graphs.build(base), "OPSD")
    by_id = {hit.node.id: hit for hit in hits}
    assert hits[0].node.id == "concept:opsd"
    # Neither paper contains the acronym or its expansion in full.
    assert {"2601.00001", "2601.00002"} <= by_id.keys()
    assert by_id["2601.00002"].via or by_id["2601.00002"].snippet


def test_the_graph_adds_the_opposing_claim(base):
    query = "teaching beats reinforcement"
    assert "2601.00002#C1" not in ids(base, query, graph_share=0.0)
    assert "2601.00002#C1" in ids(base, query)


def test_filters_and_limit(base):
    assert set(ids(base, "opsd", kind="paper")) == {"2601.00001", "2601.00002"}
    assert len(ids(base, "opsd", limit=1)) == 1
    base.papers["2601.00002"]["topics"] = []
    assert "2601.00002" not in ids(base, "opsd", topic="loops")


@pytest.mark.parametrize("query", ["", "?!", 'a" OR node:*', "NEAR(", "unmatchedword"])
def test_odd_queries_never_raise(base, query):
    ids(base, query)


def test_expand_adds_the_other_names_once(base):
    assert expand(base, "why OPSD") == '"why" OR "OPSD" OR "On policy self distillation"'


def test_the_view_escapes_markup_and_respects_scope(base):
    base.papers["2601.00001"]["title"] = "</script><script>alert(1)"
    page = render(base, graphs.build(base))
    assert "</script><script>alert(1)" not in page
    assert "__GRAPH__" not in page
    only = payload(base, graphs.build(base), {"2601.00003"})
    assert [node["id"] for node in only["nodes"]] == ["2601.00003"]
