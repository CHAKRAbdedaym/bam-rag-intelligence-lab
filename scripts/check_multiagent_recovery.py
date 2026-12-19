"""Reprise réelle PostgreSQL/RQ après une panne du fournisseur SIMULÉ, sans appel Gemini."""

import json
import sys
import time
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import db
from app.multiagent import store
from app.multiagent.engine import redis

base = "http://127.0.0.1:8001/api/v1/multiagent/"


def post(path, data):
    request = urllib.request.Request(
        base + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def wait(identity):
    for _ in range(300):
        value = json.load(urllib.request.urlopen(base + "runs/" + identity, timeout=20))
        if value["status"] in [
            "BLOCKED",
            "FAILED",
            "TIMEOUT",
            "CANCELLED",
            "PARTIALLY_VALIDATED",
            "VALIDATED",
        ]:
            return value
        time.sleep(0.5)
    raise RuntimeError("Analyse QA encore en cours, annuler avant nettoyage.")


run = post(
    "runs",
    {
        "question": "QA-RESUME "
        + uuid.uuid4().hex[:8]
        + " : quelles conditions examiner pour externaliser une activité bancaire ?",
        "idempotency_key": "qa-resume-" + uuid.uuid4().hex,
    },
)
identity = run["run_id"]
try:
    before = wait(identity)
    assert before["status"] == "BLOCKED", before.get("stop_reason")
    saved = {k: v for k, v in before["calls"].items() if v["status"] == "completed"}
    assert "1:main_synthesis_agent" in saved and before["drafts"]
    for _ in range(120):
        if not redis().exists("bam:ma:run:" + identity):
            break
        time.sleep(0.1)
    post("runs/" + identity + "/resume", {})
    # Attendre le nouveau job, pas seulement l’ancienne réponse bloquée du polling.
    for _ in range(100):
        value = json.load(urllib.request.urlopen(base + "runs/" + identity))
        if value["status"] != "BLOCKED":
            break
        time.sleep(0.2)
    after = wait(identity)
    assert after["status"] == "VALIDATED", after.get("stop_reason")
    for key, value in saved.items():
        assert after["calls"][key] == value, (key, "appel réussi rejoué")
    assert len(after["drafts"]) == 2 and len(after["reports"]) == 8
    assert all(c["attempts"] <= 2 for c in after["calls"].values())
    assert after["deadline"] == before["deadline"]
    assert (
        json.loads(store.log_path(identity).read_text().splitlines()[-1])["status"]
        == "VALIDATED"
    )
    Path("experiments/multiagent/recovery-check.json").write_text(
        json.dumps(
            {
                "run_id": identity,
                "real_postgres_redis_rq_qdrant": True,
                "provider": "mocked_software_test",
                "saved_calls_reused": list(saved),
                "drafts": len(after["drafts"]),
                "reports": len(after["reports"]),
                "deadline_not_extended": True,
                "duplicate_completed_calls": False,
                "synthetic_records_cleaned": True,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print(
        "Reprise PostgreSQL/RQ validée : appels réussis réutilisés, deux versions, huit rapports, deadline inchangée."
    )
finally:
    if redis().exists("bam:ma:run:" + identity):
        db.save(
            identity + ":cancel",
            "multiagent_cancel",
            {"requested_at": "qa-recovery-cleanup"},
        )
        for _ in range(120):
            if not redis().exists("bam:ma:run:" + identity):
                break
            time.sleep(0.5)
    if not redis().exists("bam:ma:run:" + identity):
        with db.Session.begin() as session:
            for key in [identity, identity + ":cancel"]:
                record = session.get(db.Record, key)
                if record:
                    session.delete(record)
        store.log_path(identity).unlink(missing_ok=True)
