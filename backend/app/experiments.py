"""Benchmarks hors serveur HTTP, configuration et dataset figés avant exécution."""

import time
import uuid

from . import db, services
from .evaluation import metrics


def run_benchmark(request):
    from rq import get_current_job

    job = get_current_job()
    started = time.perf_counter()
    dataset = request["dataset"]
    indexes = request["indexes"]
    rows = []
    total = len(dataset) * len(indexes)
    for item in dataset:
        embedding_started = time.perf_counter()
        services.rag.embed([item["question"]], True)
        query_embedding_ms = (time.perf_counter() - embedding_started) * 1000
        for idx in indexes:
            if idx["method"] == "hybrid":
                from .hybrid import search as hybrid_search

                result = hybrid_search(
                    item["question"],
                    idx["mode"],
                    request["top_k"],
                    collections=idx["component_collections"],
                )
            else:
                result = services.search(
                    item["question"],
                    idx["method"],
                    idx["mode"],
                    request["top_k"],
                    collection=idx["collection"],
                )
            expansion_started = time.perf_counter()
            expansion = (
                services.expand_context(result, request.get("context_token_budget", 2500))
                if request.get("retrieval_type") == "hierarchical"
                else None
            )
            expansion_ms = (time.perf_counter() - expansion_started) * 1000 if expansion else 0
            expanded_coverage = (
                metrics(expansion["hits"], item["references"], max(1, len(expansion["hits"])))[
                    "recall_at_k"
                ]
                if expansion
                else None
            )
            rows.append(
                dict(
                    question_id=item["id"],
                    expanded_reference_coverage=expanded_coverage,
                    baseline_context_coverage=metrics(
                        expansion["seed_hits"],
                        item["references"],
                        max(1, len(expansion["seed_hits"])),
                    )["recall_at_k"]
                    if expansion
                    else None,
                    expansion=expansion,
                    expansion_ms=expansion_ms,
                    retrieval_with_expansion_ms=result["latency_ms"] + expansion_ms,
                    seed_context_tokens=sum(h["tokens"] for h in expansion["seed_hits"])
                    if expansion
                    else None,
                    expanded_context_tokens=expansion["tokens"] if expansion else None,
                    method=idx["method"],
                    mode=idx["mode"],
                    index=idx,
                    latency_ms=result["latency_ms"],
                    vector_search_ms=result["vector_search_ms"],
                    query_embedding_ms=query_embedding_ms,
                    hits=result["hits"],
                    **metrics(result["hits"], item["references"], request["top_k"]),
                )
            )
            if job:
                job.meta.update(done=len(rows), total=total, stage="Évaluation du retrieval")
                job.save_meta()
    id = str(uuid.uuid4())
    data = {
        "rows": rows,
        "dataset": dataset,
        "indexes": indexes,
        "top_k": request["top_k"],
        "seconds": time.perf_counter() - started,
        "metric_version": "source-coverage-v3",
        "retrieval_type": request.get("retrieval_type", "vector"),
        "context_token_budget": request.get("context_token_budget", 2500),
        "excluded_question_ids": request.get("excluded_question_ids", []),
        "conclusion": "Résultats descriptifs ; aucun gagnant statistiquement établi.",
    }
    db.save(id, "benchmark", data)
    return dict(id=id, **data)
