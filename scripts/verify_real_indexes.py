"""Vérification sur index réels, aucun embedding simulé."""

import argparse, sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import services, db
from app.experiments import run_benchmark

if Path("experiments/INDEX_AUDIT_HOLD").exists():
    raise RuntimeError("Audit des métadonnées à terminer avant benchmark")
parser = argparse.ArgumentParser()
parser.add_argument('--pages', type=int)
args = parser.parse_args()
indexes = services.active_indexes(db.listing("index"))
assert len(indexes) == 6, 'Six configurations cohérentes sont nécessaires'
if args.pages is not None:
    assert all(i['pages'] == args.pages for i in indexes), 'Périmètre de pages inattendu'
pages = json.loads((services.DATA / "processed" / "pages.json").read_text())
selected = []
results = {}
for method in ["fixed", "recursive", "semantic"]:
    for mode in ["baseline", "contextualized"]:
        idx = next(i for i in indexes if i["method"] == method and i["mode"] == mode)
        selected.append(idx)
        count = services.qdrant().count(idx["collection"], exact=True).count
        assert count == idx["count"] and count > 0
        result = services.search(
            "Quel est l’objectif principal de Bank Al-Maghrib ?", method, mode, collection=idx["collection"]
        )
        assert result["hits"] and all(
            h["document_id"] == idx["document_id"] for h in result["hits"]
        )
        for hit in result["hits"]:
            reconstructed = "".join(
                pages[s["page"] - 1]["text"][s["start"] : s["end"]]
                for s in hit["source_offsets"]
            )
            assert reconstructed == hit["source_text"]
        results[method + "_" + mode] = dict(
            collection=idx["collection"],
            indexed_pages=idx["pages"],
            chunks=count,
            latency_ms=result["latency_ms"],
            pages=[h["pdf_page_start"] for h in result["hits"]],
        )
from audit_real_provenance import audit

limit = min(i["pages"] for i in selected)
provenance = dict(indexes=audit(selected, pages), all_source_offsets_checked=True, disk_cost_measured=False)
Path(f"experiments/provenance-audit-{limit}-pages.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2))
questions = {
    q["question"]: q
    for q in db.listing("question")
    if q["validated"]
    and q["references"]
    and all(r["page"] <= limit and r.get("document_id")==selected[0]["document_id"] for r in q["references"])
}
assert questions
benchmark = run_benchmark(
    dict(dataset=list(questions.values()), indexes=selected, top_k=5)
)
hierarchical_benchmark = None
if limit == 1268:
    hierarchical_benchmark = run_benchmark(
        dict(dataset=list(questions.values()), indexes=selected, top_k=5,
             retrieval_type="hierarchical", context_token_budget=2500)
    )
Path("experiments/real-index-verification.json").write_text(
    json.dumps(
        dict(indexes=results, benchmark_id=benchmark["id"], questions=len(questions),
             hierarchical_benchmark_id=hierarchical_benchmark["id"] if hierarchical_benchmark else None),
        ensure_ascii=False,
        indent=2,
    )
)
print("Six index vérifiés ; benchmark", benchmark["id"], flush=True)
if hierarchical_benchmark:
    from write_scientific_results import write_results
    write_results(benchmark, hierarchical_benchmark, provenance)
    print('Rapports scientifiques complets générés à partir des mesures réelles.', flush=True)
