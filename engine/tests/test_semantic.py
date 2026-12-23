import sys
from types import SimpleNamespace

import pytest

from lab import semantic

np = pytest.importorskip("numpy", reason="needs the gpu extra")


class FakeEncoder:
    """Embeds a text as how often it says each of three words."""

    def __init__(self):
        self.encoded = []

    def _vector(self, text):
        counts = np.array([text.count(word) + 0.01 for word in ("cat", "dog", "fish")])
        return (counts / np.linalg.norm(counts)).astype(np.float32)

    def encode_query(self, query, **options):
        return self._vector(query)

    def encode_document(self, texts, **options):
        self.encoded += texts
        return np.stack([self._vector(text) for text in texts])


@pytest.fixture
def encoder(monkeypatch):
    fake = FakeEncoder()
    monkeypatch.setattr(semantic, "_load", lambda *arguments, **options: fake)
    return fake


def test_the_closest_text_scores_highest(tmp_path, encoder):
    scores = semantic.embedder(tmp_path)(["a cat", "a dog", "a fish"], "dog dog")
    assert scores.index(max(scores)) == 1
    assert semantic.embedder(tmp_path)([], "dog") == []


def test_a_text_is_embedded_once(tmp_path, encoder):
    semantic.embedder(tmp_path)(["a cat", "a dog"], "cat")
    semantic.embedder(tmp_path)(["a cat", "a dog", "a fish"], "dog")
    assert encoder.encoded == ["a cat", "a dog", "a fish"]


def test_an_interrupted_run_keeps_what_was_done(tmp_path, encoder, monkeypatch):
    monkeypatch.setattr(semantic, "CHUNK", 1)
    original = encoder.encode_document

    def fails_on_the_second(texts, **options):
        if encoder.encoded:
            raise KeyboardInterrupt
        return original(texts, **options)

    monkeypatch.setattr(encoder, "encode_document", fails_on_the_second)
    with pytest.raises(KeyboardInterrupt):
        semantic.embedder(tmp_path)(["a cat", "a dog"], "cat")
    monkeypatch.setattr(encoder, "encode_document", original)
    semantic.embedder(tmp_path)(["a cat", "a dog"], "cat")
    assert encoder.encoded == ["a cat", "a dog"]


def test_a_busy_cache_does_not_stop_the_search(tmp_path, encoder, monkeypatch):
    def busy(*paths):
        raise PermissionError

    monkeypatch.setattr(semantic.os, "replace", busy)
    assert len(semantic.embedder(tmp_path)(["a cat"], "cat")) == 1
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(("free", "device"), [(8e9, "cuda"), (1e9, "cpu")])
def test_a_model_moves_to_the_processor_when_the_gpu_is_full(monkeypatch, free, device):
    cuda = SimpleNamespace(is_available=lambda: True, mem_get_info=lambda: (free, 12e9))
    torch = SimpleNamespace(cuda=cuda, float16="half", float32="full")
    library = SimpleNamespace(CrossEncoder=lambda name, **options: options)
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "sentence_transformers", library)
    options = semantic._load("CrossEncoder", ("model", "revision"), gpu=True)
    assert options["device"] == device and options["revision"] == "revision"
    assert semantic._load("CrossEncoder", ("model", "revision"), gpu=False)["device"] == "cpu"
