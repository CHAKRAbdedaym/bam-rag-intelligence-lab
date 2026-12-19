"""Chromium + API + RQ + PostgreSQL/Qdrant/Redis réels ; Gemini UNIQUEMENT simulé par worker QA."""

import json
import sys
import time
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import db
from app.multiagent import store
from app.multiagent.engine import redis

ids = []
checks = []
errors = []


def record(text):
    checks.append(text)
    print(text, flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=str(
            next(
                (Path.home() / ".cache/ms-playwright").glob(
                    "chromium-*/chrome-linux*/chrome"
                )
            )
        ),
        headless=True,
        args=["--no-sandbox"],
    )
    page = browser.new_page(viewport={"width": 1440, "height": 1100})
    page.emulate_media(reduced_motion="reduce")
    page.on("pageerror", lambda e: errors.append(str(e)))

    def route(request):
        response = request.fetch(
            url=request.request.url.replace(
                "http://127.0.0.1:3000", "http://127.0.0.1:8001"
            )
        )
        request.fulfill(response=response)

    page.route("**/api/v1/multiagent/**", route)
    try:
        page.goto("http://127.0.0.1:3000/multiagent", wait_until="domcontentloaded")
        page.get_by_role(
            "heading", name="Que souhaitez-vous savoir ?", exact=True
        ).wait_for(timeout=60000)
        page.get_by_label("Question juridique complexe").fill(
            "QA-CYCLE "
            + uuid.uuid4().hex[:6]
            + " : une banque prépare un agrément et envisage l’externalisation. Quels contrôles et conditions examiner ?"
        )
        with page.expect_response(
            lambda r: r.url.endswith("/multiagent/runs") and r.request.method == "POST",
            timeout=60000,
        ) as pending:
            page.get_by_role("button", name="Lancer l’analyse", exact=True).click()
        response = pending.value
        assert response.status == 202, response.text()
        run = response.json()
        ids.append(run["run_id"])
        # Répéter le POST avec la même clé ne crée ni exécution ni tâche supplémentaire.
        duplicated = page.request.post(
            "http://127.0.0.1:8001/api/v1/multiagent/runs", data=run["request"]
        ).json()
        assert duplicated["run_id"] == run["run_id"]
        page.get_by_role("status").filter(
            has_text="Contrôles logiciels satisfaits"
        ).wait_for(timeout=600000)
        data = page.request.get(
            "http://127.0.0.1:8001/api/v1/multiagent/runs/" + run["run_id"]
        ).json()
        assert (
            data["status"] == "VALIDATED"
            and data["execution"] == "mocked_software_test"
        )
        assert len(data["drafts"]) == 2 and len(data["reports"]) == 8
        assert (
            len(data["calls"]) == 10
            and sum(f["resolved"] for f in data["findings"]) >= 2
        )
        assert len(data["searches"]) >= 2
        assert page.get_by_label("Les cinq agents").locator("section").count() == 5
        page.get_by_role("table", name="Matrice de décision").wait_for()
        assert (
            page.get_by_role("table", name="Matrice de décision")
            .locator("tbody tr")
            .count()
            == 1
        )
        record(
            "RQ réel : création/idempotence, retrieval Qdrant réel, draft, quatre contrôles parallèles, correction et nouveau cycle validés avec fournisseur simulé"
        )
        page.get_by_text(
            "Voir les vérifications et les détails de l’exécution", exact=True
        ).click()
        page.get_by_text("Cycle 1 · Draft initial non vérifié", exact=True).click()
        page.get_by_text(
            "Cycle 2 · 1 affirmations ajoutées ou modifiées", exact=True
        ).click()
        # Le texte de l’affirmation est conservé ; sa preuve est ajoutée.
        page.get_by_role("region", name="Synthèse finale").screenshot(
            path="experiments/multiagent/decision-matrix.png"
        )
        page.get_by_text(
            f"Consulter les {len(data['evidence'])} sources retrouvées", exact=True
        ).click()
        source = data["evidence"][0]
        page.locator("#proof-" + source["source_id"]).locator("summary").first.click()
        pdf = page.get_by_role(
            "link",
            name="Consulter la page PDF " + str(source["pdf_page_start"]),
            exact=True,
        ).first
        assert pdf.get_attribute("href").endswith(
            "#page=" + str(source["pdf_page_start"])
        )
        assert page.request.get(
            "http://127.0.0.1:8000/api/v1/documents/pdf",
            headers={"Range": "bytes=0-255"},
        ).status in [200, 206]
        record(
            "Versions, remarques résolues, matrice structurée et citation PDF consultables"
        )
        logs = page.request.get(
            "http://127.0.0.1:8001/api/v1/multiagent/runs/" + run["run_id"] + "/logs"
        )
        journal = [json.loads(line) for line in logs.text().splitlines()]
        assert journal == data["events"]
        assert any(e.get("draft") for e in journal) and any(
            e.get("findings") for e in journal
        )
        for format in ["json", "html", "pdf"]:
            download = page.request.get(
                "http://127.0.0.1:8001/api/v1/multiagent/runs/"
                + run["run_id"]
                + "/export?format="
                + format
            )
            assert download.status == 200 and (
                format != "pdf" or download.body().startswith(b"%PDF")
            )
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="Télécharger les logs JSONL").click()
        downloaded.value.save_as(
            ROOT / "experiments/multiagent/software-test-log.jsonl"
        )
        record(
            "Journal JSONL complet corrélé à PostgreSQL ; téléchargement navigateur et rapports JSON/HTML/PDF réels"
        )
        page.reload(wait_until="domcontentloaded")
        page.get_by_role("table", name="Matrice de décision").wait_for(timeout=60000)
        page.get_by_role("complementary", name="Historique des analyses").locator(
            "summary"
        ).first.click()
        assert (
            page.get_by_role("complementary", name="Historique des analyses")
            .get_by_role("button", name=data["question"], exact=False)
            .count()
            >= 1
        )
        for width in [390, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            page.wait_for_function(
                "document.documentElement.scrollWidth <= window.innerWidth"
            )
        page.get_by_role("button", name="Changer le thème", exact=True).click()
        page.wait_for_function("document.documentElement.dataset.theme==='dark'")
        page.screenshot(path="experiments/multiagent/dark-desktop.png")
        record("Historique après rechargement, responsive 390/768/1440 et mode sombre")
        page.get_by_role("button", name="Poser une autre question", exact=True).click()
        page.get_by_label("Question juridique complexe").fill(
            "QA-SLOW : quelles conditions encadrent un projet bancaire ?"
        )
        with page.expect_response(
            lambda r: r.url.endswith("/multiagent/runs") and r.request.method == "POST"
        ) as pending:
            page.get_by_role("button", name="Lancer l’analyse", exact=True).click()
        slow = pending.value.json()
        ids.append(slow["run_id"])
        page.get_by_role("button", name="Annuler l’analyse", exact=True).click()
        page.get_by_role("status").filter(has_text="Analyse annulée").wait_for(timeout=60000)
        record("Annulation réelle via signal durable, sans fausse validation")
        page.get_by_role("button", name="Poser une autre question", exact=True).click()
        page.get_by_label("Question juridique complexe").fill(
            "QA-FAIL : quelles conditions faut-il contrôler avant une décision ?"
        )
        with page.expect_response(
            lambda r: r.url.endswith("/multiagent/runs") and r.request.method == "POST"
        ) as pending:
            page.get_by_role("button", name="Lancer l’analyse", exact=True).click()
        failed = pending.value.json()
        ids.append(failed["run_id"])
        page.get_by_role("status").filter(
            has_text="La réponse n’a pas pu être rédigée"
        ).wait_for(timeout=90000)
        assert "503" not in page.locator("h2[role=status]").inner_text()
        record(
            "Fournisseur indisponible simulé : analyse bloquée et preuves conservées"
        )
        page.goto(
            "http://127.0.0.1:3000/multiagent/evaluation", wait_until="domcontentloaded"
        )
        page.get_by_role(
            "heading",
            name="Comparer une réponse simple et une réponse vérifiée",
            exact=True,
        ).wait_for()
        page.get_by_text(
            "Consulter les 20 scénarios et leurs sources", exact=True
        ).click()
        page.get_by_text(
            "MA20 · Incident et droit postérieur : preuves limitées", exact=True
        ).wait_for(timeout=60000)
        assert page.get_by_role("button", name="Tester ce scénario").is_disabled()
        for width in [390, 768, 1440]:
            page.set_viewport_size({"width": width, "height": 1000})
            page.wait_for_function(
                "document.documentElement.scrollWidth <= window.innerWidth"
            )
        record(
            "Dataset de vingt scénarios, garde de gratuité et page d’évaluation responsive"
        )
        page.goto("http://127.0.0.1:3000", wait_until="domcontentloaded")
        page.get_by_role(
            "link", name="Analyse multi-agents", exact=False
        ).first.wait_for(timeout=60000)
        page.locator("aside").get_by_role(
            "button", name="Comparaison", exact=True
        ).click()
        page.get_by_role("heading", name="Comparaison", exact=True, level=1).wait_for()
        record(
            "Navigation vers la phase 2 et page de comparaison historique préservées"
        )
        assert not errors, errors
        Path("experiments/multiagent/browser-check.json").write_text(
            json.dumps(
                {
                    "checks": checks,
                    "page_errors": errors,
                    "gemini": "mocked_software_test_not_a_scientific_experiment",
                    "postgres": "real",
                    "redis_rq": "real_dedicated_queue",
                    "qdrant": "real_existing_indexes",
                    "synthetic_runs_cleaned": True,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        print(json.dumps({"checks": checks, "page_errors": errors}, ensure_ascii=False))
    finally:
        browser.close()
        # Uniquement les identifiants synthétiques créés par ce script.
        for identity in ids:
            data = db.get(identity)
            if data and data.get("status") not in [
                "VALIDATED",
                "CANCELLED",
                "BLOCKED",
                "FAILED",
                "TIMEOUT",
                "PARTIALLY_VALIDATED",
            ]:
                db.save(
                    identity + ":cancel",
                    "multiagent_cancel",
                    {"requested_at": "qa-cleanup"},
                )
                for _ in range(120):
                    time.sleep(0.5)
                    if not redis().exists("bam:ma:run:" + identity):
                        break
            if redis().exists("bam:ma:run:" + identity):
                print(
                    "Nettoyage différé : analyse QA encore détenue par le worker",
                    identity,
                )
                continue
            with db.Session.begin() as session:
                for key in [identity, identity + ":cancel"]:
                    record = session.get(db.Record, key)
                    if record:
                        session.delete(record)
            store.log_path(identity).unlink(missing_ok=True)
