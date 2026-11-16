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


def reference_details(question, document_id):
    """Passages exacts du cache maître, sans réextraction PDF ni référence inventée."""
    pages = {}
    cache = services.DATA / "processed"
    if (cache / "manifest.json").exists() and (cache / "pages.json").exists():
        manifest = json.loads((cache / "manifest.json").read_text())
        if manifest.get("document_id") == document_id:
            pages = {p["page"]: p["text"] for p in json.loads((cache / "pages.json").read_text())}
    nodes = [n for n in db.listing("node") if n.get("document_id") == document_id]
    by_id = {n["id"]: n for n in nodes}
    result = []
    for ref in question["references"]:
        text = pages.get(ref["page"], "")
        valid = 0 <= ref["start"] < ref["end"] <= len(text)
        covering = [
            n
            for n in nodes
            if n.get("page_start", 0) <= ref["page"] <= n.get("page_end", 0)
            and (n.get("offset", 0) if ref["page"] == n.get("page_start") else 0) <= ref["start"]
            and ref["end"]
            <= (n.get("offset_end", len(text)) if ref["page"] == n.get("page_end") else len(text))
        ]
        node = max(covering, key=lambda n: n.get("level", 0), default={})
        article = node.get("article_number")
        legal = None
        title = None
        seen = set()
        parent = node
        while parent and parent.get("id") not in seen:
            seen.add(parent.get("id"))
            article = article or parent.get("article_number")
            if not legal and parent.get("legal_reference"):
                legal, title = parent["legal_reference"], parent.get("title")
            parent = by_id.get(parent.get("parent_id"))
        result.append(
            dict(
                ref,
                text=text[ref["start"] : ref["end"]] if valid else None,
                source_verified=valid,
                article_number=article,
                legal_text_reference=legal,
                legal_text_title=title,
                hierarchy_path=node.get("hierarchy_path", []),
            )
        )
    return result


def question_metrics(hits, references, top_k):
    # Conserver les rangs originaux : un doublon occupe son rang mais n'ajoute pas de gain.
    refs = list(
        {(r.get("document_id"), r["page"], r["start"], r["end"]): r for r in references}.values()
    )
    result = metrics(hits, refs, top_k)
    result["chunk_precision_at_k"] = result["precision_at_k"]
    result["precision_at_k"] = result["novelty_precision_at_k"]
    result["first_relevant_rank"] = round(1 / result["mrr"]) if result["mrr"] else None
    return result


def question_scores(
    question, results, top_k, filters=None, reference_question_id=None, reference_confirmed=False
):
    questions = db.listing("question")

    def normalize(value):
        return " ".join(value.replace("’", "'").casefold().split())

    document_ids = {r["index"]["document_id"] for r in results.values()}

    def compatible(q):
        return (
            q.get("validated")
            and q.get("references")
            and all(ref.get("document_id") in document_ids for ref in q["references"])
        )

    reused_association = False
    if reference_question_id:
        match = next((q for q in questions if q["id"] == reference_question_id), None)
        if not match or not match.get("validated") or not match.get("references"):
            raise ValueError("La référence sélectionnée est absente ou non validée.")
        if not compatible(match):
            raise ValueError(
                "La référence sélectionnée n’est pas reliée au document interrogé. "
                "Réenregistrez ses références dans le laboratoire d’évaluation."
            )
        if normalize(match["question"]) != normalize(question) and not reference_confirmed:
            raise ValueError(
                "Confirmez explicitement l’association de cette référence à la nouvelle formulation."
            )
    else:
        match = next(
            (
                q
                for q in questions
                if compatible(q) and normalize(q["question"]) == normalize(question)
            ),
            None,
        )
        if match is None:
            # Une formulation différente reste sans vérité terrain, sauf si son
            # association exacte a déjà été explicitement confirmée et évaluée.
            confirmed_ids = set()
            for previous in db.listing("comparison"):
                config = previous.get("configuration", {})
                science = previous.get("scientific_scores", {})
                identity = config.get("reference_question_id")
                if (
                    config.get("reference_confirmed") is True
                    and normalize(previous.get("question", "")) == normalize(question)
                    and identity
                    and science.get("reference_question_id") == identity
                    and any(v.get("metrics") for v in science.get("question", {}).values())
                ):
                    confirmed_ids.add(identity)
            candidates = [q for q in questions if q.get("id") in confirmed_ids and compatible(q)]
            if len(candidates) == 1:
                match = candidates[0]
                reused_association = True
    out = {}
    references = []
    for method, result in results.items():
        refs = (
            match["references"]
            if match
            and all(
                r.get("document_id") == result["index"]["document_id"] for r in match["references"]
            )
            else None
        )
        values = question_metrics(result["hits"], refs, top_k) if refs else None
        out[method] = {
            "score": score(values) if values else None,
            "metrics": values,
            "question_id": match["id"] if refs else None,
            "passage_correct": bool(values["hit_rate"]) if values else None,
            "first_relevant_rank": values["first_relevant_rank"] if values else None,
            "latency_ms": result["latency_ms"] if "latency_ms" in result else None,
        }
    if match and any(v["metrics"] for v in out.values()):
        references = reference_details(match, next(iter(results.values()))["index"]["document_id"])
    available = {m: v for m, v in out.items() if v["score"] is not None}
    best = max((v["score"] for v in available.values()), default=None)
    leaders = sorted(
        m
        for m, v in available.items()
        if best is not None and best > 0 and math.isclose(v["score"], best, abs_tol=1e-9)
    )
    if not available:
        conclusion = "Impossible de déterminer objectivement la meilleure méthode pour cette question sans références de pertinence."
    elif not leaders:
        conclusion = "Aucune méthode ne retrouve le passage attendu dans le Top-K ; aucun gagnant pertinent pour cette question."
    else:
        labels = {
            "fixed": "Fixe",
            "recursive": "Récursif",
            "semantic": "Sémantique",
            "hybrid": "Hybride",
        }
        conclusion = (
            (
                "Égalité pour cette question : "
                if len(leaders) > 1
                else "Meilleure méthode pour cette question : "
            )
            + ", ".join(labels.get(m, m) for m in leaders)
            + f" (note conventionnelle {best:.2f}/100)."
        )
    historical = ranking()
    return {
        "question": out,
        "top_k": top_k,
        "references": references,
        "reference_question_id": match["id"] if match else None,
        "annotation_status": match.get("validation_method", "Validation déclarée, non certifiée")
        if match
        else None,
        "reference_association": (
            "Association déjà explicitement confirmée pour cette même formulation"
            if reused_association
            else "Association explicite à cette formulation"
            if reference_question_id and reference_confirmed
            else "Correspondance exacte avec la question de référence"
            if match
            else "Aucune référence associée"
        ),
        "leaders": leaders,
        "conclusion": conclusion,
        "weights": WEIGHTS,
        "notice": NOTICE,
        "latency_tiebreak": min(
            leaders,
            key=lambda m: (
                out[m]["latency_ms"] if out[m]["latency_ms"] is not None else float("inf")
            ),
        )
        if len(leaders) > 1
        else None,
        "protocol": "source-novelty-question-v1",
        "precision_definition": "Part des rangs apportant au moins une nouvelle référence pertinente ; un chevauchement ne compte pas deux fois.",
        "unavailable_reason": "Score scientifique de cette question indisponible sans références de validation.",
        "historical": historical,
        "historical_difference": f"Question actuelle : K={top_k}. Benchmark historique : K={historical.get('top_k', 5)}, protocole source-coverage-v3 ; résultats distincts, non interchangeables.",
    }
