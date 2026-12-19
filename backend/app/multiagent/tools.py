"""Outils bornés : index existants, voisinage et preuve exacte sur le cache PDF maître."""

import json
from functools import lru_cache

from .. import db, rag, services


@lru_cache(maxsize=1)
def source_pages():
    path = services.DATA / "processed" / "pages.json"
    value = json.loads(path.read_text())
    return {int(p["page"]): p["text"] for p in value}


def verify_source(hit):
    spans = hit.get("source_offsets", [])
    pages = source_pages()
    if not spans or not hit.get("document_id"):
        return False
    try:
        if any(not (0 <= s["start"] < s["end"] <= len(pages[s["page"]])) for s in spans):
            return False
        return (
            "".join(pages[s["page"]][s["start"] : s["end"]] for s in spans) == hit["source_text"]
            and min(s["page"] for s in spans) == hit["pdf_page_start"]
            and max(s["page"] for s in spans) == hit["pdf_page_end"]
        )
    except (KeyError, TypeError):
        return False


def retrieve(question, request, filters=None):
    return services.search(
        question=question,
        method=request["selected_retrieval_method"],
        mode=request["selected_context_mode"],
        top_k=request["top_k"],
        filters=filters,
    )


def neighbors(hit, limit=2):
    """Lecture d'articles voisins dans le même texte juridique, sans index supplémentaire."""
    parent = db.get(hit.get("parent_id", ""))
    if not parent or not hit.get("legal_text_id"):
        return []
    nodes = sorted(
        (
            n
            for n in db.listing("node")
            if n.get("parent_id") == parent.get("parent_id") and n.get("type") == "article"
        ),
        key=lambda n: (n["page_start"], n["offset"]),
    )
    position = next((i for i, n in enumerate(nodes) if n["id"] == parent.get("id")), None)
    return nodes[max(0, position - 1) : position + limit] if position is not None else []


def add_evidence(run, result, origin):
    additions = []
    existing = {e["chunk_id"] for e in run["evidence"]}
    for hit in result["hits"]:
        if hit["id"] in existing:
            continue
        if not verify_source(hit):
            raise ValueError("Provenance d’un passage impossible à vérifier ; source refusée.")
        evidence = dict(
            hit,
            source_id="E" + rag.stable(hit["document_id"] + ":" + hit["id"])[:16],
            chunk_id=hit["id"],
            retrieval_method=result["index"]["method"],
            index_version={
                k: v for k, v in result["index"].items() if k not in {"token_distribution"}
            },
            discovered_by=origin,
            provenance_verified=True,
        )
        run["evidence"].append(evidence)
        existing.add(hit["id"])
        additions.append(evidence["source_id"])
    return additions


def evidence_context(evidence, budget):
    """Aucun extrait juridique tronqué ; les passages hors budget sont explicitement exclus."""
    used, tokens, omitted = [], 0, []
    for evidence_item in evidence:
        item = {
            k: evidence_item.get(k)
            for k in [
                "source_id",
                "source_text",
                "document_id",
                "pdf_page_start",
                "pdf_page_end",
                "article_number",
                "legal_text_reference",
                "legal_text_id",
                "section_id",
                "hierarchy_path",
                "context_description",
            ]
        }
        cost = len(
            rag.tokenizer()(json.dumps(item, ensure_ascii=False), add_special_tokens=False)[
                "input_ids"
            ]
        )
        if tokens + cost <= budget:
            used.append(item)
            tokens += cost
        else:
            omitted.append(evidence_item["source_id"])
    return used, tokens, omitted


class RetrievalUnavailable(RuntimeError):
    pass


async def retrieve_async(question, request, filters=None):
    import os

    import httpx

    base = os.getenv(
        "MULTIAGENT_API_URL",
        "http://backend:8000" if os.getenv("DATA_DIR") == "/app/data" else "http://127.0.0.1:8000",
    )
    try:
        async with httpx.AsyncClient(timeout=65) as client:
            response = await client.post(
                base + "/api/v1/retrieval",
                json={
                    "question": question[:4000],
                    "method": request["selected_retrieval_method"],
                    "mode": request["selected_context_mode"],
                    "top_k": request["top_k"],
                    "filters": filters,
                },
            )
            if response.status_code != 200:
                raise RetrievalUnavailable(
                    "Recherche documentaire indisponible : HTTP " + str(response.status_code)
                )
            return response.json()
    except httpx.HTTPError:
        raise RetrievalUnavailable("Connexion au moteur documentaire interrompue.") from None
