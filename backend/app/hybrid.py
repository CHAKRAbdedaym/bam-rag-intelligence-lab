"""Ensemble des trois segmentations, sans nouvel index ni modification du corpus."""

import math
import time

METHODS = ("fixed", "recursive", "semantic")
POLICY = {
    "version": "rrf-source-v1",
    "rrf_k": 60,
    "overlap_threshold": 0.7,
    "context_budget": 4000,
    "weights": dict.fromkeys(METHODS, 1.0),
    "candidate_depth": "top_k par méthode",
}


def ensemble_index(indexes, rrf_k=60, weights=None):
    base = {
        key: value
        for key, value in indexes[0].items()
        if key
        not in {"token_distribution", "seconds", "chunking_seconds", "cache_policy", "indexed_at"}
    }
    return dict(
        base,
        method="hybrid",
        count=0,
        physical_index=False,
        collection="ensemble:" + ":".join(i["collection"] for i in indexes),
        component_collections={i["method"]: i["collection"] for i in indexes},
        fusion_policy=dict(POLICY, rrf_k=rrf_k, weights=weights or POLICY["weights"]),
    )


def compatible_indexes(indexes):
    fields = (
        "document_id",
        "pages",
        "model",
        "model_revision",
        "dimension",
        "hierarchy_version",
        "embedding_policy",
        "size",
        "overlap",
        "chunking_version",
        "mode",
    )
    if len({tuple(i.get(k) for k in fields) for i in indexes}) != 1:
        raise ValueError("Hybrid : index incompatibles (corpus, modèle, version ou mode).")


def equivalent(a, b, threshold=0.7):
    if a.get("document_id") != b.get("document_id"):
        return False
    for key in ("legal_text_id", "article_number"):
        if a.get(key) is not None and b.get(key) is not None and a[key] != b[key]:
            return False

    def intervals(hit):
        pages = {}
        for s in hit["source_offsets"]:
            pages.setdefault(s["page"], []).append((s["start"], s["end"]))
        result = {}
        for page, spans in pages.items():
            merged = []
            for left, right in sorted(spans):
                if merged and left <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                else:
                    merged.append((left, right))
            result[page] = merged
        return result

    aa, bb = intervals(a), intervals(b)
    size = max(
        sum(right - left for ss in aa.values() for left, right in ss),
        sum(right - left for ss in bb.values() for left, right in ss),
    )
    intersection = sum(
        max(0, min(ar, br) - max(al, bl))
        for p, ss in aa.items()
        for al, ar in ss
        for bl, br in bb.get(p, [])
    )
    return size > 0 and intersection / size >= threshold


def fuse(rankings, top_k=5, rrf_k=60, weights=None, token_budget=4000):
    if not 1 <= top_k <= 20 or rrf_k < 1 or token_budget < 1:
        raise ValueError("Configuration RRF invalide")
    weights = weights or POLICY["weights"]
    if (
        set(rankings) != set(METHODS)
        or set(weights) != set(METHODS)
        or any(not math.isfinite(v) or v <= 0 for v in weights.values())
    ):
        raise ValueError("Hybrid exige trois classements et trois poids positifs.")
    groups = []
    for method in METHODS:
        for rank, hit in enumerate(rankings[method], 1):
            group = next((g for g in groups if equivalent(g["hit"], hit)), None)
            if group is None:
                group = {"hit": hit, "provenance": [], "ranks": {}}
                groups.append(group)
            group["provenance"].append(
                {
                    "chunk_id": hit["id"],
                    "method": method,
                    "rank": rank,
                    "cosine_score": hit["score"],
                    "source_offsets": hit["source_offsets"],
                }
            )
            group["ranks"].setdefault(method, rank)
    for g in groups:
        g["rrf_score"] = sum(weights[m] / (rrf_k + r) for m, r in g["ranks"].items())
    groups.sort(key=lambda g: (-g["rrf_score"], g["hit"]["id"]))
    selected = []
    tokens = 0
    for g in groups:
        h = g["hit"]
        if tokens + h["tokens"] + 16 > token_budget:
            continue
        if any(equivalent(h, s) for s in selected):
            continue
        selected.append(
            dict(
                h,
                score=g["rrf_score"],
                rrf_score=g["rrf_score"],
                score_type="rrf",
                provenance=g["provenance"],
                method_ranks=g["ranks"],
                rank=len(selected) + 1,
            )
        )
        tokens += h["tokens"] + 16
        if len(selected) == top_k:
            break
    return selected


def search(
    question, mode="baseline", top_k=5, filters=None, collections=None, rrf_k=60, weights=None
):
    from . import db, services

    started = time.perf_counter()
    available = db.listing("index")
    available = available if collections else services.active_indexes(available)
    indexes = []
    for method in METHODS:
        found = [
            i
            for i in available
            if i["method"] == method
            and i["mode"] == mode
            and i["status"] == "ready"
            and (not collections or i["collection"] == collections.get(method))
        ]
        if not found:
            raise ValueError(
                f"Hybrid indisponible : index {method}/{mode} absent. Les trois collections sont obligatoires."
            )
        indexes.append(found[0])
    compatible_indexes(indexes)
    embedding_started = time.perf_counter()
    vector = services.rag.embed([question], True)[0].tolist()
    embedding_ms = (time.perf_counter() - embedding_started) * 1000
    results = {
        i["method"]: services.search(
            question,
            i["method"],
            mode,
            top_k,
            filters,
            collection=i["collection"],
            query_vector=vector,
        )
        for i in indexes
    }
    hits = fuse({m: r["hits"] for m, r in results.items()}, top_k, rrf_k, weights)
    return {
        "hits": hits,
        "latency_ms": (time.perf_counter() - started) * 1000,
        "embedding_ms": embedding_ms,
        "vector_search_ms": sum(r["vector_search_ms"] for r in results.values()),
        "index": ensemble_index(indexes, rrf_k, weights),
        "fusion_policy": dict(POLICY, rrf_k=rrf_k, weights=weights or POLICY["weights"]),
    }
