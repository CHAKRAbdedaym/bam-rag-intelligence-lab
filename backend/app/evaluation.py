import math


def metrics(hits, references, k=5, coverage_threshold=0.5):
    """Pertinence par intersection des offsets source. Chaque passage compte une fois pour le rappel."""
    if k < 1:
        raise ValueError("K doit être positif")
    if not 0 < coverage_threshold <= 1:
        raise ValueError("Le seuil doit appartenir à ]0, 1]")
    matched = set()
    gains = []
    relevance = []
    seen = set()
    for hit in hits[:k]:
        found = set()
        for i, r in enumerate(references):
            for span in hit["source_offsets"]:
                if (
                    (not r.get("document_id") or hit.get("document_id") == r["document_id"])
                    and span["page"] == r["page"]
                    and max(0, min(span["end"], r["end"]) - max(span["start"], r["start"]))
                    >= coverage_threshold * (r["end"] - r["start"])
                ):
                    found.add(i)
        signature = tuple(sorted((s["page"], s["start"], s["end"]) for s in hit["source_offsets"]))
        duplicate = signature in seen
        seen.add(signature)
        relevance.append(int(bool(found) and not duplicate))
        gains.append(int(bool(found - matched) and not duplicate))
        matched |= found
    covered_characters = 0
    reference_characters = 0
    for reference in references:
        intervals = sorted(
            (max(span["start"], reference["start"]), min(span["end"], reference["end"]))
            for hit in hits[:k]
            if not reference.get("document_id")
            or hit.get("document_id") == reference["document_id"]
            for span in hit["source_offsets"]
            if span["page"] == reference["page"]
            and max(span["start"], reference["start"]) < min(span["end"], reference["end"])
        )
        last = reference["start"]
        for left, right in intervals:
            covered_characters += max(0, right - max(left, last))
            last = max(last, right)
        reference_characters += reference["end"] - reference["start"]
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(references))))
    return {
        "source_character_coverage": covered_characters / reference_characters
        if reference_characters
        else None,
        "precision_at_k": sum(relevance) / k,
        "novelty_precision_at_k": sum(gains) / k,
        "recall_at_k": len(matched) / len(references) if references else None,
        "mrr": next((1 / (i + 1) for i, g in enumerate(gains) if g), 0),
        "ndcg": sum(g / math.log2(i + 2) for i, g in enumerate(gains)) / ideal if ideal else None,
        "hit_rate": int(bool(matched)),
    }
