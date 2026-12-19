"""Générateur de test UNIQUEMENT : marque les données mockées, ne contacte jamais Gemini."""

import asyncio

from app.multiagent.schemas import CONTROLLERS, DraftContent, ReviewContent

_FAIL_ONCE = set()


async def software_test_model(agent, payload, model, timeout, max_tokens):
    await asyncio.sleep(0.15)
    if (
        "QA-RESUME" in payload["question"]
        and agent == CONTROLLERS[2]
        and payload["question"] not in _FAIL_ONCE
    ):
        _FAIL_ONCE.add(payload["question"])
        error = RuntimeError("synthetic-provider-once")
        error.code = 503
        error.status = "UNAVAILABLE"
        raise error
    if "QA-FAIL" in payload["question"]:
        error = RuntimeError("synthetic-provider-unavailable")
        error.code = 503
        error.status = "UNAVAILABLE"
        raise error
    if "QA-SLOW" in payload["question"]:
        await asyncio.sleep(30)
    source = payload["evidence"][0]
    quote = source["source_text"][:100]
    iteration = payload["iteration"]
    bad = iteration == 1
    if agent == "main_synthesis_agent":
        proof = {
            "source_id": source["source_id"],
            "quote": quote,
            "page": source["pdf_page_start"],
            "article_number": source.get("article_number"),
            "legal_reference": source.get("legal_text_reference"),
        }
        value = DraftContent(
            summary="TEST LOGICIEL SIMULÉ : analyse documentaire destinée exclusivement à vérifier le parcours de correction.",
            subquestions=[
                "Quelles dispositions documentaires examiner ?",
                "Quelles conditions doivent être vérifiées ?",
                "Quelles informations restent nécessaires ?",
            ],
            user_facts=["Scénario synthétique de test."],
            assumptions=["Aucune décision juridique réelle."],
            legal_claims=[
                {
                    "claim_id": "C1",
                    "text": "Extrait documentaire à examiner : " + quote,
                    "qualification": "limite",
                    "proofs": [] if bad else [proof],
                }
            ],
            options=[
                {
                    "option_id": "O1",
                    "title": "Vérification documentaire conditionnelle",
                    "conditions": ["Vérifier les faits réels avec un professionnel"],
                    "advantages": ["Préserver la traçabilité"],
                    "risks": ["Ce résultat est une simulation logicielle."],
                    "claim_ids": ["C1"],
                    "missing_information": ["Données réelles"],
                    "recommendation": "Ne pas utiliser comme avis juridique.",
                }
            ],
            risks=["Simulation uniquement"],
            missing_information=["Validation juridique humaine"],
            source_ids=[source["source_id"]],
            recommendation="Revoir les preuves et le contexte avant toute décision réelle.",
            addressed_subquestions=[1, 2, 3],
        )
    else:
        findings = []
        if bad and agent == CONTROLLERS[0]:
            findings = [
                {
                    "severity": "MAJEURE",
                    "verdict": "FAIL",
                    "description": "TEST SIMULÉ : la première version doit ajouter sa preuve littérale.",
                    "affected_claims": ["C1"],
                    "supporting_source_ids": [source["source_id"]],
                    "proposed_correction": "Ajouter la preuve conservée au cycle suivant.",
                    "requires_new_retrieval": False,
                }
            ]
        value = ReviewContent(
            verdict="FAIL" if findings else "PASS",
            findings=findings,
            citations_checked=[source["source_id"]],
            questions_covered=[1, 2, 3],
            claim_assessments=[
                {
                    "claim_id": "C1",
                    "verdict": "SUPPORTED",
                    "source_ids": [source["source_id"]],
                    "justification": "Contrôle sémantique SIMULÉ pour cette fixture de régression, sans certification de qualité.",
                }
            ],
            resolved_finding_ids=[
                f["finding_id"]
                for f in payload["prior_findings"]
                if f["agent_id"] == agent and not bad
            ],
        )
    return value, {
        "model": "mocked-software-test",
        "execution": "mocked_software_test",
        "total_tokens": None,
        "duration_ms": 150,
    }


def install():
    from app.multiagent import agents, api

    original = api.new_run

    def mocked_run(*args, **kwargs):
        value = original(*args, **kwargs)
        value["execution"] = "mocked_software_test"
        value["model"] = "mocked-software-test"
        return value

    api.new_run = mocked_run
    agents.call_model = software_test_model
