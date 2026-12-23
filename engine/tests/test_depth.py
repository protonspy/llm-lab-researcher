import pytest

from lab import cli, store
from lab import graph as graphs
from lab.depth import measure, next_steps, pairs


@pytest.fixture
def base(root):
    return store.load(root)


def hypothesis(**changes):
    return {
        "id": "H1",
        "says": "It works",
        "rivals": ["H2"],
        "predicts": "A gap",
        "verdict": "open",
        **changes,
    }


def problems(base, *hypotheses):
    base.topics["loops"].meta["hypotheses"] = list(hypotheses)
    return [p for p in store.check(base).problems if p.startswith("loops")]


RIVAL = hypothesis(id="H2", rivals=["H1"])


def test_sound_hypotheses_pass(base):
    for changes in (
        {},
        {"verdict": "untested"},
        {"verdict": "disputed", "for": ["2601.00001#C1"], "against": ["2601.00002#C1"]},
        {"verdict": "refuted", "against": ["2601.00002#C1"]},
        {
            "verdict": "favoured",
            "for": ["2601.00001#C1", "2601.00002#C1"],
            "challenged": "2026-12-23",
        },
    ):
        assert problems(base, hypothesis(**changes), RIVAL) == [], changes


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"id": "one"}, "needs an id such as H1"),
        ({"id": "H2"}, "id used twice"),
        ({"predicts": ""}, "missing predicts"),
        ({"rivals": []}, "rivals must name"),
        ({"rivals": ["H1"]}, "rivals must name"),
        ({"rivals": ["H9"]}, "rivals must name"),
        ({"for": ["2601.00001#C9"]}, "is not a claim"),
        ({"for": ["2601.00001#C1"], "against": ["2601.00001#C1"]}, "both for and against"),
        ({"challenged": "yes"}, "must be a date"),
        ({"verdict": "true"}, "verdict must be one of"),
        ({"verdict": "favoured", "for": ["2601.00001#C1"]}, "at least two papers"),
        (
            {"verdict": "favoured", "for": ["2601.00001#C1", "2601.00002#C1"]},
            "attempt to refute it",
        ),
        ({"verdict": "disputed", "for": ["2601.00001#C1"]}, "claims on both sides"),
        ({"verdict": "refuted", "for": ["2601.00001#C1"]}, "needs a claim against it"),
    ],
)
def test_unsound_hypotheses_are_reported(base, changes, expected):
    assert any(expected in p for p in problems(base, hypothesis(**changes), RIVAL))


def test_depth_puts_ignored_counter_evidence_first(base):
    base.topics["loops"].meta["hypotheses"] = [
        hypothesis(**{"for": ["2601.00001#C1"], "challenged": "2026-12-23"})
    ]
    depth = measure(base, graphs.build(base), "loops")
    assert depth.hypotheses[0].not_weighed == ["2601.00002#C1"]
    assert "2601.00002#C1" in next_steps(depth)[0]
    assert depth.unread == [("2601.00003", 0)]
    assert depth.missing == [("2501.09999", 3)]
    base.topics["loops"].meta["hypotheses"][0]["against"] = ["2601.00002#C1"]
    assert measure(base, graphs.build(base), "loops").hypotheses[0].not_weighed == []


def test_depth_says_when_evidence_was_not_read_in_full(base):
    base.notes["2601.00001"].meta["read"] = "abstract"
    base.topics["loops"].meta["hypotheses"] = [hypothesis(**{"for": ["2601.00001#C1"]})]
    steps = next_steps(measure(base, graphs.build(base), "loops"))
    assert any("not read in full: 2601.00001" in step for step in steps)
    assert any("tried to refute" in step for step in steps)


def test_pairs_offers_claims_of_other_papers_only(base):
    base.notes["2601.00002"].meta["relations"] = []
    found = dict(pairs(base, graphs.build(base)))
    assert found["2601.00001#C1"] == ["2601.00002#C1"]


def test_commands(root, capsys):
    assert cli.main(["--root", str(root), "depth", "loops"]) == 0
    assert "write rival hypotheses" in capsys.readouterr().out
    assert cli.main(["--root", str(root), "depth", "nowhere"]) == 1
    assert cli.main(["--root", str(root), "pairs"]) == 0
    assert cli.main(["--root", str(root), "passages", "zebra", "--paper", "2601.00003"]) == 0
    assert "searched 0 of 1 papers" in capsys.readouterr().out
    assert cli.main(["--root", str(root), "passages", "zebra", "--paper", "2699.00001"]) == 1


def test_numbers_must_be_printed_or_explained(base):
    base.text_cache.mkdir(parents=True)
    text = "It outperforms the strongest baseline: 1,024 rollouts, 41.2%."
    (base.text_cache / "2601.00001.txt").write_text(text, encoding="utf-8")
    claim = base.notes["2601.00001"].meta["claims"][0]
    claim["text"] = "With 1024 rollouts it reaches 41.2, 3.8 points more"
    found = store.check(base).problems
    assert [p for p in found if "3.8 not in the paper text" in p]
    claim["derived"] = "Table 1, 41.2 minus 37.4"
    assert store.check(base).problems == []


@pytest.mark.parametrize(
    ("claim", "text", "absent"),
    [
        ("42.6", "42.60", []),
        ("0.81", "AUCs of 0.813", []),
        ("0.82", "AUCs of 0.813", ["0.82"]),
        ("50", "49.8", ["50"]),
        ("1,024", "1024", []),
        ("0", "nothing", ["0"]),
        ("37.5 to 55.0", "[37.5,55.0]", []),
        ("305", r"$\sim305$ hours", []),
    ],
)
def test_numbers_are_compared_by_value(claim, text, absent):
    assert store.absent_numbers(claim, text) == absent


def test_names_are_not_numbers():
    assert store.absent_numbers("Qwen3 on v6 gains 7", "nothing") == ["7"]
