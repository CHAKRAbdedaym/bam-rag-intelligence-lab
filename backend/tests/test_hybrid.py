from types import SimpleNamespace

import pytest

from app import hybrid
from app.scientific_scores import question_scores, score


def hit(identity, start=0, end=100, article="6", document="d"):
    return {
        "id": identity,
        "document_id": document,
        "source_offsets": [{"page": 21, "start": start, "end": end}],
        "article_number": article,
        "legal_text_id": "loi40-17",
        "source_text": "Texte source",
        "contextualized_text": "Contexte : Texte source",
        "hierarchy_path": ["Loi 40-17", "Article 6"],
        "tokens": 100,
        "score": 0.9,
    }


def test_rrf_deduplicates_three_boundaries_and_preserves_provenance():
    rankings = {
        "fixed": [hit("a")],
        "recursive": [hit("b", 5, 105)],
        "semantic": [hit("c", 0, 110)],
    }
    result = hybrid.fuse(rankings)
    assert len(result) == 1
    assert result[0]["rrf_score"] == pytest.approx(3 / 61)
    assert len(result[0]["provenance"]) == 3
    assert result[0]["source_offsets"] == rankings["fixed"][0]["source_offsets"]
    assert result[0]["hierarchy_path"] == ["Loi 40-17", "Article 6"]
    assert result == hybrid.fuse(rankings)


def test_distinct_articles_documents_and_complementary_passages_not_merged():
    assert not hybrid.equivalent(hit("a"), hit("b", article="7"))
    assert not hybrid.equivalent(hit("a"), hit("b", document="other"))
    assert not hybrid.equivalent(hit("a"), hit("b", 90, 190))
    rankings = {m: [hit(m, article=str(i))] for i, m in enumerate(hybrid.METHODS)}
    assert len(hybrid.fuse(rankings)) == 3


def test_rrf_one_vote_per_method_and_budget():
    rankings = {
        "fixed": [hit("a"), hit("a2")],
        "recursive": [hit("b", 200, 300)],
        "semantic": [hit("c")],
    }
    result = hybrid.fuse(rankings, token_budget=150)
    assert len(result) == 1 and result[0]["rrf_score"] == pytest.approx(2 / 61)
    assert len(result[0]["provenance"]) == 3
    with pytest.raises(ValueError):
        hybrid.fuse({"fixed": []})


@pytest.mark.parametrize("mode", ["baseline", "contextualized"])
def test_hybrid_queries_all_three_collections_same_mode_one_embedding(monkeypatch, mode):
    from app import db, services

    indexes = [
        {
            "collection": m,
            "method": m,
            "mode": mode,
            "status": "ready",
            "document_id": "d",
            "model": "e5",
            "pages": 1268,
        }
        for m in hybrid.METHODS
    ]
    calls = []
    embeddings = []
    monkeypatch.setattr(db, "listing", lambda kind: indexes)
    monkeypatch.setattr(services, "active_indexes", lambda x: x)
    monkeypatch.setattr(
        services.rag,
        "embed",
        lambda *args: embeddings.append(args) or [SimpleNamespace(tolist=lambda: [1, 0])],
    )

    def search(q, m, mode, k, filters, **kwargs):
        calls.append((m, mode, kwargs["collection"], kwargs["query_vector"]))
        return {"hits": [hit(m)], "vector_search_ms": 1}

    monkeypatch.setattr(services, "search", search)
    result = hybrid.search("Question", mode)
    assert len(embeddings) == 1 and len(calls) == 3
    assert {x[1] for x in calls} == {mode}
    assert result["hits"][0]["rrf_score"] == pytest.approx(3 / 61)
    assert result["index"]["component_collections"] == dict(zip(hybrid.METHODS, hybrid.METHODS))
    monkeypatch.setattr(db, "listing", lambda kind: indexes[:2])
    with pytest.raises(ValueError, match="absent"):
        hybrid.search("Question", mode)


def test_incompatible_indexes_rejected():
    with pytest.raises(ValueError, match="incompatibles"):
        hybrid.compatible_indexes([{"document_id": "a"}, {"document_id": "b"}])


def test_score_exact_known_values_and_no_fake_score():
    assert score({"ndcg": 1, "recall_at_k": 0.5, "precision_at_k": 0.2, "mrr": 1}) == pytest.approx(
        69
    )
    assert score({"ndcg": 0, "recall_at_k": 0, "precision_at_k": 0, "mrr": 0}) == 0
    assert score({}) is None
    with pytest.raises(ValueError):
        score({"ndcg": 2, "recall_at_k": 1, "precision_at_k": 1, "mrr": 1})
    with pytest.raises(ValueError):
        score({}, {"ndcg": 1})


def test_individual_score_requires_exact_validated_question_and_k5(monkeypatch):
    from app import scientific_scores as sc

    question = {
        "id": "q",
        "question": "Question connue",
        "validated": True,
        "references": [{"document_id": "d", "page": 21, "start": 0, "end": 100}],
    }
    monkeypatch.setattr(sc.db, "listing", lambda kind: [question])
    monkeypatch.setattr(sc, "ranking", lambda: {"rows": []})
    results = {"hybrid": {"hits": [hit("a")], "index": {"document_id": "d"}}}
    matched = question_scores("Question connue", results, 5)["question"]["hybrid"]
    assert matched["score"] == pytest.approx(84)
    assert question_scores("Question libre", results, 5)["question"]["hybrid"]["score"] is None
    assert question_scores("Question connue", results, 3)["question"]["hybrid"]["score"] is not None


def test_scoreboard_reuses_only_compatible_source_dataset(monkeypatch):
    from copy import deepcopy

    from app import scientific_scores as sc

    idx = [
        {"method": m, "mode": mode, "collection": m + mode}
        for m in hybrid.METHODS
        for mode in ["baseline", "contextualized"]
    ]
    dataset = [{"id": "q", "references": [{"page": 21, "start": 0, "end": 100}]}]
    values = {"precision_at_k": 0.2, "recall_at_k": 1, "mrr": 1, "ndcg": 1, "latency_ms": 10}
    old = {
        "id": "old",
        "top_k": 5,
        "metric_version": "source-coverage-v3",
        "retrieval_type": "vector",
        "dataset": dataset,
        "rows": [
            dict(values, question_id="q", method=i["method"], mode=i["mode"], index=i) for i in idx
        ],
    }
    new = {
        "id": "new",
        "top_k": 5,
        "metric_version": "source-coverage-v3",
        "retrieval_type": "vector",
        "dataset": deepcopy(dataset),
        "rows": [
            dict(
                values,
                question_id="q",
                method="hybrid",
                mode=mode,
                index={
                    "component_collections": {m: m + mode for m in hybrid.METHODS},
                    "fusion_policy": hybrid.POLICY,
                },
            )
            for mode in ["baseline", "contextualized"]
        ],
    }
    monkeypatch.setattr(sc.services, "active_indexes", lambda v: v)
    monkeypatch.setattr(sc.db, "listing", lambda kind: idx if kind == "index" else [new, old])
    assert len(sc.ranking()["rows"]) == 8
    assert all(r["score"] == pytest.approx(84) for r in sc.ranking()["rows"])
    new["dataset"][0]["references"][0]["end"] = 99
    assert len(sc.ranking()["rows"]) == 6


def test_hybrid_hierarchical_benchmark_rejected_before_queue():
    from fastapi.testclient import TestClient

    from app.main import app

    response = TestClient(app).post(
        "/api/v1/benchmark-jobs", json={"methods": ["hybrid"], "retrieval_type": "hierarchical"}
    )
    assert response.status_code == 409
    assert "distincte" in response.json()["detail"]


def test_rrf_rank_weights_and_invalid_configuration():
    lists = {
        "fixed": [hit("a"), hit("b", 200, 300)],
        "recursive": [hit("c", 200, 300), hit("d")],
        "semantic": [],
    }
    result = hybrid.fuse(lists, weights={"fixed": 2, "recursive": 1, "semantic": 1})
    assert result[0]["rrf_score"] == pytest.approx(2 / 61 + 1 / 62)
    with pytest.raises(ValueError):
        hybrid.fuse(lists, top_k=0)


def test_dataset_fingerprint_includes_question_wording():
    from app.scientific_scores import fingerprint

    assert fingerprint([{"id": "q", "question": "Texte A", "references": []}]) != fingerprint(
        [{"id": "q", "question": "Texte B", "references": []}]
    )
