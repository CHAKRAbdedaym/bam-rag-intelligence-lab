"""Notes conventionnelles issues exclusivement de métriques par passages source."""

import json
import math
from collections import defaultdict

from . import db, services
from .evaluation import metrics

WEIGHTS = {"ndcg": 0.35, "recall_at_k": 0.30, "precision_at_k": 0.20, "mrr": 0.15}
NOTICE = "Pondération conventionnelle, pas une norme universelle. Références relues par agent, sans validation humaine indépendante. Classement descriptif, aucun gagnant universel."


def score(values, weights=None):
    weights = weights or WEIGHTS
    if (
        set(weights) != set(WEIGHTS)
        or not math.isclose(sum(weights.values()), 1)
        or any(w < 0 for w in weights.values())
    ):
        raise ValueError("Les poids scientifiques doivent être positifs et totaliser 1.")
    if any(values.get(k) is None for k in weights):
        return None
    if any(not math.isfinite(values[k]) or not 0 <= values[k] <= 1 for k in weights):
        raise ValueError("Métrique hors de [0, 1].")
    return 100 * sum(values[k] * w for k, w in weights.items())


def fingerprint(dataset):
    return json.dumps(
        sorted(
            (q["id"], q.get("question", ""), json.dumps(q["references"], sort_keys=True))
            for q in dataset
        ),
        sort_keys=True,
    )


def ranking():
    """Ne réutilise que des cohortes/datasets/métriques identiques aux index actifs."""
    indexes = services.active_indexes(db.listing("index"))
    active = {(i["method"], i["mode"]): i["collection"] for i in indexes}
    benchmarks = [
        b
        for b in db.listing("benchmark")
        if b.get("retrieval_type", "vector") == "vector"
        and b.get("top_k") == 5
        and b.get("metric_version") == "source-coverage-v3"
    ]
    benchmarks.sort(key=lambda b: len(b.get("dataset", [])), reverse=True)
    baseline = None
    for b in benchmarks:
        original = [r for r in b["rows"] if r["method"] != "hybrid"]
        if len({(r["method"], r["mode"]) for r in original}) == 6 and all(
            r["index"]["collection"] == active.get((r["method"], r["mode"])) for r in original
        ):
            baseline = b
            break
    if baseline is None:
        return {
            "rows": [],
            "weights": WEIGHTS,
            "notice": NOTICE,
            "status": "Aucun benchmark complet compatible disponible.",
        }
    rows = list(baseline["rows"])
    ids = [baseline["id"]]
    for b in benchmarks:
        if fingerprint(b.get("dataset", [])) != fingerprint(baseline["dataset"]):
            continue
        hybrid = [r for r in b["rows"] if r["method"] == "hybrid"]
        if len(hybrid) != 2 * len(baseline["dataset"]):
            continue
        from .hybrid import POLICY

        if all(
            r["index"].get("component_collections")
            == {m: active.get((m, r["mode"])) for m in ("fixed", "recursive", "semantic")}
            and r["index"].get("fusion_policy") == POLICY
            for r in hybrid
        ):
            rows = [r for r in rows if r["method"] != "hybrid"] + hybrid
            ids.append(b["id"])
            break
    groups = defaultdict(list)
    for r in rows:
        groups[(r["method"], r["mode"])].append(r)
    result = []
    for (method, mode), group in groups.items():
        if len({r["question_id"] for r in group}) != len(baseline["dataset"]):
            continue
        avg = {k: sum(r[k] for r in group) / len(group) for k in [*WEIGHTS, "latency_ms"]}
        result.append(dict(method=method, mode=mode, questions=len(group), score=score(avg), **avg))
    return {
        "rows": sorted(result, key=lambda r: (r["mode"], -r["score"], r["method"])),
        "weights": WEIGHTS,
        "notice": NOTICE,
        "benchmark_ids": list(dict.fromkeys(ids)),
        "top_k": 5,
        "metric_version": "source-coverage-v3",
        "annotation_status": "agent-reviewed",
        "status": "Mesures compatibles ; latences historiques et nouvelles mesurées à des moments différents.",
    }


def question_scores(question, results, top_k, filters=None):
    match = next(
        (
            q
            for q in db.listing("question")
            if q.get("validated")
            and q.get("references")
            and " ".join(q["question"].casefold().split()) == " ".join(question.casefold().split())
        ),
        None,
    )
    out = {}
    for method, result in results.items():
        refs = (
            match["references"]
            if match
            and all(
                r.get("document_id") == result["index"]["document_id"] for r in match["references"]
            )
            else None
        )
        values = metrics(result["hits"], refs, 5) if refs and top_k == 5 else None
        out[method] = {
            "score": score(values) if values else None,
            "metrics": values,
            "question_id": match["id"] if refs else None,
        }
    return {
        "question": out,
        "notice": NOTICE,
        "weights": WEIGHTS,
        "unavailable_reason": "Score scientifique de cette question indisponible sans références de validation (ou si Top-K diffère de 5).",
        "historical": ranking()
        if top_k == 5 and not filters
        else {"rows": [], "notice": "Configuration différente du benchmark historique."},
    }
