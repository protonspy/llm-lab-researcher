"""Search by meaning, with two local models: one compares vectors, one reads pairs of texts.

Optional: both need the ``gpu`` extra. They run on this machine, so no text leaves it. They find
what words cannot, a paraphrase or a question in another language, and they cannot say that a
result is right: unrelated texts get middling scores too.
"""

from __future__ import annotations

import hashlib
import os
import sys
from collections.abc import Callable, Sequence
from importlib.util import find_spec
from pathlib import Path
from typing import Any

EMBEDDER = ("Qwen/Qwen3-Embedding-0.6B", "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3")
RERANKER = ("BAAI/bge-reranker-v2-m3", "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e")
TOKENS = 512
PAIR_TOKENS = 640  # query and text together
MANY = 50  # new texts from which moving to the GPU pays for itself
CHUNK = 1000  # texts embedded between saves, so an interruption loses little
GPU_BYTES = 2_500_000_000  # free memory a model needs with room to work

# How well each text fits the query. Only the order matters, and the scale depends on the model.
Scorer = Callable[[Sequence[str], str], Sequence[float]]


def available() -> bool:
    return find_spec("sentence_transformers") is not None


def _prepare(directory: Path) -> None:
    os.environ.setdefault("HF_HOME", str(directory / "huggingface"))
    for quiet in ("HF_HUB_DISABLE_TELEMETRY", "HF_HUB_DISABLE_PROGRESS_BARS", "TQDM_DISABLE"):
        os.environ.setdefault(quiet, "1")


def embedder(directory: Path) -> Scorer:
    """Cosine similarity in meaning. Vectors, and the model, are kept under ``directory``."""
    _prepare(directory)
    import numpy as np

    store = directory / f"vectors-{EMBEDDER[1][:8]}.npz"
    # One question takes the CPU a moment, and leaves the GPU to whoever trains or reads PDFs.
    model = _load("SentenceTransformer", EMBEDDER, gpu=False)
    model.max_seq_length = TOKENS

    def vectors(texts: Sequence[str]) -> Any:
        keys = [hashlib.sha256(text.encode()).hexdigest() for text in texts]
        known: dict[str, Any] = {}
        if store.is_file():
            with np.load(store) as saved:
                known = dict(zip(saved["keys"].tolist(), saved["vectors"], strict=True))
        new = {key: text for key, text in zip(keys, texts, strict=True) if key not in known}
        if new:
            maker = model
            if len(new) >= MANY:
                print(f"embedding {len(new)} new texts, once", file=sys.stderr)
                maker = _load("SentenceTransformer", EMBEDDER, gpu=True)
                maker.max_seq_length = TOKENS
            waiting = list(new.items())
            for start in range(0, len(waiting), CHUNK):
                part = waiting[start : start + CHUNK]
                made = maker.encode_document(
                    [text for _, text in part], batch_size=32, normalize_embeddings=True
                )
                names = [key for key, _ in part]
                known |= dict(zip(names, made.astype(np.float16), strict=True))
                _save(store, known)
        return np.stack([known[key] for key in keys]).astype(np.float32)

    def similar(texts: Sequence[str], query: str) -> Sequence[float]:
        if not texts:
            return []
        asked = model.encode_query(query, normalize_embeddings=True).astype(np.float32)
        return (vectors(texts) @ asked).tolist()

    return similar


def reranker(directory: Path) -> Scorer:
    """Scores from 0 to 1 by a model that reads query and text together: better and much slower."""
    _prepare(directory)
    model = _load("CrossEncoder", RERANKER, gpu=True, max_length=PAIR_TOKENS)

    def score(texts: Sequence[str], query: str) -> Sequence[float]:
        if not texts:
            return []
        return model.predict([(query, text) for text in texts], batch_size=16).tolist()

    return score


def _load(kind: str, source: tuple[str, str], *, gpu: bool, **options: Any) -> Any:
    """Load a pinned model, downloading it the first time, on the GPU if asked and it has room."""
    import sentence_transformers
    import torch

    name, revision = source
    roomy = gpu and torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > GPU_BYTES
    options |= {
        "revision": revision,
        "device": "cuda" if roomy else "cpu",
        "model_kwargs": {"dtype": torch.float16 if roomy else torch.float32},
    }
    make = getattr(sentence_transformers, kind)
    try:
        return make(name, local_files_only=True, **options)
    except OSError:
        print(f"downloading {name}, once", file=sys.stderr)
        return make(name, **options)


def _save(store: Path, known: dict[str, Any]) -> None:
    """Replace the cache in one step: a search in another process may be reading it."""
    import numpy as np

    store.parent.mkdir(parents=True, exist_ok=True)
    temporary = store.with_name(f"{store.stem}.{os.getpid()}.npz")
    np.savez(temporary, keys=np.array(list(known)), vectors=np.stack(list(known.values())))
    try:
        os.replace(temporary, store)
    except PermissionError:  # Windows refuses while another process reads; the next search retries
        temporary.unlink(missing_ok=True)
