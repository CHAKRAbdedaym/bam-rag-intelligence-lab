"""Livraison scientifique sur fixtures explicites, jamais publiée comme benchmark réel."""

import json
from copy import deepcopy

import pytest
from scripts import write_scientific_results as delivery


def fixture_experiments():
    indexes = [
        {
            "collection": f"{method}_{mode}",
            "method": method,
            "mode": mode,
            "pages": 1268,
            "count": 1,
            "seconds": 2,
            "chunking_seconds": 3,
            "token_distribution": [100],
        }
        for method in ["fixed", "recursive", "semantic"]
        for mode in ["baseline", "contextualized"]
    ]
    rows = [
        {
            "question_id": "fixture",
            "method": index["method"],
            "mode": index["mode"],
            "precision_at_k": 0.2,
            "recall_at_k": 1.0,
            "mrr": 0.5,
            "ndcg": 0.5,
            "hit_rate": 1,
            "source_character_coverage": 1.0,
            "latency_ms": 10,
            "expanded_reference_coverage": 1.0,
            "baseline_context_coverage": 0.5,
            "expansion_ms": 2,
            "seed_context_tokens": 100,
            "expanded_context_tokens": 200,
        }
        for index in indexes
    ]
    vector = {
        "id": "fixture-vector",
        "indexes": indexes,
        "rows": rows,
        "top_k": 5,
        "dataset": [
            {"id": "fixture", "question": "Fixture de test uniquement", "question_type": "article"}
        ],
    }
    hierarchical = dict(deepcopy(vector), id="fixture-hierarchical", context_token_budget=2500)
    provenance = {
        "indexes": [
            dict(
                index,
                uncovered_alphanumeric_characters=0,
                hierarchy_and_context_checked=True,
                dense_float32_vector_bytes=3072,
                payload_json_utf8_bytes=1000,
            )
            for index in indexes
        ]
    }
    return vector, hierarchical, provenance


def test_delivery_uses_recorded_metrics_and_exports_in_temporary_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(delivery, "ROOT", tmp_path)
    (tmp_path / "docs").mkdir()
    (tmp_path / "experiments").mkdir()
    summary = delivery.write_results(*fixture_experiments())
    markdown = (tmp_path / "docs/SCIENTIFIC_RESULTS.md").read_text()
    assert "fixture-vector" in markdown and "fixture-hierarchical" in markdown
    assert "0.5000" in markdown and "aucune annotation humaine indépendante" in markdown
    assert summary["hierarchical"]["hierarchical_effects"][0]["coverage_difference"] == 0.5
    saved = json.loads((tmp_path / "experiments/full-benchmark-summary.json").read_text())
    assert saved["vector_benchmark_id"] == "fixture-vector"
    assert (tmp_path / "experiments/full-vector-report.pdf").read_bytes().startswith(b"%PDF")


def test_delivery_rejects_incomplete_corpus_before_writing(tmp_path, monkeypatch):
    monkeypatch.setattr(delivery, "ROOT", tmp_path)
    vector, hierarchical, provenance = fixture_experiments()
    vector["indexes"][0]["pages"] = 30
    with pytest.raises(AssertionError):
        delivery.write_results(vector, hierarchical, provenance)
    assert not list(tmp_path.iterdir())
