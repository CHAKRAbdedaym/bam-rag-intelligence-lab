import numpy as np
import pytest

from app import rag
from app.evaluation import metrics


class Tokenizer:
    def __call__(self, text, **kw):
        import re

        return {"offset_mapping": [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]}


class Model:
    tokenizer = Tokenizer()


@pytest.fixture(autouse=True)
def local(monkeypatch):
    monkeypatch.setattr(rag, "model", lambda: Model())
    monkeypatch.setattr(rag, "tokenizer", lambda: Model.tokenizer)
    monkeypatch.setattr(
        rag,
        "embed",
        lambda t: np.array([[1.0, 0.0] if i < 2 else [0.0, 1.0] for i, _ in enumerate(t)]),
    )


def test_fixed_offsets():
    t = " ".join(str(i) for i in range(30))
    spans = list(rag.FixedChunker(10, 2).spans(t))
    assert len(spans) == 4
    assert all(t[a:b] for a, b in spans)
    assert spans[-1][1] == len(t)


def test_recursive_boundaries():
    t = " ".join(["mot"] * 7) + "\n\n" + " ".join(["suite"] * 20)
    a = list(rag.FixedChunker(10, 2).spans(t))
    b = list(rag.RecursiveChunker(10, 2).spans(t))
    assert a != b
    assert b[-1][1] == len(t)


def test_semantic_completeness():
    t = "Une phrase. Une autre phrase. Un autre sujet."
    spans = list(rag.SemanticChunker(10, 2).spans(t))
    assert spans[0][0] == 0 and spans[-1][1] == len(t)


def test_context_immutable():
    c = rag.ContextEnricher().enrich(
        {"source_text": "Article 1. Obligation."},
        {"hierarchy_path": ["Loi 1"], "confidence": 0.8},
    )
    assert c["source_text"] == "Article 1. Obligation."
    assert c["contextualized_text"].startswith("Loi 1")


def test_hierarchy_unique_articles():
    nodes = rag.hierarchy(
        [
            {
                "page": 1,
                "text": "Loi 12 relative au crédit\nArticle 1 Test\nLoi 14 relative aux banques\nArticle 1 Test",
            }
        ],
        "doc",
    )
    articles = [n for n in nodes if n["type"] == "article"]
    assert len(articles) == 2 and articles[0]["id"] != articles[1]["id"]
    assert articles[0]["parent_id"] != articles[1]["parent_id"]


def test_metrics_known():
    r = [{"page": 1, "start": 10, "end": 20}]
    hits = [
        {"source_offsets": [{"page": 2, "start": 0, "end": 30}]},
        {"source_offsets": [{"page": 1, "start": 0, "end": 30}]},
    ]
    m = metrics(hits, r, 2)
    assert m["precision_at_k"] == 0.5 and m["recall_at_k"] == 1 and m["mrr"] == 0.5
    assert m["ndcg"] == pytest.approx(1 / np.log2(3))


def test_duplicate_not_rewarded():
    h = {"source_offsets": [{"page": 1, "start": 0, "end": 30}]}
    m = metrics([h, h], [{"page": 1, "start": 10, "end": 20}], 2)
    assert m["precision_at_k"] == 0.5 and m["recall_at_k"] == 1


@pytest.mark.parametrize("size,overlap", [(0, 0), (8, 8), (10, -1)])
def test_invalid(size, overlap):
    with pytest.raises(ValueError):
        rag.FixedChunker(size, overlap)


def test_pdf(tmp_path):
    import pymupdf as fitz

    p = tmp_path / "fixture.pdf"
    d = fitz.open()
    page = d.new_page()
    page.insert_text((40, 40), "Article 1. Texte de test.")
    d.new_page()
    d.save(p)
    pages = rag.extract(p)
    assert len(pages) == 2 and "Article 1" in pages[0]["text"] and pages[1]["empty"]


def test_chunk_provenance():
    pages = [
        {
            "page": 1,
            "text": "Loi 12 relative au crédit\nArticle 1 Test de texte suffisamment long pour créer des chunks vérifiables et traçables.",
        }
    ]
    nodes = rag.hierarchy(pages, "doc")
    chunks = rag.chunk_pages(pages, nodes, "fixed", "doc", 10, 2)
    for c in chunks:
        span = c["source_offsets"][0]
        assert pages[0]["text"][span["start"] : span["end"]] == c["source_text"]
        assert "legal_text_id" in c


def test_multipage_original_mapping():
    pages = [
        {"page": 1, "text": "Article 1 Test de texte\n"},
        {"page": 2, "text": "qui continue sur la page suivante."},
    ]
    chunks = rag.chunk_pages(pages, rag.hierarchy(pages, "doc"), "fixed", "doc", 50, 5)
    assert len(chunks) == 1 and chunks[0]["pdf_page_end"] == 2
    reconstructed = "".join(
        pages[s["page"] - 1]["text"][s["start"] : s["end"]] for s in chunks[0]["source_offsets"]
    )
    assert reconstructed == chunks[0]["source_text"]


def test_tiny_overlap_not_relevant():
    m = metrics(
        [{"source_offsets": [{"page": 1, "start": 0, "end": 11}]}],
        [{"page": 1, "start": 10, "end": 30}],
        1,
    )
    assert m["recall_at_k"] == 0 and m["ndcg"] == 0


def test_ndcg_bounded():
    refs = [{"page": 1, "start": 10 * i, "end": 10 * i + 10} for i in range(4)]
    hits = [{"source_offsets": [{"page": 1, "start": 0, "end": 40}]}] * 5
    assert 0 <= metrics(hits, refs, 5)["ndcg"] <= 1


def test_semantic_threshold_changes_boundaries():
    text = (
        " ".join(["texte"] * 12)
        + ". "
        + " ".join(["autre"] * 12)
        + ". "
        + " ".join(["fin"] * 12)
        + "."
    )
    joined = list(rag.SemanticChunker(100, 5, threshold=-1, min_tokens=8).spans(text))
    split = list(rag.SemanticChunker(100, 5, threshold=1, min_tokens=8).spans(text))
    assert len(split) > len(joined)


def test_superscript_not_article_number():
    page = {
        "page": 1,
        "text": "Article 7286\nObligation.",
        "article_labels": [{"raw": "Article 7286", "clean": "Article 7"}],
    }
    nodes = rag.hierarchy([page], "d")
    assert nodes[0]["article_number"] == "7"
    assert nodes[0]["detected_title"] == "Article 7286"


def test_section_preserves_legal_parent():
    pages = [
        {
            "page": 1,
            "text": "Loi 12 relative au crédit\nChapitre I\nSection première\nArticle 1 Test",
        }
    ]
    nodes = rag.hierarchy(pages, "d")
    chunks = rag.chunk_pages(pages, nodes, "fixed", "d", 50, 5)
    assert chunks[-1]["legal_text_id"] == nodes[0]["id"]


def test_public_inside_part_title_is_preserved():
    pages = [
        {"page": 1, "text": "8. SERVICES FOURNIS AU PUBLIC ET AUX TIERSPUBLIC\nArticle 1 Texte."}
    ]
    parts = [n for n in rag.hierarchy(pages, "d") if n["type"] == "partie"]
    assert parts[0]["title"] == "SERVICES FOURNIS AU PUBLIC ET AUX TIERS"


def test_body_decision_is_not_a_legal_text():
    pages = [
        {
            "page": 1,
            "text": "Dahir n°1-19-82 portant promulgation de la loi\n n°40-17 portant statut de Bank Al-Maghrib\nArticle 2 Capital\ndécision du conseil de la Banque, après avis du commissaire du gouvernement,\nArticle 6 Stabilité des prix.",
        }
    ]
    nodes = rag.hierarchy(pages, "d")
    assert not any(n["type"] == "décision" for n in nodes)
    chunks = rag.chunk_pages(pages, nodes, "fixed", "d", 50, 5)
    assert chunks[-1]["legal_text_type"] == "loi"
    assert chunks[-1]["legal_text_reference"] == "40-17"


def test_context_expansion_respects_budget_and_seed_order(monkeypatch):
    from types import SimpleNamespace

    from app import services

    seed = {
        "id": "a",
        "tokens": 20,
        "source_text": "Texte A",
        "chunk_position": 1,
        "source_offsets": [{"page": 1, "start": 0, "end": 20}],
    }
    neighbors = [
        SimpleNamespace(payload=seed),
        SimpleNamespace(
            payload={
                "id": "b",
                "tokens": 10,
                "source_text": "Texte B",
                "chunk_position": 2,
                "source_offsets": [{"page": 1, "start": 20, "end": 30}],
            }
        ),
    ]
    monkeypatch.setattr(
        services, "qdrant", lambda: SimpleNamespace(scroll=lambda *a, **kw: (neighbors, None))
    )
    result = {"hits": [seed], "index": {"collection": "test"}}
    expanded = services.expand_context(result, 35)
    assert expanded["tokens"] == 30 and [h["id"] for h in expanded["hits"]] == ["a", "b"]
    assert result["hits"] == [seed] and expanded["seed_hits"] == [seed]


def test_precision_and_novelty_are_distinct():
    hits = [
        {"source_offsets": [{"page": 1, "start": 0, "end": 40}]},
        {"source_offsets": [{"page": 1, "start": 5, "end": 45}]},
    ]
    result = metrics(hits, [{"page": 1, "start": 10, "end": 20}], 2)
    assert result["precision_at_k"] == 1
    assert result["novelty_precision_at_k"] == 0.5
    assert result["recall_at_k"] == 1 and result["ndcg"] == 1


def test_active_indexes_keep_complete_cohort_until_all_six_are_ready():
    from app.services import active_indexes

    def cohort(pages):
        return [
            {
                "method": m,
                "mode": c,
                "pages": pages,
                "status": "ready",
                "collection": m + c + str(pages),
            }
            for m in ["fixed", "recursive", "semantic"]
            for c in ["baseline", "contextualized"]
        ]

    old = cohort(30)
    new = cohort(1268)
    assert {i["pages"] for i in active_indexes(new[:1] + old)} == {30}
    assert {i["pages"] for i in active_indexes(new + old)} == {1268}


@pytest.mark.parametrize("method", ["fixed", "recursive", "semantic"])
def test_fragment_offsets_stay_in_original_page(method):
    original = "Avant la sélection. Une obligation juridique demeure intacte. Après la sélection."
    start, end = original.index("Une obligation"), original.index(" Après")
    fragments = [{"page": 21, "text": original[start:end], "source_start": start}]
    chunks = rag.chunk_pages(fragments, [], method, "document", size=10, overlap=2)
    assert chunks
    for chunk in chunks:
        assert all(start <= span["start"] < span["end"] <= end for span in chunk["source_offsets"])
        assert (
            "".join(original[s["start"] : s["end"]] for s in chunk["source_offsets"])
            == chunk["source_text"]
        )


def test_source_coverage_union_deduplicates_overlap_and_rejects_other_document():
    hits = [
        {"document_id": "d", "source_offsets": [{"page": 1, "start": 0, "end": 6}]},
        {"document_id": "d", "source_offsets": [{"page": 1, "start": 4, "end": 8}]},
        {"document_id": "wrong", "source_offsets": [{"page": 1, "start": 0, "end": 10}]},
    ]
    result = metrics(hits, [{"document_id": "d", "page": 1, "start": 0, "end": 10}], 3)
    assert result["source_character_coverage"] == 0.8
    assert result["precision_at_k"] == 1 / 3
    assert result["recall_at_k"] == 1


def test_comparison_common_pages_do_not_imply_common_passages():
    from app.services import analyze_comparison

    results = {
        m: {"hits": [{"tokens": 2, "source_offsets": [{"page": 1, "start": a, "end": b}]}]}
        for m, a, b in [("fixed", 0, 10), ("recursive", 5, 15), ("semantic", 8, 12)]
    }
    result = analyze_comparison(results)
    assert result["common_pages"] == [1]
    assert result["common_source_characters"] == 2
    assert result["exclusive_source_characters"] == {"fixed": 5, "recursive": 3, "semantic": 0}


def test_chunking_never_loads_model_weights(monkeypatch):
    def forbidden():
        raise AssertionError("Poids du modèle chargés inutilement")

    monkeypatch.setattr(rag, "model", forbidden)
    assert list(rag.FixedChunker(10, 2).spans("Un passage juridique à découper."))
    assert list(rag.RecursiveChunker(10, 2).spans("Un passage juridique à découper."))
