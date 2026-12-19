"""API locale mono-utilisateur : lancement RQ, polling, annulation et exports."""

import json
import os
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response
from rq import Queue

from .. import db
from . import store
from .engine import execute_run, new_run, redis
from .schemas import AGENTS, TERMINAL, RunRequest, Status, now

router = APIRouter(prefix="/api/v1/multiagent", tags=["Analyse multi-agents"])


def checked(run_id):
    try:
        UUID(run_id)
        return store.get(run_id)
    except ValueError:
        raise HTTPException(404, "Analyse introuvable") from None


def enqueue(run):
    job_id = "ma-" + run["run_id"] + "-" + str(uuid4())
    run["job_id"] = job_id
    store.persist(run)
    Queue(os.getenv("MULTIAGENT_QUEUE", "bam"), connection=redis()).enqueue(
        execute_run, run["run_id"], job_id=job_id, job_timeout=910, result_ttl=86400
    )
    return run


@router.post("/runs", status_code=202)
def create(request: RunRequest):
    connection = redis()
    with connection.lock(
        "bam:ma:create:" + request.idempotency_key, timeout=30, blocking_timeout=3
    ):
        existing = next(
            (
                r
                for r in db.listing("multiagent_run")
                if r["request"]["idempotency_key"] == request.idempotency_key
            ),
            None,
        )
        if existing:
            if {
                k: v for k, v in existing["request"].items() if k != "idempotency_key"
            } != request.model_dump(exclude={"idempotency_key"}):
                raise HTTPException(409, "Cette clé d’idempotence appartient à une autre demande.")
            return existing
        if len([r for r in db.listing("multiagent_run") if r["status"] not in TERMINAL]) >= 3:
            raise HTTPException(
                409,
                "Trois analyses sont déjà en attente ou en cours. Annulez une analyse avant de continuer.",
            )
        run = new_run(request.model_dump())
        store.event(run, "question_received", input_reference="request")
        return enqueue(run)


@router.get("/roles")
def roles():
    return AGENTS


@router.get("/runs")
def listing(q: str = ""):
    return [
        {
            k: v
            for k, v in r.items()
            if k
            in {
                "run_id",
                "question",
                "status",
                "created_at",
                "iteration",
                "finished_at",
                "stop_reason",
            }
        }
        for r in db.listing("multiagent_run")
        if q.casefold() in r["question"].casefold()
    ]


@router.get("/runs/{run_id}")
def details(run_id: str):
    run = checked(run_id)
    if (
        run["status"] not in TERMINAL
        and datetime.fromisoformat(run["deadline"]) <= datetime.now(UTC)
        and not redis().exists("bam:ma:run:" + run_id)
    ):
        run["status"] = Status.TIMEOUT
        run["stop_reason"] = "Délai global expiré hors exécution ; checkpoints conservés."
        store.event(run, "run_stopped", verdict="TIMEOUT")
    return run


@router.get("/runs/{run_id}/events")
def events(run_id: str, after: int = 0):
    return [e for e in checked(run_id)["events"] if e["sequence"] > after]


@router.get("/runs/{run_id}/result")
def result(run_id: str):
    run = checked(run_id)
    if not run.get("result"):
        raise HTTPException(409, "Aucune synthèse disponible à ce stade.")
    return run["result"]


@router.post("/runs/{run_id}/cancel")
def cancel(run_id: str):
    run = checked(run_id)
    if run["status"] in TERMINAL:
        return {"status": run["status"]}
    # Signal séparé : les checkpoints concurrents ne peuvent pas effacer l'annulation.
    db.save(run_id + ":cancel", "multiagent_cancel", {"requested_at": now()})
    if not redis().exists("bam:ma:run:" + run_id):
        run["status"] = Status.CANCELLED
        run["cancel_requested"] = True
        store.event(run, "cancelled", output_reference="user_request")
    return {"status": "CANCELLATION_REQUESTED"}


@router.post("/runs/{run_id}/resume", status_code=202)
def resume(run_id: str):
    run = checked(run_id)
    connection = redis()
    if connection.exists("bam:ma:run:" + run_id):
        from rq import Worker
        from rq.exceptions import NoSuchJobError
        from rq.job import Job

        job_id = run.get("job_id")
        owned = any(w.get_current_job_id() == job_id for w in Worker.all(connection=connection))
        try:
            state = (
                str(Job.fetch(job_id, connection=connection).get_status(refresh=True))
                if job_id
                else "unknown"
            )
        except NoSuchJobError:
            state = "unknown"
        if owned or state not in {
            "failed",
            "stopped",
            "canceled",
            "JobStatus.FAILED",
            "JobStatus.STOPPED",
            "JobStatus.CANCELED",
        }:
            raise HTTPException(
                409,
                "Cette analyse possède encore un verrou actif ; le worker doit être arrêté ou en échec confirmé avant reprise.",
            )
        # Le job est terminé en échec et aucun worker ne le possède : retirer seulement son verrou périmé.
        connection.delete("bam:ma:run:" + run_id)

    if run["status"] in TERMINAL and run["status"] not in {Status.BLOCKED, Status.FAILED}:
        raise HTTPException(
            409, "Cette analyse est terminée ; créez une nouvelle analyse pour la relancer."
        )
    if db.get(run_id + ":cancel"):
        raise HTTPException(409, "Une analyse annulée ne peut pas être reprise.")
    # La deadline d'origine n'est jamais prolongée par une reprise.
    if datetime.fromisoformat(run["deadline"]) <= datetime.now(UTC):
        raise HTTPException(409, "Délai initial expiré ; aucune reprise autorisée.")
    run["status"] = Status.QUEUED
    store.event(run, "resume_requested")
    return enqueue(run)


@router.delete("/runs/{run_id}")
def delete(run_id: str):
    run = checked(run_id)
    if run["status"] not in TERMINAL or redis().exists("bam:ma:run:" + run_id):
        raise HTTPException(409, "Annulez et attendez la fin de l’analyse avant suppression.")
    with db.Session.begin() as session:
        for key in [run_id, run_id + ":cancel"]:
            record = session.get(db.Record, key)
            if record:
                session.delete(record)
    store.log_path(run_id).unlink(missing_ok=True)
    return {"deleted": True, "logs_deleted": True}


@router.get("/runs/{run_id}/logs")
def logs(run_id: str):
    run = checked(run_id)
    # Un journal manquant après incident est reconstruit depuis les événements SQL.
    path = store.log_path(run_id)
    if not path.exists():
        store.write_logs(run)
    return FileResponse(path, media_type="application/x-ndjson", filename=run_id + ".jsonl")


@router.get("/runs/{run_id}/export")
def export(run_id: str, format: str = "json"):
    from .reports import make_pdf, run_html

    run = checked(run_id)
    if format == "json":
        return Response(
            json.dumps(run, ensure_ascii=False),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=analyse-" + run_id + ".json"},
        )
    if format == "html":
        return Response(run_html(run), media_type="text/html")
    if format == "pdf":
        return Response(
            make_pdf(run_html(run)),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=analyse-" + run_id + ".pdf"},
        )
    raise HTTPException(422, "Formats disponibles : json, html, pdf.")
