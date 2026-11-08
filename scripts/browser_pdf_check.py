import json
from pathlib import Path
from playwright.sync_api import sync_playwright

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
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:3000", wait_until="domcontentloaded")
    page.get_by_text("opérationnel", exact=True).first.wait_for(timeout=60000)
    page.locator("aside").get_by_role(
        "button", name="Explorateur documentaire", exact=True
    ).click()
    page.get_by_role(
        "heading", name="Explorateur documentaire", level=1, exact=True
    ).wait_for()
    page.get_by_label("Page", exact=True).fill("21")
    page.get_by_role(
        "button", name="Charger le texte et les offsets", exact=True
    ).click()
    page.locator(".react-pdf__Page canvas").wait_for(timeout=120000)
    page.wait_for_function(
        "document.querySelector('.react-pdf__Page__textContent')?.textContent.includes('Rabat')",
        timeout=60000,
    )
    page.get_by_label("Mots-clés du document").fill("stabilité des prix")
    page.get_by_role("button", name="Chercher dans le corpus", exact=True).click()
    page.locator("button.source").first.wait_for(timeout=60000)
    page.screenshot(path="experiments/explorer-pdf.png", full_page=True)
    assert not errors, errors
    Path("experiments/browser-pdf-check.json").write_text(
        json.dumps(
            {
                "pdfjs_page": 21,
                "text_layer_contains": "Rabat",
                "keyword_search": True,
                "page_errors": errors,
            },
            indent=2,
        )
    )
    browser.close()
print("PDF.js page 21, texte source et recherche : validés")
