import pytest

from lab import graph as graphs
from lab import store


@pytest.fixture
def base(root):
    return store.load(root)


@pytest.fixture
def graph(base):
    return graphs.build(base)


def test_build_links_every_layer(graph):
    kinds = {(edge.source, edge.type, edge.target) for edge in graph.edges}
    assert ("2601.00002#C1", "contradicts", "2601.00001#C1") in kinds
    assert ("2601.00001", "asserts", "2601.00001#C1") in kinds
    assert ("2601.00001", "about", "concept:opsd") in kinds
    assert ("2601.00002", "cites", "2601.00001") in kinds
    assert ("topic:loops", "includes", "2601.00003") in kinds
    assert not any(edge.target == "2501.09999" for edge in graph.edges)


def test_rank_conserves_mass_and_stays_near_the_seed(graph):
    scores = graphs.rank(graph, {"2601.00001#C1": 3.0})
    assert sum(scores.values()) == pytest.approx(1.0)
    assert max(scores, key=scores.get) == "2601.00001#C1"
    assert scores["2601.00002#C1"] > scores["concept:opsd"] > 0
    assert "2601.00003" not in scores  # reachable only through the topic hub


def test_rank_without_seeds_is_empty(graph):
    assert graphs.rank(graph, {}) == {}


def test_shortest_path(graph):
    path = graphs.shortest_path(graph, "concept:opsd", "2601.00001#C1")
    assert [edge.type for edge in path] == ["about", "asserts"]
    assert graphs.shortest_path(graph, "concept:opsd", "concept:opsd") == []
    assert graphs.shortest_path(graph, "2601.00001", "2601.00003") is None


def test_tensions_respect_scope(graph):
    assert [edge.type for edge in graphs.tensions(graph)] == ["contradicts"]
    assert graphs.tensions(graph, {"2601.00003"}) == []


def test_gaps(base, graph):
    found = graphs.gaps(base, graph)
    assert found.missing == [("2501.09999", 3)]
    assert found.unread == ["2601.00003"]
    assert found.single_source == []


def test_a_claim_nobody_answers_is_single_source(base):
    base.notes["2601.00002"].meta["relations"] = []
    found = graphs.gaps(base, graphs.build(base))
    assert found.single_source == ["2601.00001#C1", "2601.00002#C1"]
