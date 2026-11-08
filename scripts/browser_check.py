import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path("experiments")
errors = []
checks = []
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
    page.on(
        "pageerror",
        lambda e: (errors.append(str(e)), print("PAGEERROR", str(e), flush=True)),
    )
    page.goto("http://localhost:3000", wait_until="domcontentloaded", timeout=90000)
    page.get_by_role("heading", name="Tableau de bord", exact=True, level=1).wait_for()
    page.get_by_text("opérationnel", exact=True).first.wait_for(timeout=60000)
    page.screenshot(path=str(root / "dashboard-desktop.png"), full_page=True)
    checks.append("dashboard")
    for label in [
        "Découpage fixe",
        "Découpage récursif",
        "Découpage sémantique",
        "Comparaison",
        "Explorateur documentaire",
        "Évaluation scientifique",
        "Paramètres",
    ]:
        page.locator("aside").get_by_role("button", name=label, exact=True).click()
        print("HEADINGS", page.locator("h1").all_text_contents(), flush=True)
        page.get_by_role("heading", name=label, exact=True, level=1).wait_for()
        checks.append(label)
        print(label, flush=True)
    page.locator("aside").get_by_role(
        "button", name="Découpage fixe", exact=True
    ).click()
    page.get_by_label("Votre question en français").fill("Quelles obligations ?")
    page.get_by_role("button", name="Rechercher les passages", exact=True).click()
    status = page.request.get("http://localhost:8000/api/v1/status").json()
    if any(i.get("active") and i["method"] == "fixed" and i["mode"] == "baseline" for i in status["indexes"]):
        page.locator("button.source").first.wait_for(timeout=120000)
        checks.append("retrieval réel sur index actif")
    else:
        page.get_by_role("alert").filter(has_text="Index absent").wait_for()
        checks.append("index absent")
    for width in [768, 390]:
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_function("document.documentElement.scrollWidth <= window.innerWidth", timeout=5000)
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth"
        ), "Débordement horizontal"
        page.screenshot(path=str(root / f"interface-{width}.png"), full_page=True)
        checks.append(f"responsive {width}")
    browser.close()
assert not errors, errors
(root / "browser-check.json").write_text(
    json.dumps({"checks": checks, "page_errors": errors}, ensure_ascii=False, indent=2)
)
print(json.dumps({"checks": len(checks), "page_errors": errors}))
