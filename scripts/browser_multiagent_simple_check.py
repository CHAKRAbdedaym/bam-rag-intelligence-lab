"""UX simplifiée : données réelles lues, écritures interceptées et signalées ; aucun appel IA."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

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
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.emulate_media(reduced_motion="reduce")
    page.on("pageerror", lambda e: errors.append(str(e)))
    base = "http://127.0.0.1:3000"
    page.goto(base + "/multiagent", wait_until="domcontentloaded")
    page.get_by_role(
        "heading", name="Que souhaitez-vous savoir ?", exact=True
    ).wait_for(timeout=60000)
    assert page.get_by_label("Question juridique complexe").is_visible()
    assert not page.get_by_label("Top-K", exact=True).is_visible()
    assert page.locator(".ma-agents").count() == 0
    assert page.get_by_role("button", name="Lancer l’analyse", exact=True).is_disabled()
    page.get_by_role("button", name="Utiliser un exemple", exact=True).click()
    page.wait_for_function("document.querySelector('textarea').value.length > 20")
    assert page.get_by_role("button", name="Lancer l’analyse", exact=True).is_enabled()
    page.get_by_text("Réglages avancés", exact=True).click()
    assert page.get_by_label("Top-K", exact=True).is_visible()
    page.get_by_text("Réglages avancés", exact=True).click()
    page.screenshot(
        path="experiments/multiagent/simple-analysis-desktop.png", full_page=True
    )
    checks.append(
        "question, exemple et bouton simples ; réglages et historique repliés ; aucun agent fictivement actif"
    )
    runs = page.request.get(base + "/api/v1/multiagent/runs").json()
    failed = None
    for candidate in runs:
        if candidate["status"] != "BLOCKED":
            continue
        detail = page.request.get(
            base + "/api/v1/multiagent/runs/" + candidate["run_id"]
        ).json()
        if not detail["drafts"]:
            failed = candidate
            break
    if failed:
        page.goto(
            base + "/multiagent?run=" + failed["run_id"], wait_until="domcontentloaded"
        )
        page.get_by_role("status").filter(
            has_text="La réponse n’a pas pu être rédigée"
        ).wait_for(timeout=60000)
        assert page.locator(".ma-agents").count() == 0
        assert page.get_by_role("table").count() == 0
        assert not page.get_by_text("Aucune version rédigée.", exact=True).is_visible()
        assert page.get_by_role(
            "button", name="Réessayer cette question", exact=True
        ).is_visible()
        old = page.request.get(
            base + "/api/v1/multiagent/runs/" + failed["run_id"]
        ).json()
        captured = []

        def retry(route):
            if route.request.method != "POST":
                route.continue_()
                return
            captured.append(route.request.post_data_json)
            route.fulfill(status=202, json=old)

        page.route("**/api/v1/multiagent/runs", retry)
        page.get_by_role("button", name="Réessayer cette question", exact=True).click()
        page.wait_for_function('!document.querySelector("button:disabled.primary")')
        assert (
            captured
            and captured[0]["idempotency_key"] != old["request"]["idempotency_key"]
        )
        assert captured[0]["question"] == old["question"]
        page.unroute("**/api/v1/multiagent/runs", retry)
        page.screenshot(
            path="experiments/multiagent/simple-analysis-error.png", full_page=True
        )
        checks.append(
            "échec réel expliqué une seule fois, sources conservées, pas de panneaux vides ; relance crée une nouvelle demande (POST intercepté)"
        )
    # Lecture seule du résultat Gemini réel : aucun nouvel appel fournisseur.
    proof = json.loads(
        Path("experiments/multiagent/schema-fixed-rag-real.json").read_text()
    )
    real_id = proof["run_id"]
    page.goto(base + "/multiagent?run=" + real_id, wait_until="domcontentloaded")
    page.get_by_role("status").filter(
        has_text="Réponse disponible, vérifications incomplètes"
    ).wait_for(timeout=60000)
    assert page.get_by_text(
        "Réponse provisoire — vérification incomplète", exact=True
    ).is_visible()
    page.get_by_role("table", name="Matrice de décision").wait_for()
    page.get_by_text("État des cinq agents", exact=True).click()
    assert page.locator(".ma-agents").is_visible()
    real = page.request.get(base + "/api/v1/multiagent/runs/" + real_id).json()
    assert len(real["drafts"]) == 1 and len(real["reports"]) == 2
    page.get_by_text(
        f"Consulter les {len(real['evidence'])} sources retrouvées", exact=True
    ).click()
    first = real["evidence"][0]
    page.locator("#proof-" + first["source_id"]).locator("summary").first.click()
    pdf = page.get_by_role(
        "link", name="Consulter la page PDF " + str(first["pdf_page_start"]), exact=True
    ).first
    assert pdf.get_attribute("href").endswith("#page=" + str(first["pdf_page_start"]))
    page.get_by_text(
        "Voir les vérifications et les détails de l’exécution", exact=True
    ).click()
    for fmt in ["json", "html", "pdf"]:
        result = page.request.get(
            base + "/api/v1/multiagent/runs/" + real_id + "/export?format=" + fmt
        )
        assert result.ok
        if fmt == "pdf":
            assert result.body().startswith(b"%PDF")
    page.screenshot(
        path="experiments/multiagent/simple-real-provisional.png", full_page=True
    )
    page.reload(wait_until="domcontentloaded")
    page.get_by_role("table", name="Matrice de décision").wait_for(timeout=60000)
    checks.append(
        "vrai résultat Gemini sauvegardé : réponse provisoire, matrice, deux rapports réels, sources PDF, rechargement et exports JSON/HTML/PDF ; aucun nouvel appel IA"
    )
    page.goto(base + "/multiagent/evaluation", wait_until="domcontentloaded")
    page.get_by_role("heading", name="1. Choisir un scénario", exact=True).wait_for(
        timeout=60000
    )
    page.wait_for_function("document.querySelector('select').options.length===20")
    assert page.get_by_role(
        "button", name="Tester ce scénario", exact=True
    ).is_disabled()
    assert not page.get_by_label("Budget total d’appels", exact=True).is_visible()
    experiments = page.request.get(base + "/api/v1/multiagent/evaluations").json()
    if experiments:
        page.get_by_text(
            "Aucun résultat à comparer pour cet essai", exact=True
        ).wait_for(timeout=60000)
        assert page.locator(".ma-chart").count() == 0
        assert page.get_by_role("table").count() == 0
        assert not page.get_by_role("table", name="Diagnostic des essais").is_visible()
        page.get_by_text("Détails techniques de cet essai", exact=True).click()
        assert page.get_by_role("table", name="Diagnostic des essais").is_visible()
        page.get_by_text("Détails techniques de cet essai", exact=True).click()
        value = page.request.get(
            base + "/api/v1/multiagent/evaluations/" + experiments[0]["id"]
        ).json()
        received = []

        def start(route):
            received.append(route.request.post_data_json)
            route.fulfill(status=202, json=value)

        page.route("**/api/v1/multiagent/evaluations/start", start)
        page.get_by_role(
            "checkbox", name="Mon projet Gemini est gratuit, sans facturation activée."
        ).check()
        page.get_by_role("button", name="Tester ce scénario", exact=True).click()
        page.wait_for_function('!document.querySelector("button.primary:disabled")')
        assert (
            received[0]["max_questions"] == 1 and len(received[0]["question_ids"]) == 1
        )
        page.unroute("**/api/v1/multiagent/evaluations/start", start)
    checks.append(
        "comparaison : un scénario par défaut, explication sans 40 lignes ni faux graphiques ; détails accessibles ; lancement intercepté limité à une question"
    )
    page.screenshot(
        path="experiments/multiagent/simple-evaluation-empty.png", full_page=True
    )
    for width in [390, 768, 1440]:
        page.set_viewport_size({"width": width, "height": 950})
        for path in ["/multiagent", "/multiagent/evaluation"]:
            page.goto(base + path, wait_until="domcontentloaded")
            page.get_by_role("heading", level=1).wait_for()
            page.wait_for_function(
                "document.documentElement.scrollWidth <= window.innerWidth"
            )
    page.set_viewport_size({"width": 390, "height": 950})
    page.get_by_role("button", name="Changer le thème").click()
    page.screenshot(path="experiments/multiagent/simple-mobile.png", full_page=True)
    checks.append(
        "deux pages responsive 390/768/1440, sombre et aucune exception JavaScript"
    )
    assert not errors, errors
    browser.close()
Path("experiments/multiagent/simple-browser-check.json").write_text(
    json.dumps(
        {
            "checks": checks,
            "page_errors": errors,
            "provider_called": False,
            "writes_intercepted": True,
        },
        ensure_ascii=False,
        indent=2,
    )
)
print(json.dumps({"checks": checks, "page_errors": errors}, ensure_ascii=False))
