from app.reporting import report, summarize


def test_summary_computes_and_isolates_variables():
    rows = [
        {
            "method": m,
            "mode": c,
            "question_id": str(q),
            "precision_at_k": 0.2,
            "recall_at_k": 0.5,
            "mrr": v,
            "ndcg": 0.3,
            "hit_rate": 1,
            "latency_ms": 10,
        }
        for m, v in [("fixed", 1.0), ("recursive", 0.5)]
        for c in ["baseline", "contextualized"]
        for q in range(3)
    ]
    s = summarize({"rows": rows})
    assert len(s["averages"]) == 4
    for p in s["paired_comparisons"]:
        assert p["a"][0] == p["b"][0] or p["a"][1] == p["b"][1]
    assert "non concluant" in s["conclusion"]


def test_report_escapes_source_content():
    result = report({"rows": [], "dataset": [{"question": "<script>alert(1)</script>"}]})
    assert "<script>" not in result and "&lt;script&gt;" in result


def test_comparison_report_has_real_measures_without_fake_metrics():
    from app.reporting import comparison_report

    text = comparison_report(
        {
            "question": "Question",
            "results": {"fixed": {"hits": [], "latency_ms": 12.5}},
            "conclusion": "Non concluant",
        }
    )
    assert "12.5 ms" in text and "Génération non demandée" in text
    assert "Précision@K" not in text


def test_pdf_report_contains_measured_values():
    import pymupdf

    from app.reporting import pdf_report

    data = {
        "top_k": 5,
        "metric_version": "source-coverage-v3",
        "dataset": [],
        "indexes": [],
        "rows": [
            {
                "method": "fixed",
                "mode": "baseline",
                "question_id": "q",
                "precision_at_k": 0.2,
                "recall_at_k": 1.0,
                "mrr": 0.75,
                "ndcg": 0.6,
                "hit_rate": 1,
                "latency_ms": 12.0,
            }
        ],
    }
    content = pdf_report(data)
    assert content.startswith(b"%PDF-")
    with pymupdf.open(stream=content, filetype="pdf") as document:
        assert len(document) >= 1
        text = "".join(page.get_text() for page in document)
        assert "0.75" in text and "source-coverage-v3" in text
        assert "BAM RAG" in text


def test_observed_leaders_preserve_ties_and_isolate_modes_and_types():
    data = {
        "dataset": [
            {"id": "a", "question_type": "article"},
            {"id": "b", "question_type": "multi_passage"},
        ],
        "rows": [
            {
                "method": method,
                "mode": mode,
                "question_id": question,
                "mrr": score,
                "latency_ms": latency,
            }
            for method, mode, scores, latency in [
                ("fixed", "baseline", [1, 0], 20),
                ("recursive", "baseline", [0, 1], 10),
                ("fixed", "contextualized", [1, 1], 30),
            ]
            for question, score in zip(["a", "b"], scores)
        ],
    }
    summary = summarize(data)
    leader = next(
        r for r in summary["observed_leaders"] if r["mode"] == "baseline" and r["metric"] == "mrr"
    )
    assert set(leader["methods"]) == {"fixed", "recursive"}
    assert leader["value"] == 0.5
    latency = next(
        r
        for r in summary["observed_leaders"]
        if r["mode"] == "baseline" and r["metric"] == "latency_ms"
    )
    assert latency["methods"] == ["recursive"]
    article = next(
        r
        for r in summary["by_question_type"]
        if r["question_type"] == "article" and r["method"] == "fixed" and r["mode"] == "baseline"
    )
    assert article["mrr"] == 1 and article["questions"] == 1
    assert "non concluant" in summary["conclusion"]


def test_hierarchy_summary_does_not_invent_missing_historical_measurements():
    data = {
        "rows": [
            {
                "question_id": "a",
                "method": "fixed",
                "mode": "baseline",
                "mrr": 1,
                "expanded_reference_coverage": 1,
                "baseline_context_coverage": 0.5,
            },
            {
                "question_id": "b",
                "method": "fixed",
                "mode": "baseline",
                "mrr": 0,
                "expanded_reference_coverage": 0.5,
                "baseline_context_coverage": 0.5,
            },
        ]
    }
    measured = summarize(data)["hierarchical_effects"][0]
    assert measured["coverage_difference"] == 0.25
    assert "expansion_ms" not in measured and "expanded_context_tokens" not in measured
    html = report(data)
    assert "Non mesuré" in html
    assert "Couverture des caractères source" in html


def test_pdf_keeps_all_metric_columns_inside_printable_page():
    import re
    import unicodedata

    import pymupdf

    from app.reporting import METRICS, pdf_report

    data = {
        "rows": [
            {
                "method": method,
                "mode": "baseline",
                "question_id": "q",
                **{key: (i + 1) / 10 for i, key in enumerate(METRICS)},
            }
            for method in ["fixed", "recursive", "semantic"]
        ]
    }
    with pymupdf.open(stream=pdf_report(data), filetype="pdf") as document:
        text = re.sub(
            r"\s+", " ", unicodedata.normalize("NFKC", " ".join(p.get_text() for p in document))
        )
        for label in METRICS.values():
            assert label in text
        assert "Couverture des caractères source" in text and "Latence (ms)" in text
        assert "Effet de la récupération hiérarchique" in text


def test_index_report_summarizes_sizes_without_mutating_saved_configuration():
    from app.reporting import index_summary

    index = {"collection": "version-pinned", "dimension": 768, "token_distribution": [10, 30, 20]}
    result = index_summary(index)
    assert result["collection"] == "version-pinned" and result["dimension"] == 768
    assert result["token_statistics"]["median"] == 20
    assert result["token_statistics"]["count"] == 3
    assert result["token_statistics"]["min"] == 10 and result["token_statistics"]["max"] == 30
    assert index["token_distribution"] == [10, 30, 20]
    assert "token_distribution" not in result
