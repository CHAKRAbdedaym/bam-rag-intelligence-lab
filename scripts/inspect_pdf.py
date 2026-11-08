"""Contrôle réel de l'extraction, sans indexation ni appel distant."""

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.rag import extract, hierarchy, stable
from app import db
from app.services import pdf

pages = extract(pdf())
document_id = stable(pdf().read_bytes().hex())
nodes = hierarchy(pages, document_id)
processed = Path("data/processed")
processed.mkdir(exist_ok=True)
(processed / "pages.json").write_text(json.dumps(pages, ensure_ascii=False))
db.save(
    document_id,
    "document",
    {
        "name": pdf().name,
        "pages": len(pages),
        "processed_pages": len(pages),
        "version": "fin-2023",
        "status": "extracted",
    },
)
with db.Session.begin() as session:
    for node in nodes:
        session.merge(
            db.Record(
                id=node["id"], kind="node", data=dict(node, document_id=document_id)
            )
        )
report = {
    "pages": len(pages),
    "empty_pages": [p["page"] for p in pages if p["empty"]],
    "characters": sum(len(p["text"]) for p in pages),
    "nodes": len(nodes),
    "samples": [
        {k: p[k] for k in ("page", "empty")} | {"preview": p["text"][:400]}
        for p in [pages[0], pages[100], pages[600], pages[-1]]
    ],
}
Path("experiments/extraction-audit.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2)
)
print(json.dumps({k: v for k, v in report.items() if k != "samples"}))
