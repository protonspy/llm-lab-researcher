import pytest

from lab import cli, semantic, store
from lab import graph as graphs
from lab.search import PASSAGE, expand, search, search_passages, split_passages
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


def test_passages_find_what_no_note_says(base):
    base.text_cache.mkdir(parents=True)
    body = "Intro line.\n" * 200 + "A hidden appendix mentions giraffes.\n" + "More text.\n" * 200
    (base.text_cache / "2601.00003.txt").write_text(body, encoding="utf-8")
    hits = search_passages(base, "giraffes")
    assert [hit.paper for hit in hits] == ["2601.00003"]
    assert "giraffes" in hits[0].text and len(hits[0].text) < 2 * PASSAGE
    assert search_passages(base, "giraffes", papers={"2601.00001"}) == []
    assert search_passages(base, "?!") == []


def test_passages_share_the_results_between_papers(base):
    base.text_cache.mkdir(parents=True)
    for paper in ("2601.00001", "2601.00003"):
        text = "giraffes everywhere\n" * 400
        (base.text_cache / f"{paper}.txt").write_text(text, encoding="utf-8")
    papers = [hit.paper for hit in search_passages(base, "giraffes", limit=4, each=2)]
    assert sorted(papers) == ["2601.00001"] * 2 + ["2601.00003"] * 2


def test_a_bibliography_is_not_a_passage():
    references = "\n".join(
        f"Someone et al. A paper about giraffes. {year}." for year in range(1990, 2010)
    )
    assert split_passages(references) == []
    assert split_passages("In 2024 giraffes were studied.") == ["In 2024 giraffes were studied."]


def about(word):
    """Stand in for a model: texts that contain the word fit the query, others do not."""
    return lambda texts, query: [0.9 if word in text.casefold() else 0.1 for text in texts]


def test_meaning_finds_what_no_word_matches(base):
    graph = graphs.build(base)
    assert search(base, graph, "listras") == []
    hits = search(base, graph, "listras", similar=about("zebra"))
    assert hits[0].node.id == "2601.00003"
    assert hits[0].similarity == 0.9 and "Zebra" in hits[0].snippet


def test_a_result_found_both_ways_comes_first(base):
    hits = search(base, graphs.build(base), "zebra", similar=about("zebra"))
    assert hits[0].node.id == "2601.00003" and hits[0].score == 1.0
    assert search(base, graphs.build(base), "zebra", similar=about("zebra"), topic="none") == []


def test_the_reranker_has_a_say_in_the_order(base):
    graph = graphs.build(base)
    plain = ids(base, "opsd model")
    hits = search(base, graph, "opsd model", rerank=about("overfitting"))
    moved = [hit.node.id for hit in hits]
    assert moved.index("2601.00002#C1") < plain.index("2601.00002#C1")
    assert next(hit.fit for hit in hits if hit.node.id == "2601.00002#C1") == 0.9


def test_results_the_reranker_did_not_read_stay_below(base, monkeypatch):
    monkeypatch.setattr("lab.search.RERANKED", 1)
    graph = graphs.build(base)
    plain = ids(base, "opsd model")
    hits = search(base, graph, "opsd model", rerank=about("overfitting"))
    assert [hit.node.id for hit in hits] == plain
    assert [hit.fit is not None for hit in hits] == [True] + [False] * (len(hits) - 1)


def test_passages_use_the_models_too(base):
    base.text_cache.mkdir(parents=True)
    (base.text_cache / "2601.00003.txt").write_text("They cross the river.", encoding="utf-8")
    (base.text_cache / "2601.00001.txt").write_text("They learn alone.", encoding="utf-8")
    hits = search_passages(base, "travessia", similar=about("river"))
    assert hits[0].paper == "2601.00003"
    hits = search_passages(base, "they", rerank=about("alone"), limit=1)
    assert hits[0].paper == "2601.00001"


def test_a_weak_match_is_announced(root, monkeypatch, capsys):
    monkeypatch.setattr(semantic, "available", lambda: True)
    monkeypatch.setattr(semantic, "embedder", lambda directory: about("zebra"))
    monkeypatch.setattr(semantic, "reranker", lambda d: lambda texts, query: [0.01] * len(texts))
    assert cli.main(["--root", str(root), "search", "zebra"]) == 0
    assert "weak match" in capsys.readouterr().out
    assert cli.main(["--root", str(root), "search", "zebra", "--quick"]) == 0
    assert "weak match" not in capsys.readouterr().out
