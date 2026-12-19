"""Rapports calculés depuis les checkpoints réels, HTML échappé et PDF imprimable."""

import html
import json

import pymupdf


def document(title, body):
    return (
        '<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>'
        + html.escape(title)
        + """</title><style>
body {font-family:sans-serif;color:#19372c;max-width:1100px;margin:32px auto;padding:16px;line-height:1.5}table{border-collapse:collapse;width:100%;font-size:12px}td,th{border:1px solid #cad9d0;padding:8px;text-align:left}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:11px}h1,h2{color:#165b46}.notice{padding:16px;background:#eef3ef}
</style></head><body>"""
        + body
        + "</body></html>"
    )


def run_html(run):
    def esc(value):
        return html.escape(str(value))

    result = run.get("result") or {}
    body = "<h1>Analyse multi-agents — BAM</h1><p>" + esc(run["question"]) + "</p>"
    body += (
        '<p class="notice">Statut logiciel : '
        + esc(run["status"])
        + ". Corpus fin 2023 ; aucune certification juridique indépendante.</p>"
    )
    body += "<pre>" + esc(result.get("final_answer", run.get("stop_reason", "En cours"))) + "</pre>"
    body += "<h2>Matrice de décision</h2><table><tr><th>Option</th><th>Conditions</th><th>Avantages</th><th>Risques</th><th>Sources</th></tr>"
    for row in result.get("visual_summary", {}).get("rows", []):
        body += (
            "<tr>"
            + "".join(
                "<td>" + esc(row[key]) + "</td>"
                for key in ["title", "conditions", "advantages", "risks", "source_ids"]
            )
            + "</tr>"
        )
    body += "</table><h2>Preuves originales</h2>"
    for e in run["evidence"]:
        body += (
            "<h3>"
            + esc(e["source_id"])
            + " — page "
            + esc(e["pdf_page_start"])
            + "</h3><pre>"
            + esc(e["source_text"])
            + "</pre>"
        )
    body += "<h2>Chronologie et contrôles</h2>"
    for event in run["events"]:
        body += (
            "<details><summary>"
            + esc(str(event["sequence"]) + " · " + event["event_type"])
            + "</summary><pre>"
            + esc(json.dumps(event, ensure_ascii=False, indent=2))
            + "</pre></details>"
        )
    body += (
        "<h2>Versions</h2><pre>"
        + esc(json.dumps(run["drafts"], ensure_ascii=False, indent=2))
        + "</pre>"
    )
    return document("Analyse multi-agents BAM", body)


def make_pdf(content):
    story = pymupdf.Story(html=content)
    buffer = __import__("io").BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    rect = pymupdf.paper_rect("a4")

    def rectfn(rect_num, filled):
        return rect, rect + (36, 36, -36, -36), None

    story.write(writer, rectfn)
    writer.close()
    return buffer.getvalue()
