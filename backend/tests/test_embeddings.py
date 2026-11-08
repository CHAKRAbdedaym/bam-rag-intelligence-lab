import re

import numpy as np

from app import rag


class FakeModel:
    max_seq_length = 64

    def __init__(self):
        self.calls = []

    def tokenizer(self, text, **kwargs):
        return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}

    def encode(self, windows, **kwargs):
        self.calls.extend(windows)
        return np.array([[len(w), 1.0] for w in windows], dtype=np.float32)


def test_windows_keep_tail_and_cache(monkeypatch, tmp_path):
    m = FakeModel()
    m.calls = []
    monkeypatch.setattr(rag, "model", lambda: m)
    monkeypatch.setenv("EMBEDDING_CACHE", str(tmp_path))
    text = " ".join(["mot"] * 110 + ["FIN_UNIQUE"])
    first = rag.embed([text])
    assert any("FIN_UNIQUE" in w for w in m.calls)
    assert all(w.startswith("passage: ") for w in m.calls)
    assert all(len(w.split()) <= m.max_seq_length for w in m.calls)
    np.testing.assert_allclose(np.linalg.norm(first[0]), 1, rtol=1e-6)
    calls = len(m.calls)
    second = rag.embed([text])
    np.testing.assert_allclose(first, second)
    assert len(m.calls) == calls
    rag.embed([text], query=True)
    assert any(w.startswith("query: ") for w in m.calls)


def test_custom_model_requires_pinned_revision(monkeypatch):
    import pytest

    monkeypatch.setenv("EMBEDDING_MODEL", "BAAI/bge-m3")
    monkeypatch.delenv("EMBEDDING_REVISION", raising=False)
    with pytest.raises(ValueError, match="EMBEDDING_REVISION"):
        rag.model_revision()
    monkeypatch.setenv("EMBEDDING_REVISION", "revision-verifiee")
    assert rag.model_revision() == "revision-verifiee"


def test_corrupted_cache_is_quarantined_and_recomputed(monkeypatch, tmp_path):
    model = FakeModel()
    monkeypatch.setattr(rag, "model", lambda: model)
    monkeypatch.setenv("EMBEDDING_CACHE", str(tmp_path))
    expected = rag.embed(["Passage source intact."])
    entry = next(tmp_path.glob("*.npy"))
    entry.write_bytes(b"")
    previous = len(model.calls)
    actual = rag.embed(["Passage source intact."])
    assert len(model.calls) > previous
    np.testing.assert_allclose(actual, expected)
    assert list(tmp_path.glob("*.corrupt-*"))


def test_nonfinite_cache_is_not_returned(monkeypatch, tmp_path):
    model = FakeModel()
    monkeypatch.setattr(rag, "model", lambda: model)
    monkeypatch.setenv("EMBEDDING_CACHE", str(tmp_path))
    rag.embed(["Texte juridique."])
    entry = next(tmp_path.glob("*.npy"))
    np.save(entry, np.array([float("nan"), 0.0], dtype=np.float32))
    assert np.isfinite(rag.embed(["Texte juridique."])).all()
