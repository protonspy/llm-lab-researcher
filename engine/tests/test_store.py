import pytest

from lab import store


def problems(root):
    return store.check(store.load(root)).problems


def edit(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_a_sound_base_has_no_problems(root):
    report = store.check(store.load(root))
    assert report.problems == []
    assert (report.quotes_verified, report.quotes_unverified) == (0, 2)


@pytest.mark.parametrize(
    ("file", "old", "new", "expected"),
    [
        ("papers/2601.00002.md", '"2601.00001#C1"', '"2601.00001#C9"', "target does not exist"),
        ("papers/2601.00002.md", "from: C1", "from: C7", "source claim `C7` does not exist"),
        ("papers/2601.00002.md", "contradicts", "dislikes", "type must be one of"),
        ("papers/2601.00002.md", "basis: stated", "basis: guess", "basis must be one of"),
        ("papers/2601.00002.md", "    why: Gains vanish on held-out problems\n", "", "missing why"),
        ("papers/2601.00001.md", "[opsd]", "[nope]", "unknown concept `nope`"),
        ("papers/2601.00001.md", "read: full", "read: skimmed", "read must be one of"),
        ("papers/2601.00001.md", "    where: Table 1\n", "", "C1: missing where"),
        ("papers/2601.00001.md", "kind: empirical", "kind: vibe", "kind must be one of"),
        ("papers/2601.00001.md", '"2601.00001"', '"2601.00003"', "file name does not match"),
        ("topics/loops/README.md", "2601.00002](", "2601.77777](", "cites unknown `2601.77777`"),
        ("topics/loops/README.md", "/2601.00002.md", "/2601.00001.md", "points to"),
        ("concepts.yaml", "opsd:", "OPSD_:", "not a lower-case hyphenated slug"),
    ],
)
def test_check_reports_each_kind_of_damage(root, file, old, new, expected):
    edit(root / "research" / file, old, new)
    assert any(expected in problem for problem in problems(root))


def test_quotes_are_compared_with_the_cached_text(root):
    cache = root / ".lab" / "text"
    cache.mkdir(parents=True)
    (cache / "2601.00001.txt").write_text("It outper-\nforms the strongest baseline.", "utf-8")
    (cache / "2601.00002.txt").write_text("Gains are real.", "utf-8")
    report = store.check(store.load(root))
    assert report.quotes_verified == 1
    assert report.problems == ["papers/2601.00002.md: C1: quote not found in the paper text"]


def test_abstract_only_notes_are_compared_with_the_abstract(root):
    note = root / "research" / "papers" / "2601.00001.md"
    edit(note, "read: full", "read: abstract")
    assert "quote not found" in problems(root)[0]
    edit(note, "outperforms the strongest baseline", "A model distils itself.")
    assert store.check(store.load(root)).quotes_verified == 1


@pytest.mark.parametrize(
    ("quote", "found"),
    [
        ("largely explained by overfitting", True),
        ("largely … overfitting", True),
        ("overfitting ... largely", False),  # fragments must keep their order
        ("...", False),
        ("fully explained", False),
    ],
)
def test_quote_in_text(quote, found):
    assert store.quote_in_text(quote, "are Largely explained\nby over\ufb01tting.") is found


def test_experiments_must_test_a_known_claim(root):
    folder = root / "experiments" / "replay"
    folder.mkdir(parents=True)
    readme = folder / "README.md"
    readme.write_text('---\nstatus: done\ntests: ["2601.00001#C5"]\n---\n', encoding="utf-8")
    assert problems(root) == [
        "replay: outcome must be one of supports, contradicts, inconclusive",
        "replay: tests unknown claim `2601.00001#C5`",
    ]


def test_save_corpus_round_trips(root):
    base = store.load(root)
    store.save_corpus(base)
    assert store.load(root).papers == base.papers
    assert not list((root / "research").glob("*.tmp"))


def test_init_never_overwrites(root):
    before = (root / "research" / "corpus.json").read_bytes()
    store.init(root)
    assert (root / "research" / "corpus.json").read_bytes() == before


def test_find_root_walks_up_and_fails_clearly(root, tmp_path_factory):
    assert store.find_root(root / "research" / "papers") == root
    with pytest.raises(store.BaseError, match="lab init"):
        store.find_root(tmp_path_factory.mktemp("empty"))


@pytest.mark.parametrize("content", ["no frontmatter", "---\n[: \n---\n", "---\n- a\n---\n"])
def test_broken_notes_name_the_file(root, content):
    (root / "research" / "papers" / "2601.00003.md").write_text(content, encoding="utf-8")
    with pytest.raises(store.BaseError, match=r"2601\.00003\.md"):
        store.load(root)


def test_broken_corpus_is_reported(root):
    (root / "research" / "corpus.json").write_text("{", encoding="utf-8")
    with pytest.raises(store.BaseError, match="not a valid corpus file"):
        store.load(root)


def test_legacy_ids_get_a_flat_file_name():
    assert store.PAPER_ID.fullmatch("cs/0309048")
    assert store.file_stem("cs/0309048") == "cs_0309048"
    assert not store.PAPER_ID.fullmatch("../../etc")


@pytest.mark.parametrize(
    ("quote", "found"),
    [
        ("rises by 3.4 points", True),
        ("rises by 34 points", False),
        ("R minus F is \u22120.019", True),
        ("R minus F is 0.019", False),
        ("between 2-3 rounds", True),
        ("between 2\u20133 rounds", True),
    ],
)
def test_a_quote_keeps_its_numbers(quote, found):
    text = "It rises by 3.4 points, R minus F is -0.019, between 2\u20133 rounds."
    assert store.quote_in_text(quote, text) is found
