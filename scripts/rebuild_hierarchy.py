import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import rag, db
from app.services import DATA, pdf

pages = json.loads((DATA / "processed" / "pages.json").read_text())
id = rag.stable(pdf().read_bytes().hex())
nodes = rag.hierarchy(pages, id)
valid = {n["id"] for n in nodes}
with db.Session.begin() as s:
    for old in s.query(db.Record).filter_by(kind="node"):
        if old.data.get("document_id") == id and old.id not in valid:
            old.kind = "node_archived"
    for n in nodes:
        s.merge(
            db.Record(
                id=n["id"],
                kind="node",
                data=dict(n, document_id=id, hierarchy_version="legal-headings-v3"),
            )
        )
report = dict(
    nodes=len(nodes),
    parts=[
        dict(title=n["title"], page=n["page_start"])
        for n in nodes
        if n["type"] == "partie"
    ],
    articles=len([n for n in nodes if n["type"] == "article"]),
    source_text_changed=False,
)
Path("experiments/hierarchy-v3-audit.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2)
)
print(json.dumps(report, ensure_ascii=False))
