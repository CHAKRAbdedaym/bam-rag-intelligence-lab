"""Enrichit les données extraites sans changer un seul caractère de source."""

import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import pymupdf
from app import db, rag
from app.services import DATA, pdf

cache = DATA / "processed" / "pages.json"
pages = json.loads(cache.read_text())
source_id = rag.stable(pdf().read_bytes().hex())
with pymupdf.open(pdf()) as document:
    assert len(document) == len(pages)
    for p in pages:
        p["article_labels"] = rag.article_labels(document[p["page"] - 1])
nodes = rag.hierarchy(pages, source_id)
with db.Session.begin() as session:
    for n in nodes:
        session.merge(
            db.Record(
                id=n["id"],
                kind="node",
                data=dict(n, document_id=source_id, hierarchy_version="font-aware-v2"),
            )
        )
temporary = cache.with_suffix(".tmp")
temporary.write_text(json.dumps(pages, ensure_ascii=False))
temporary.replace(cache)
(DATA / "processed" / "manifest.json").write_text(
    json.dumps(
        {
            "document_id": source_id,
            "pages": len(pages),
            "hierarchy_version": "font-aware-v2",
        }
    )
)
report = {
    "nodes": len(nodes),
    "parts": len([n for n in nodes if n["type"] == "partie"]),
    "articles": len([n for n in nodes if n["type"] == "article"]),
    "ambiguous_article_numbers": len(
        [n for n in nodes if n["type"] == "article" and n["article_number"] is None]
    ),
    "source_text_changed": False,
}
Path("experiments/hierarchy-v2-audit.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report))
