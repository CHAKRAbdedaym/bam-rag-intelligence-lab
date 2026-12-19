"""Contrôle en lecture seule du vrai essai après rotation de clé ; aucun appel fournisseur."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

folder = Path("experiments/multiagent")
identity = json.loads((folder / "key-rotation-20261124-start.json").read_text())[
    "run_id"
]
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
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(
        "http://localhost:3000/multiagent?run=" + identity,
        wait_until="domcontentloaded",
    )
    page.get_by_role("status").filter(
        has_text="Réponse disponible, vérifications incomplètes"
    ).wait_for(timeout=60000)
    assert page.get_by_text(
        "Réponse provisoire — vérification incomplète", exact=True
    ).is_visible()
    assert page.get_by_text(
        "Google Gemini est temporairement indisponible.", exact=False
    ).is_visible()
    page.get_by_role("table", name="Matrice de décision").wait_for()
    run = page.request.get(
        "http://localhost:8000/api/v1/multiagent/runs/" + identity
    ).json()
    page.get_by_text(
        f"Consulter les {len(run['evidence'])} sources retrouvées", exact=True
    ).click()
    first = run["evidence"][0]
    page.locator("#proof-" + first["source_id"]).locator("summary").first.click()
    assert (
        page.get_by_role(
            "link",
            name="Consulter la page PDF " + str(first["pdf_page_start"]),
            exact=True,
        )
        .first.get_attribute("href")
        .endswith("#page=" + str(first["pdf_page_start"]))
    )
    page.get_by_text(
        "Voir les vérifications et les détails de l’exécution", exact=True
    ).click()
    for fmt in ["json", "html", "pdf"]:
        response = page.request.get(
            "http://localhost:8000/api/v1/multiagent/runs/"
            + identity
            + "/export?format="
            + fmt
        )
        assert response.ok
        if fmt == "pdf":
            assert response.body().startswith(b"%PDF")
    page.screenshot(
        path=str(folder / "key-rotation-20261124-multiagent.png"), full_page=True
    )
    page.reload(wait_until="domcontentloaded")
    page.get_by_role("table", name="Matrice de décision").wait_for(timeout=60000)
    for width in [390, 768, 1440]:
        page.set_viewport_size({"width": width, "height": 950})
        page.wait_for_function(
            "document.documentElement.scrollWidth <= window.innerWidth"
        )
    assert not errors, errors
    browser.close()
(folder / "key-rotation-20261124-browser.json").write_text(
    json.dumps(
        {
            "run_id": identity,
            "provider_called_by_browser_test": False,
            "actual_stored_provider_run": True,
            "partial_answer_marked": True,
            "provider_error_visible": True,
            "pdf_links": True,
            "exports": ["json", "html", "pdf"],
            "reload": True,
            "viewports": [390, 768, 1440],
            "page_errors": errors,
            "legally_validated": False,
        },
        ensure_ascii=False,
        indent=2,
    )
)
print(
    "Chromium : résultat provisoire réel et erreur fournisseur, liens PDF, exports, rechargement et responsive vérifiés ; aucune nouvelle génération."
)
