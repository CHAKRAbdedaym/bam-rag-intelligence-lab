"""Lecture des vrais résultats partiels : aucun nouveau lancement d'expérience ou appel IA."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

expected = json.loads(Path("experiments/multiagent/results.json").read_text())
checks = []
errors = []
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
    page = browser.new_page(viewport={"width": 1440, "height": 1050})
    page.emulate_media(reduced_motion="reduce")
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(
        "http://127.0.0.1:3000/multiagent/evaluation", wait_until="domcontentloaded"
    )
    selector = page.get_by_label("Essais précédents", exact=False)
    selector.wait_for(timeout=60000)
    selector.select_option(expected["id"])
    page.get_by_text("Aucun résultat à comparer pour cet essai", exact=True).wait_for(
        timeout=60000
    )
    assert len(expected["rows"]) == 40
    assert page.get_by_role("table").count() == 0
    assert page.locator(".ma-chart").count() == 0
    page.get_by_text("Détails techniques de cet essai", exact=True).click()
    table = page.get_by_role("table", name="Diagnostic des essais", exact=True)
    table.wait_for()
    assert table.locator("tbody tr").count() == sum(
        r["status"] != "NOT_RUN" for r in expected["rows"]
    )
    assert page.get_by_role(
        "button", name="Reprendre uniquement les configurations non exécutées"
    ).is_visible()
    checks.append(
        "Essai historique réel : un diagnostic utile, seules les configurations commencées sont détaillées ; aucun tableau de 40 lignes non exécutées ni graphique sans qualité"
    )
    # Le résultat et son JSONL persistent après le redémarrage Docker des services.
    started = next(row for row in expected["rows"] if row.get("run_id"))
    run = page.request.get(
        "http://127.0.0.1:8000/api/v1/multiagent/runs/" + started["run_id"]
    ).json()
    assert (
        run["error"]["provider_http_status"] == 503
        and run["evidence"]
        and not run["drafts"]
    )
    log = page.request.get(
        "http://127.0.0.1:8000/api/v1/multiagent/runs/" + started["run_id"] + "/logs"
    )
    assert [json.loads(line) for line in log.text().splitlines()] == run["events"]
    assert all(e["run_id"] == run["run_id"] for e in run["events"])
    checks.append(
        "Checkpoint SQL et journal JSONL réels conservés après redémarrage Docker ; retrieval présent et échec Google 503 clairement enregistré"
    )
    for format in ["json", "csv", "html", "pdf"]:
        response = page.request.get(
            "http://127.0.0.1:8000/api/v1/multiagent/evaluations/"
            + expected["id"]
            + "/export?format="
            + format,
            timeout=120000,
        )
        assert response.status == 200
        if format == "json":
            assert response.json()["rows"] == expected["rows"]
        if format == "csv":
            assert "NOT_RUN" in response.text() and "MA20" in response.text()
        if format == "pdf":
            assert response.body().startswith(b"%PDF")
    checks.append(
        "Exports réels JSON/CSV/HTML/PDF accessibles et cohérents avec les configurations non exécutées"
    )
    for width in [390, 768, 1440]:
        page.set_viewport_size({"width": width, "height": 1000})
        page.wait_for_function(
            "document.documentElement.scrollWidth <= window.innerWidth"
        )
    page.get_by_role("button", name="Changer le thème").click()
    page.screenshot(
        path="experiments/multiagent/evaluation-real-dark.png", full_page=True
    )
    checks.append(
        "Diagnostic compact sans graphique trompeur, responsive 390/768/1440 et thème sombre"
    )
    assert not errors, errors
    browser.close()
Path("experiments/multiagent/evaluation-browser-check.json").write_text(
    json.dumps(
        {
            "checks": checks,
            "page_errors": errors,
            "provider_called": False,
            "records": "actual_failed_provider_experiment_not_simulated",
        },
        ensure_ascii=False,
        indent=2,
    )
)
print(json.dumps({"checks": checks, "page_errors": errors}, ensure_ascii=False))
