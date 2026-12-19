"""PostgreSQL est la source des checkpoints ; JSONL est son journal exportable durable."""

import json
import os
import re
import tempfile
from pathlib import Path

from .. import db
from ..services import DATA
from .schemas import now


def log_path(run_id):
    if not re.fullmatch(r"[a-f0-9-]{36}", run_id):
        raise ValueError("Identifiant d’analyse invalide")
    folder = DATA / "agent_logs"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder / (run_id + ".jsonl")


def persist(run):
    db.save(run["run_id"], "multiagent_run", run)
    write_logs(run)


def write_logs(run):
    # Remplacement atomique : rejouer un checkpoint ne duplique pas les événements.
    path = log_path(run["run_id"])
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix="." + run["run_id"],
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            os.chmod(temporary, 0o600)
            for item in run["events"]:
                stream.write(json.dumps(item, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def event(run, kind, agent=None, iteration=0, **data):
    item = dict(
        run_id=run["run_id"],
        sequence=len(run["events"]) + 1,
        iteration=iteration,
        timestamp=now(),
        agent_id=agent,
        event_type=kind,
        status=run["status"],
        input_reference=None,
        output_reference=None,
        verdict=None,
        findings=[],
        duration_ms=None,
        token_usage=None,
        model=run["model"],
        evidence_ids=[],
        **{},
    )
    if kind == "question_received":
        item["question"] = run["question"]
        item["configuration"] = run["request"]
    item.update(data)
    run["events"].append(item)
    persist(run)
    return item


def get(run_id):
    value = db.get(run_id)
    if not value or value.get("kind") != "multiagent_run":
        raise ValueError("Analyse introuvable")
    return value
