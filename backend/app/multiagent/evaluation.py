"""Expérience appariée indépendante, annotations sources et juge automatisé explicitement signalés."""

import asyncio
import csv
import hashlib
import html
import io
import json
import statistics
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from rq import Queue

from .. import db, services
from ..gemini_errors import generation_failure
from . import agents, store, tools
from .engine import Orchestrator, deterministic_checks, new_run, redis
from .reports import document, make_pdf
from .schemas import EvaluationRequest, RunRequest, now

router = APIRouter(prefix="/api/v1/multiagent", tags=["Évaluation multi-agents"])
WEIGHTS = {
    "issue_coverage": 30,
    "option_exploration": 25,
    "legal_grounding": 20,
    "consistency": 15,
    "synthesis_quality": 10,
}


def dataset():
    return json.loads(Path(__file__).with_name("dataset.json").read_text())


def score_evaluation(judgment, case, run, weights=None):
    """Le juge estime la résolution ; preuves et options sont contrôlées avant tout crédit."""
    from .schemas import AgentDraft

    weights = weights or WEIGHTS
    draft = AgentDraft.model_validate(run["drafts"][-1])
    checks = deterministic_checks(draft, run["evidence"], draft.iteration)
    claims = {c.claim_id: c for c in draft.legal_claims}
    evidence = {e["source_id"]: e for e in run["evidence"]}
    issues = {i["issue_id"]: i for i in case["expected_issues"]}
    seen = set()
    covered = []
    for assessment in judgment.issues:
        if assessment.issue_id in seen or assessment.issue_id not in issues:
            raise ValueError("Critère d’évaluation inconnu ou dupliqué.")
        seen.add(assessment.issue_id)
        if (
            not assessment.resolved
            or not assessment.claim_ids
            or not set(assessment.claim_ids) <= set(claims)
        ):
            continue
        refs = issues[assessment.issue_id]["references"]
        supported = any(
            r["document_id"] == evidence[p.source_id]["document_id"]
            and r["page"] == span["page"]
            and max(0, min(r["end"], span["end"]) - max(r["start"], span["start"]))
            >= 0.5 * (r["end"] - r["start"])
            for cid in assessment.claim_ids
            for p in claims[cid].proofs
            if p.source_id in evidence
            for span in evidence[p.source_id]["source_offsets"]
            for r in refs
        )
        if supported:
            covered.append(assessment.issue_id)
    if seen != set(issues):
        raise ValueError("Le juge n’a pas évalué chaque problématique.")
    options = {o.option_id: o for o in draft.options}
    expected = {o["option_id"]: o for o in case["expected_options"]}
    valid = []
    seen_options = set()
    for assessment in judgment.options:
        key = assessment.expected_option_id
        if key not in expected or key in seen_options:
            raise ValueError("Option attendue inconnue ou dupliquée.")
        seen_options.add(key)
        if (
            assessment.pertinent
            and set(expected[key].get("required_issue_ids", [])) <= set(covered)
            and assessment.justified
            and assessment.actual_option_ids
            and set(assessment.actual_option_ids) <= set(options)
        ):
            if all(
                options[k].claim_ids and set(options[k].claim_ids) <= set(claims)
                for k in assessment.actual_option_ids
            ):
                valid.append(key)
    if seen_options != set(expected):
        raise ValueError("Le juge n’a pas évalué chaque option attendue.")
    critical = (
        judgment.critical_legal_error
        or any(f["severity"] == "CRITIQUE" and not f["resolved"] for f in run.get("findings", []))
        or any(f["severity"] == "CRITIQUE" for f in checks)
    )
    values = {
        "issue_coverage": len(set(covered)) / max(1, len(issues)),
        "option_exploration": len(set(valid)) / max(1, len(expected)),
        "legal_grounding": judgment.legal_grounding if not checks else 0,
        "consistency": judgment.consistency,
        "synthesis_quality": judgment.synthesis_quality,
    }
    return {
        "score": 0 if critical else sum(weights[k] * v for k, v in values.items()),
        "dimensions": values,
        "issues_resolved": covered,
        "valid_options": valid,
        "critical_error": critical,
        "assessment_type": "automated_estimate_not_independent_legal_validation",
        "justification": judgment.justification,
        "deterministic_findings": checks,
    }


def summary(rows):
    groups = []
    for config in ["baseline", "multiagent"]:
        subset = [r for r in rows if r["configuration"] == config and r.get("run_id")]
        scored = [r for r in subset if r.get("quality") is not None]
        duration = [r["duration_ms"] for r in subset if r.get("duration_ms") is not None]
        groups.append(
            {
                "configuration": config,
                "executed": len(subset),
                "scored": len(scored),
                "mean_score": statistics.mean(r["quality"]["score"] for r in scored)
                if scored
                else None,
                "mean_duration_ms": statistics.mean(duration) if duration else None,
                "median_duration_ms": statistics.median(duration) if duration else None,
                "under_deadline_rate": statistics.mean(
                    r["deadline_met"] for r in subset if "deadline_met" in r
                )
                if any("deadline_met" in r for r in subset)
                else None,
                "validation_rate": statistics.mean(r["status"] == "VALIDATED" for r in subset)
                if subset
                else None,
                "mean_issues": statistics.mean(len(r["quality"]["issues_resolved"]) for r in scored)
                if scored
                else None,
                "mean_options": statistics.mean(len(r["quality"]["valid_options"]) for r in scored)
                if scored
                else None,
                "mean_cycles": statistics.mean(r.get("iterations", 0) for r in subset)
                if subset
                else None,
                "corrections": sum(r.get("corrections", 0) for r in subset),
                "known_tokens": sum(r.get("known_tokens", 0) for r in subset),
            }
        )
    by_question = {}
    for r in rows:
        if r.get("quality") is not None:
            by_question.setdefault(r["question_id"], {})[r["configuration"]] = r["quality"]["score"]
    differences = [
        r["multiagent"] - r["baseline"]
        for r in by_question.values()
        if set(r) == {"baseline", "multiagent"}
    ]
    # IC bootstrap apparié descriptif, déterministe, seulement si au moins deux paires.
    interval = None
    if len(differences) >= 2:
        import numpy as np

        generator = np.random.default_rng(42)
        means = generator.choice(differences, size=(2000, len(differences)), replace=True).mean(
            axis=1
        )
        interval = [float(v) for v in np.quantile(means, [0.025, 0.975])]
    return {
        "groups": groups,
        "paired_questions": len(differences),
        "paired_mean_difference": statistics.mean(differences) if differences else None,
        "bootstrap95_descriptive": interval,
        "conclusion": "Résultat non concluant : annotations et jugements automatisés ; aucune supériorité juridique démontrée.",
    }


def evaluation_html(data):
    def esc(x):
        return html.escape(str(x))

    body = "<h1>Phase 2 — évaluation multi-agents</h1><p>Protocole ma-quality-v1 ; pondération 30/25/20/15/10 configurable. Corpus fin 2023.</p>"
    body += (
        '<p class="notice">'
        + esc(data["status"])
        + " — "
        + esc(data.get("stop_reason", ""))
        + ". Références relues par agent, pas de certification humaine. Jugements de qualité : estimations automatisées.</p>"
    )
    body += "<h2>Architecture et méthode</h2><p>Un agent principal et quatre contrôleurs parallèles. Révisions jusqu’à validation logicielle ou arrêt contrôlé ; 900 secondes maximum par analyse. Baseline mono-agent sur les mêmes questions, index et modèle. Couverture des problématiques : 30 ; options : 25 ; fondement : 20 ; cohérence : 15 ; synthèse : 10. Erreur critique : score nul.</p>"
    body += "<h2>Résultats effectivement enregistrés</h2><table><tr><th>Question</th><th>Configuration</th><th>Statut</th><th>Score estimé</th><th>Durée ms</th><th>Cycles</th></tr>"
    for r in data["rows"]:
        body += (
            "<tr>"
            + "".join(
                "<td>" + esc(x) + "</td>"
                for x in [
                    r["question_id"],
                    r["configuration"],
                    r["status"],
                    r.get("quality", {}).get("score") if r.get("quality") else "Non évalué",
                    r.get("duration_ms", "Non mesurée"),
                    r.get("iterations", "—"),
                ]
            )
            + "</tr>"
        )
    body += (
        "</table><h2>Synthèse et limites</h2><pre>"
        + esc(json.dumps(summary(data["rows"]), ensure_ascii=False, indent=2))
        + "</pre>"
    )
    body += (
        "<h2>Configurations et annotations</h2><pre>"
        + esc(
            json.dumps(
                {k: v for k, v in data.items() if k not in ["rows"]}, ensure_ascii=False, indent=2
            )
        )
        + "</pre>"
    )
    return document("Rapport scientifique multi-agents", body)


def persist_evaluation(data, write_database=True):
    data["summary"] = summary(data["rows"])
    if write_database:
        db.save(data["id"], "multiagent_evaluation", data)
    folder = services.DATA / "multiagent_experiments" / data["id"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(json.dumps(data, ensure_ascii=False, indent=2))
    stream = io.StringIO()
    writer = csv.DictWriter(
        stream,
        fieldnames=[
            "question_id",
            "configuration",
            "run_id",
            "status",
            "score",
            "duration_ms",
            "iterations",
            "corrections",
            "known_tokens",
        ],
    )
    writer.writeheader()
    for r in data["rows"]:
        writer.writerow(
            {
                k: (r.get("quality") or {}).get("score") if k == "score" else r.get(k)
                for k in writer.fieldnames
            }
        )
    (folder / "results.csv").write_text(stream.getvalue())
    (folder / "analysis.md").write_text(
        "# Évaluation multi-agents\n\n"
        + data["summary"]["conclusion"]
        + "\n\nStatut : "
        + data["status"]
        + "\n\n"
        + data.get("stop_reason", "")
        + "\n\n"
        + json.dumps(data["summary"], ensure_ascii=False, indent=2)
    )
    (folder / "final_report.pdf").write_bytes(make_pdf(evaluation_html(data)))


def execute_evaluation(evaluation_id):
    data = db.get(evaluation_id)
    if not data or data.get("kind") != "multiagent_evaluation":
        return
    connection = redis()
    data["status"] = "RUNNING"
    persist_evaluation(data)
    with connection.lock("bam:ma:evaluation:" + evaluation_id, timeout=86400, blocking_timeout=0):
        config = EvaluationRequest.model_validate(data["request"])
        for row in data["rows"]:
            if row["status"] != "NOT_RUN":
                continue
            if db.get(evaluation_id + ":cancel"):
                data.update(
                    status="CANCELLED",
                    stop_reason="Évaluation annulée ; mesures terminées conservées.",
                )
                break
            if data["llm_attempts"] >= config.max_total_calls:
                data.update(status="PARTIAL", stop_reason="Budget global d’appels atteint.")
                break
            case = next(q for q in data["dataset"] if q["question_id"] == row["question_id"])
            request = RunRequest(
                question=case["question"],
                context=case["business_scenario"],
                configuration=row["configuration"],
                max_cycles=config.max_cycles,
                max_llm_calls=min(16, config.max_total_calls - data["llm_attempts"]),
                idempotency_key="eval-"
                + evaluation_id
                + "-"
                + row["question_id"]
                + "-"
                + row["configuration"],
            )
            run = new_run(request.model_dump())
            row.update(run_id=run["run_id"], status="RUNNING")
            persist_evaluation(data)
            store.event(run, "question_received", input_reference="evaluation:" + evaluation_id)
            run = asyncio.run(Orchestrator(run).execute())
            attempts = sum(c.get("attempts", 0) for c in run["calls"].values())
            data["llm_attempts"] += attempts
            row.update(
                status=run["status"],
                duration_ms=run["timing"]["total_duration_ms"],
                iterations=run["iteration"],
                corrections=sum(f["resolved"] for f in run["findings"]),
                known_tokens=sum(
                    c.get("usage", {}).get("total_tokens") or 0 for c in run["calls"].values()
                ),
                deadline_met=run["timing"]["total_duration_ms"] <= 900000,
                model=run["model"],
                provider_error=run.get("error"),
                retrieval_configuration={
                    k: v
                    for k, v in run["request"].items()
                    if k in ["top_k", "selected_retrieval_method", "selected_context_mode"]
                },
            )
            if (
                run["drafts"]
                and not run.get("error")
                and data["llm_attempts"] < config.max_total_calls
            ):
                used, _, _ = tools.evidence_context(run["evidence"], 7000)
                data["llm_attempts"] += 1
                try:
                    judged, usage = asyncio.run(
                        agents.call_model(
                            "synthesis_reviewer_agent",
                            {
                                "evaluation_mode": True,
                                "instruction": "Évalue indépendamment les critères annotés ; une simple mention ne résout pas un problème. Ne récompense pas la longueur. N’invente aucun élément attendu. Pour chaque issue_id et expected_option_id fourni, justifie ton appréciation.",
                                "case": case,
                                "draft": run["drafts"][-1],
                                "evidence": used,
                            },
                            run["model"],
                            60,
                            4500,
                        )
                    )
                    row["quality"] = score_evaluation(judged, case, run, config.weights)
                    row["evaluation_usage"] = usage
                    row["known_tokens"] += usage.get("total_tokens") or 0
                    store.event(
                        run,
                        "evaluation_result",
                        agent="synthesis_reviewer_agent",
                        iteration=run["iteration"],
                        output_reference="evaluation:" + evaluation_id,
                        verdict="AUTOMATED_ESTIMATE",
                        token_usage=usage,
                    )
                except Exception as exc:  # noqa: BLE001 — aucune chaîne fournisseur sensible.
                    row["evaluation_error"] = generation_failure(exc).event()
            persist_evaluation(data)
            if run.get("error") or row.get("evaluation_error"):
                data.update(
                    status="BLOCKED",
                    stop_reason="Fournisseur indisponible, quota ou sortie invalide ; arrêt sans répétitions coûteuses.",
                )
                break
        else:
            data.update(
                status="COMPLETED",
                stop_reason="Toutes les configurations prévues ont été exécutées ; voir disponibilité des scores.",
            )
        data["finished_at"] = now()
        persist_evaluation(data)
    return {"id": evaluation_id, "status": data["status"]}


@router.get("/dataset")
def get_dataset():
    return dataset()


@router.get("/evaluations")
def evaluations():
    return [
        {k: v for k, v in e.items() if k not in {"rows", "dataset"}}
        for e in db.listing("multiagent_evaluation")
    ]


@router.post("/evaluations/start", status_code=202)
def start(request: EvaluationRequest):
    if not request.free_tier_confirmed:
        raise HTTPException(
            409,
            "Confirmez que le projet Gemini est Free sans facturation avant les expériences réelles.",
        )
    if any(e["status"] in {"QUEUED", "RUNNING"} for e in db.listing("multiagent_evaluation")):
        raise HTTPException(409, "Une évaluation est déjà en cours.")
    selected = [
        q for q in dataset() if not request.question_ids or q["question_id"] in request.question_ids
    ][: request.max_questions]
    if not selected:
        raise HTTPException(422, "Aucun scénario sélectionné.")
    data = {
        "kind": "multiagent_evaluation",
        "id": str(uuid.uuid4()),
        "status": "QUEUED",
        "created_at": now(),
        "request": request.model_dump(),
        "protocol": "ma-quality-v1",
        "execution": "real_provider",
        "dataset": selected,
        "llm_attempts": 0,
        "dataset_hash": hashlib.sha256(json.dumps(selected, sort_keys=True).encode()).hexdigest(),
        "rows": [
            {
                "question_id": q["question_id"],
                "configuration": c,
                "status": "NOT_RUN",
                "quality": None,
            }
            for q in selected
            for c in ["baseline", "multiagent"]
        ],
    }
    persist_evaluation(data)
    Queue("bam", connection=redis()).enqueue(execute_evaluation, data["id"], job_timeout=86400)
    return data


@router.get("/evaluations/{evaluation_id}")
def details(evaluation_id: str):
    data = db.get(evaluation_id)
    if not data or data.get("kind") != "multiagent_evaluation":
        raise HTTPException(404, "Évaluation introuvable")
    return data


@router.post("/evaluations/{evaluation_id}/cancel")
def cancel_evaluation(evaluation_id: str):
    data = details(evaluation_id)
    db.save(evaluation_id + ":cancel", "multiagent_evaluation_cancel", {"requested_at": now()})
    # L'analyse active est annulée via le même signal durable que l'interface.
    for row in data["rows"]:
        if row["status"] == "RUNNING" and row.get("run_id"):
            db.save(row["run_id"] + ":cancel", "multiagent_cancel", {"requested_at": now()})
    return {"status": "CANCELLATION_REQUESTED"}


@router.get("/evaluations/{evaluation_id}/export")
def export_evaluation(evaluation_id: str, format: str = "json"):
    data = details(evaluation_id)
    persist_evaluation(data, write_database=False)
    if format not in {"json", "csv", "pdf", "html"}:
        raise HTTPException(422, "Formats : json, csv, html, pdf.")
    if format == "html":
        return Response(evaluation_html(data), media_type="text/html")
    from fastapi.responses import FileResponse

    path = (
        services.DATA
        / "multiagent_experiments"
        / evaluation_id
        / ("final_report.pdf" if format == "pdf" else "results." + format)
    )
    return FileResponse(path, filename=path.name)


@router.post("/evaluations/{evaluation_id}/resume", status_code=202)
def resume_evaluation(evaluation_id: str):
    data = details(evaluation_id)
    if data["status"] not in {"BLOCKED", "PARTIAL", "FAILED"}:
        raise HTTPException(
            409, "Seule une expérience arrêtée avec configurations non exécutées peut reprendre."
        )
    if not any(r["status"] == "NOT_RUN" for r in data["rows"]):
        raise HTTPException(
            409, "Aucune configuration non exécutée ; les mesures précédentes restent conservées."
        )
    if redis().exists("bam:ma:evaluation:" + evaluation_id):
        raise HTTPException(409, "Le worker possède encore cette expérience.")
    data.setdefault("resumptions", []).append(
        {
            "previous_status": data["status"],
            "previous_stop_reason": data.get("stop_reason"),
            "requested_at": now(),
        }
    )
    data["status"] = "QUEUED"
    persist_evaluation(data)
    Queue("bam", connection=redis()).enqueue(execute_evaluation, data["id"], job_timeout=86400)
    return data
