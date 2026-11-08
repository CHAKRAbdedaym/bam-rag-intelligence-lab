from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(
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
    page = b.new_page(viewport={"width": 1440, "height": 1000})
    page.on("pageerror", lambda e: print("ERROR", e.stack, flush=True))
    page.on(
        "console",
        lambda m: (
            print("CONSOLE", m.type, m.text[:500], flush=True)
            if m.type == "error"
            else None
        ),
    )
    page.on("requestfailed", lambda r: print("FAILED", r.url, r.failure, flush=True))
    page.goto("http://127.0.0.1:3000", wait_until="networkidle")
    page.locator("aside").get_by_role(
        "button", name="Explorateur documentaire", exact=True
    ).click()
    page.get_by_role("heading", name="Explorateur documentaire", level=1).wait_for()
    page.wait_for_timeout(10000)
    print(page.locator(".pdf-viewer").text_content(), flush=True)
    page.screenshot(path="experiments/pdf-debug.png", full_page=True)
    b.close()
