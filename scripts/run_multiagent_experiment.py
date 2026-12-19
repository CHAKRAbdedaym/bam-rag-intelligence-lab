"""Banc réel borné : arrête au blocage fournisseur, exporte aussi les résultats partiels."""

import argparse
import json
import time
import urllib.request
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--confirm-free-tier", action="store_true")
parser.add_argument("--evaluation-id")
args = parser.parse_args()
base = "http://127.0.0.1:8000/api/v1/multiagent/"
if args.evaluation_id:
    identity = args.evaluation_id
else:
    if not args.confirm_free_tier:
        raise SystemExit(
            "Confirmer le projet Free sans facturation avec --confirm-free-tier."
        )
    existing = json.load(urllib.request.urlopen(base + "evaluations"))
    active = next((e for e in existing if e["status"] in ["QUEUED", "RUNNING"]), None)
    if active:
        identity = active["id"]
    else:
        request = urllib.request.Request(
            base + "evaluations/start",
            data=json.dumps(
                {
                    "free_tier_confirmed": True,
                    "max_questions": 20,
                    "max_total_calls": 180,
                    "max_cycles": 3,
                }
            ).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            identity = json.load(response)["id"]
print("Expérience réelle :", identity, flush=True)
previous = None
for _ in range(13000):
    data = json.load(
        urllib.request.urlopen(base + "evaluations/" + identity, timeout=30)
    )
    current = (
        data["status"],
        data["llm_attempts"],
        sum(r["status"] != "NOT_RUN" for r in data["rows"]),
    )
    if current != previous:
        print("État, appels tentés, configurations commencées :", current, flush=True)
        previous = current
    if data["status"] not in ["QUEUED", "RUNNING"]:
        break
    time.sleep(3)
else:
    raise RuntimeError(
        "Suivi local interrompu ; reprendre avec --evaluation-id " + identity
    )
folder = Path("experiments/multiagent")
folder.mkdir(parents=True, exist_ok=True)
for format, name in [
    ("json", "results.json"),
    ("csv", "results.csv"),
    ("pdf", "final_report.pdf"),
]:
    with urllib.request.urlopen(
        base + "evaluations/" + identity + "/export?format=" + format, timeout=60
    ) as response:
        (folder / name).write_bytes(response.read())
(folder / "analysis.md").write_text(
    "# Expérience réelle multi-agents\n\nÉvaluation : "
    + identity
    + "\n\nStatut : "
    + data["status"]
    + "\n\n"
    + data.get("stop_reason", "")
    + "\n\n"
    + data["summary"]["conclusion"]
    + "\n\n"
    + json.dumps(data["summary"], ensure_ascii=False, indent=2)
)
print("Rapports réels exportés ; aucune mesure simulée ajoutée.", flush=True)
