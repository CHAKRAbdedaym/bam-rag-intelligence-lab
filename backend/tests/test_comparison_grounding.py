import json
import math
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import db, main, services
from app.grounding import citation_ids, prepare_context, quality_checks
from app.scientific_scores import question_metrics, question_scores


def hit(
    identity="chunk", text="La Banque maintient la stabilité des prix.", start=0, end=100, **extra
):
    return dict(
        id=identity,
        document_id="doc",
        source_text=text,
        pdf_page_start=21,
        pdf_page_end=22,
        source_offsets=[{"page": 21, "start": start, "end": end}],
        tokens=100,
        legal_text_reference="40-17",
        article_number="6",
        part_title="Statut",
        section_title="Missions",
        hierarchy_path=["Statut", "Article 6"],
        score=0.8,
        **extra,
    )


REF = {"document_id": "doc", "page": 21, "start": 0, "end": 100}


@pytest.mark.parametrize("rank,k", [(1, 2), (2, 2), (1, 5), (2, 5)])
def test_known_numeric_case(rank, k):
    hits = [hit(str(i), start=200, end=300) for i in range(rank - 1)] + [hit()]
    values = question_metrics(hits, [REF], k)
    assert values["precision_at_k"] == 1 / k and values["recall_at_k"] == 1
    assert values["mrr"] == 1 / rank and values["first_relevant_rank"] == rank
    expected_ndcg = 1 / math.log2(rank + 1)
    expected_score = 100 * (0.35 * expected_ndcg + 0.30 + 0.20 / k + 0.15 / rank)
    from app.scientific_scores import score

    assert score(values) == pytest.approx(expected_score)
    if k == 2 and rank == 2:
        assert expected_score == pytest.approx(69.582541375, abs=1e-8)


def test_multiple_refs_and_overlapping_hits_never_double_count():
    values = question_metrics([hit(), hit("copy", end=101)], [REF, dict(REF)], 2)
    assert values["precision_at_k"] == 0.5 and values["recall_at_k"] == 1
    assert (
        question_metrics(
            [hit(), hit("other", start=200, end=300)], [REF, dict(REF, start=200, end=300)], 2
        )["recall_at_k"]
        == 1
    )
    assert question_metrics([hit(start=200, end=300)], [REF], 2)["first_relevant_rank"] is None


def scored(monkeypatch, rankings, question="Connue", k=2):
    import app.scientific_scores as sc

    q = {
        "id": "q",
        "question": "Connue",
        "validated": True,
        "references": [REF],
        "validation_method": "Revue agent",
    }
    monkeypatch.setattr(db, "listing", lambda kind: [q] if kind == "question" else [])
    monkeypatch.setattr(sc, "reference_details", lambda *args: [dict(REF, text="Source vérifiée")])
    monkeypatch.setattr(
        sc,
        "ranking",
        lambda: {"rows": [{"method": "hybrid", "mode": "baseline", "score": 57}], "top_k": 5},
    )
    return question_scores(
        question,
        {
            m: {"hits": h, "index": {"document_id": "doc"}, "latency_ms": n + 1}
            for n, (m, h) in enumerate(rankings.items())
        },
        k,
    )


def test_tie_unique_winner_no_truth_and_historical_other_k(monkeypatch):
    rankings = {
        "fixed": [hit(start=200, end=300)],
        "semantic": [hit("x", start=200, end=300), hit()],
        "hybrid": [hit("y", start=200, end=300), hit()],
    }
    result = scored(monkeypatch, rankings)
    assert result["leaders"] == ["hybrid", "semantic"]
    assert "Égalité" in result["conclusion"]
    assert (
        result["historical"]["rows"]
        and "K=2" in result["historical_difference"]
        and "K=5" in result["historical_difference"]
    )
    rankings["fixed"] = [hit()]
    assert scored(monkeypatch, rankings)["leaders"] == ["fixed"]
    unknown = scored(monkeypatch, rankings, question="Libre")
    assert unknown["leaders"] == [] and all(
        v["score"] is None for v in unknown["question"].values()
    )
    assert "Impossible" in unknown["conclusion"]
    assert not scored(monkeypatch, {"fixed": []})["leaders"]


def test_variant_requires_explicit_reference_confirmation(monkeypatch):
    import app.scientific_scores as sc

    scored(monkeypatch, {"fixed": [hit()]})
    results = {"fixed": {"hits": [hit()], "index": {"document_id": "doc"}, "latency_ms": 1}}
    with pytest.raises(ValueError, match="Confirmez"):
        sc.question_scores("Variante", results, 2, reference_question_id="q")
    assert sc.question_scores(
        "Variante", results, 2, reference_question_id="q", reference_confirmed=True
    )["leaders"] == ["fixed"]


def test_context_structured_original_unchanged_and_budgeted():
    h = hit()
    original = h["source_text"]
    context, used, tokens = prepare_context([h])
    assert original == h["source_text"] and json.dumps(original, ensure_ascii=False) in context
    for value in [
        "40-17",
        "Article 6",
        "page_pdf_debut",
        "page_pdf_fin",
        "Missions",
        "Métadonnées documentaires",
    ]:
        assert value in context
    assert used == [h] and tokens <= 4000
    assert len(prepare_context([h, hit("second")], tokens)[1]) == 1


def test_citations_grouped_and_budget_excluded_source_flagged():
    assert citation_ids("Texte [S1, S3] puis [SOURCE_2].") == [1, 2, 3]
    quality = quality_checks("La limite est 99 % [S1, S3].", [hit()])
    assert quality["invalid_citations"] == [3] and not quality["citations_valid"]
    assert quality["claims"][0]["numeric_tokens_not_found"] == ["99"]
    assert quality_checks("Les sources ne permettent pas de déterminer cette information.", [])[
        "declared_abstention"
    ]


@pytest.mark.parametrize("method", ["fixed", "recursive", "semantic", "hybrid"])
@pytest.mark.parametrize("mode", ["baseline", "contextualized"])
def test_each_pipeline_sends_only_its_selected_chunks_to_sdk(monkeypatch, method, mode):
    from google import genai

    captured = []
    saved = {}
    selected = hit(
        method + "-" + mode,
        text=f"SOURCE PROPRE {method} {mode} : la Banque maintient la stabilité des prix.",
    )
    if method == "hybrid":
        selected.update(
            score_type="rrf",
            provenance=[{"method": m, "chunk_id": m} for m in ["fixed", "recursive", "semantic"]],
        )

    expected_method, expected_mode = method, mode

    def retrieve(question, method, mode, top_k, filters=None):
        m, md = method, mode
        assert md == expected_mode
        return {
            "hits": [
                selected if m == expected_method else hit(m + "-other", text="SOURCE AUTRE " + m)
            ],
            "latency_ms": 1,
            "index": {"method": m, "mode": md, "document_id": "doc", "pages": 1268, "model": "e5"},
        }

    class Models:
        def generate_content_stream(self, **kw):
            captured.append(kw)
            return iter(
                [
                    SimpleNamespace(
                        text="Réponse simulée : la Banque maintient la stabilité des prix [S1]."
                    )
                ]
            )

    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-only")
    monkeypatch.setattr(
        genai, "Client", lambda **kw: SimpleNamespace(models=Models(), close=lambda: None)
    )
    monkeypatch.setattr(services, "search", retrieve)
    monkeypatch.setattr(
        db, "get", lambda _: saved.get("conversation", {"method": method, "messages": []})
    )
    monkeypatch.setattr(db, "save", lambda identity, kind, data: saved.update({kind: data}))
    main.app.dependency_overrides[main.conversation_guard] = lambda: None
    try:
        response = TestClient(main.app).post(
            "/api/v1/conversations/test/messages",
            json={"question": "Question", "method": method, "mode": mode},
        )
    finally:
        main.app.dependency_overrides.clear()
    events = [json.loads(x) for x in response.text.splitlines()]
    assert events[-1]["done"] and not events[-1]["invalid_citations"]
    assert (
        selected["source_text"] in captured[0]["contents"]
        and "SOURCE AUTRE" not in captured[0]["contents"]
    )
    assert captured[0]["config"].system_instruction.startswith("Tu es un assistant documentaire")
    assert events[0]["sources"]["source_map"]["S1"]["chunk_id"] == selected["id"]
    assert (
        saved["conversation"]["messages"][-1]["sources"]["generation_hits"][0]["id"]
        == selected["id"]
    )
    assert saved["conversation"]["messages"][-1]["answer_quality"]["citations_valid"]


def test_comparison_four_disjoint_contexts_missing_key_keeps_retrieval(monkeypatch):
    from google import genai

    captured = []

    def retrieve(q, m, mode, k, filters):
        return {
            "hits": [hit(m, text="SOURCE-" + m)],
            "latency_ms": 1,
            "index": {"document_id": "doc", "pages": 1268, "model": "e5"},
        }

    monkeypatch.setattr(services, "search", retrieve)
    monkeypatch.setattr(db, "listing", lambda kind: [])
    monkeypatch.setattr(db, "save", lambda *a: None)
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-only")

    def generate(**kw):
        captured.append(kw["contents"])
        return iter([SimpleNamespace(text="Réponse simulée [S1].")])

    monkeypatch.setattr(
        genai,
        "Client",
        lambda **kw: SimpleNamespace(
            models=SimpleNamespace(generate_content_stream=generate), close=lambda: None
        ),
    )
    client = TestClient(main.app)
    assert (
        client.post(
            "/api/v1/comparisons", json={"question": "Question", "generate": True}
        ).status_code
        == 200
    )
    for text, method in zip(captured, ["fixed", "recursive", "semantic", "hybrid"]):
        assert "SOURCE-" + method in text
        assert all(
            "SOURCE-" + other not in text
            for other in ["fixed", "recursive", "semantic", "hybrid"]
            if other != method
        )
    monkeypatch.delenv("GEMINI_API_KEY")
    result = client.post(
        "/api/v1/comparisons", json={"question": "Question", "generate": True}
    ).json()
    assert len(result["results"]) == 4 and all(
        r["hits"] and r["generation_failure"]["error_code"] == "GEMINI_KEY_MISSING"
        for r in result["results"].values()
    )


def test_chat_missing_key_returns_sources_without_persisting_fake_answer(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(db, "get", lambda _: {"method": "fixed", "messages": []})
    monkeypatch.setattr(main, "search", lambda q: {"hits": [hit()], "latency_ms": 1})
    monkeypatch.setattr(
        db, "save", lambda *a: pytest.fail("Aucun faux échange ne doit être enregistré")
    )
    main.app.dependency_overrides[main.conversation_guard] = lambda: None
    try:
        r = TestClient(main.app).post(
            "/api/v1/conversations/test/messages", json={"question": "Question"}
        )
    finally:
        main.app.dependency_overrides.clear()
    events = [json.loads(x) for x in r.text.splitlines()]
    assert events[0]["sources"]["hits"] and events[-1]["error_code"] == "GEMINI_KEY_MISSING"


@pytest.mark.parametrize("kind", ["absent", "voisin", "lois_distinctes", "contradiction"])
def test_mocked_insufficient_or_ambiguous_sources_remain_prudent(monkeypatch, kind):
    from google import genai

    texts = {
        "absent": "Le siège est à Rabat.",
        "voisin": "La Banque publie des statistiques.",
        "lois_distinctes": "Cette loi encadre les services de paiement.",
        "contradiction": "Le seuil est de 5 %.",
    }
    sources = [hit(text=texts[kind])]
    if kind in ["lois_distinctes", "contradiction"]:
        other = hit(
            "other",
            text="Le seuil est de 10 %."
            if kind == "contradiction"
            else "Cette autre loi encadre les établissements de crédit.",
        )
        other["legal_text_reference"] = "51-20"
        sources.append(other)
    captured = {}

    def generate(**kw):
        captured.update(kw)
        return iter(
            [
                SimpleNamespace(
                    text="Les sources récupérées ne permettent pas de déterminer une réponse unique à cette question."
                )
            ]
        )

    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-only")
    monkeypatch.setattr(
        genai,
        "Client",
        lambda **kw: SimpleNamespace(
            models=SimpleNamespace(generate_content_stream=generate), close=lambda: None
        ),
    )
    result = services.answer("Quel est l’objectif principal de Bank Al-Maghrib ?", sources)
    assert result["answer_quality"]["declared_abstention"]
    assert all(h["source_text"] in captured["contents"] for h in sources)
    assert "contradictoires" in captured["config"].system_instruction
    if len(sources) == 2:
        assert "40-17" in captured["contents"] and "51-20" in captured["contents"]
        assert result["source_map"]["S1"]["chunk_id"] != result["source_map"]["S2"]["chunk_id"]


def test_answer_cannot_validate_a_retrieved_but_not_transmitted_source(monkeypatch):
    first = hit("used")
    first["tokens"] = 3999
    excluded = hit("excluded")
    monkeypatch.setattr(
        services, "generate", lambda *args: iter([SimpleNamespace(text="Information [S2].")])
    )
    result = services.answer("Question", [first, excluded])
    assert result["sources_used"] == ["used"] and result["invalid_citations"] == [2]
    assert len(result["generation_hits"]) == 1


def test_followup_uses_prior_user_question_never_prior_answer(monkeypatch):
    from google import genai

    conv = {
        "method": "fixed",
        "messages": [
            {"role": "user", "text": "QUESTION PRECEDENTE UTILISATEUR"},
            {"role": "assistant", "text": "FAUSSE OBLIGATION DE REPONSE PRECEDENTE 999"},
        ],
    }
    captured = []
    monkeypatch.setattr(db, "get", lambda _: conv)
    monkeypatch.setattr(db, "save", lambda *args: None)
    monkeypatch.setattr(main, "search", lambda q: {"hits": [hit()], "latency_ms": 1})
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-only")

    def generate(**kw):
        captured.append(kw["contents"])
        return iter([SimpleNamespace(text="Réponse simulée sourcée [S1].")])

    monkeypatch.setattr(
        genai,
        "Client",
        lambda **kw: SimpleNamespace(
            models=SimpleNamespace(generate_content_stream=generate), close=lambda: None
        ),
    )
    main.app.dependency_overrides[main.conversation_guard] = lambda: None
    try:
        r = TestClient(main.app).post(
            "/api/v1/conversations/test/messages", json={"question": "Et pour cette mission ?"}
        )
    finally:
        main.app.dependency_overrides.clear()
    assert json.loads(r.text.splitlines()[-1])["done"]
    assert "QUESTION PRECEDENTE UTILISATEUR" in captured[0]
    assert "FAUSSE OBLIGATION" not in captured[0]


def test_comparison_exports_match_individual_scores(monkeypatch):
    import csv
    import io

    import app.scientific_scores as sc

    saved = {}
    q = {
        "id": "q",
        "question": "Connue",
        "validated": True,
        "references": [REF],
        "validation_method": "Fixture synthétique",
    }
    monkeypatch.setattr(db, "listing", lambda kind: [q] if kind == "question" else [])
    monkeypatch.setattr(
        sc,
        "reference_details",
        lambda *a: [
            dict(REF, text="Passage attendu", legal_text_reference="40-17", article_number="6")
        ],
    )
    monkeypatch.setattr(sc, "ranking", lambda: {"rows": [], "top_k": 5})
    monkeypatch.setattr(
        services,
        "search",
        lambda q, m, mode, k, filters: {
            "hits": [hit("absent", start=200, end=300), hit("correct")],
            "latency_ms": 1,
            "index": {"document_id": "doc", "pages": 1268, "model": "e5"},
        },
    )
    monkeypatch.setattr(db, "save", lambda identity, kind, data: saved.update({identity: data}))
    monkeypatch.setattr(db, "get", lambda identity: saved.get(identity))
    client = TestClient(main.app)
    result = client.post("/api/v1/comparisons", json={"question": "Connue", "top_k": 2}).json()
    identity = result["id"]
    expected = result["scientific_scores"]["question"]["fixed"]["score"]
    rows = list(
        csv.DictReader(io.StringIO(client.get("/api/v1/exports/" + identity + "?format=csv").text))
    )
    assert len(rows) == 4 and all(
        float(r["scientific_score"]) == pytest.approx(expected) for r in rows
    )
    assert all(
        r["first_relevant_rank"] == "2" and json.loads(r["metrics"])["mrr"] == 0.5 for r in rows
    )
    exported = client.get("/api/v1/exports/" + identity + "?format=json").json()
    assert exported["scientific_scores"] == result["scientific_scores"]
    html = client.get("/api/v1/exports/" + identity + "?format=html").text
    assert "quatre stratégies" in html and f"{expected:.4f}" in html and "K=2" in html


def test_quota_failure_not_repeated_for_the_other_three_methods(monkeypatch):
    from google.genai.errors import ClientError

    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-only")
    monkeypatch.setattr(db, "listing", lambda *a: [])
    monkeypatch.setattr(db, "save", lambda *a: None)
    monkeypatch.setattr(
        services,
        "search",
        lambda q, m, mode, k, filters: {
            "hits": [hit(m)],
            "latency_ms": 1,
            "index": {"document_id": "doc", "pages": 1268, "model": "e5"},
        },
    )
    calls = []

    def fail(*args):
        calls.append(True)
        raise ClientError(
            429,
            {
                "error": {
                    "code": 429,
                    "status": "RESOURCE_EXHAUSTED",
                    "message": "Synthetic quota error",
                }
            },
        )

    monkeypatch.setattr(services, "answer", fail)
    result = (
        TestClient(main.app)
        .post("/api/v1/comparisons", json={"question": "Question", "generate": True})
        .json()
    )
    assert len(calls) == 1
    assert all(
        r["hits"] and r["generation_failure"]["error_code"] == "GEMINI_QUOTA_EXHAUSTED"
        for r in result["results"].values()
    )


def setup_reference_reuse(monkeypatch, previous=None, questions=None):
    import app.scientific_scores as sc

    q = {"id": "q", "question": "Question annotée", "validated": True, "references": [REF]}
    collections = {
        "question": questions if questions is not None else [q],
        "comparison": previous or [],
    }
    monkeypatch.setattr(db, "listing", lambda kind: collections.get(kind, []))
    monkeypatch.setattr(sc, "reference_details", lambda *args: [dict(REF, text="Passage")])
    monkeypatch.setattr(sc, "ranking", lambda: {"rows": [], "top_k": 5})
    return {"hybrid": {"hits": [hit()], "index": {"document_id": "doc"}, "latency_ms": 1}}


def confirmed_comparison(identity="q", confirmed=True):
    return {
        "question": "Même formulation",
        "configuration": {"reference_question_id": identity, "reference_confirmed": confirmed},
        "scientific_scores": {
            "reference_question_id": identity,
            "question": {"hybrid": {"metrics": {"mrr": 1}}},
        },
    }


def test_repeated_confirmed_formulation_keeps_reference(monkeypatch):
    results = setup_reference_reuse(monkeypatch, [confirmed_comparison()])
    result = question_scores("  même formulation  ", results, 5)
    assert result["reference_question_id"] == "q"
    assert result["question"]["hybrid"]["score"] == pytest.approx(84)
    assert "déjà explicitement confirmée" in result["reference_association"]


@pytest.mark.parametrize("confirmed", [False, None])
def test_unconfirmed_formulation_never_reuses_reference(monkeypatch, confirmed):
    results = setup_reference_reuse(monkeypatch, [confirmed_comparison(confirmed=confirmed)])
    assert question_scores("Même formulation", results, 5)["question"]["hybrid"]["score"] is None


def test_alias_requires_same_question_and_successful_evaluation(monkeypatch):
    prior = confirmed_comparison()
    prior["scientific_scores"]["question"]["hybrid"]["metrics"] = None
    results = setup_reference_reuse(monkeypatch, [prior])
    assert question_scores("Même formulation", results, 5)["reference_question_id"] is None
    prior["scientific_scores"]["question"]["hybrid"]["metrics"] = {"mrr": 1}
    assert question_scores("Autre formulation", results, 5)["reference_question_id"] is None


def test_conflicting_confirmed_associations_require_explicit_selection(monkeypatch):
    questions = [
        {"id": i, "question": "Annotée " + i, "validated": True, "references": [REF]}
        for i in ["q", "other"]
    ]
    results = setup_reference_reuse(
        monkeypatch, [confirmed_comparison(), confirmed_comparison("other")], questions
    )
    assert question_scores("Même formulation", results, 5)["reference_question_id"] is None


def test_legacy_duplicate_cannot_mask_valid_document_reference(monkeypatch):
    questions = [
        {
            "id": "legacy",
            "question": "Question annotée",
            "validated": True,
            "references": [{"page": 21, "start": 0, "end": 100}],
        },
        {"id": "q", "question": "Question annotée", "validated": True, "references": [REF]},
    ]
    results = setup_reference_reuse(monkeypatch, questions=questions)
    assert question_scores("Question annotée", results, 5)["reference_question_id"] == "q"
    with pytest.raises(ValueError, match="n’est pas reliée"):
        question_scores("Question annotée", results, 5, reference_question_id="legacy")
