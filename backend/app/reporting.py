"""Synthèse descriptive et intervalles bootstrap appariés, sans juge LLM."""

import html
import json
from collections import defaultdict

import numpy as np

METRICS = {
    "precision_at_k": "Précision@K",
    "recall_at_k": "Rappel@K",
    "mrr": "MRR",
    "ndcg": "nDCG@K",
    "hit_rate": "Taux de succès",
    "source_character_coverage": "Couverture des caractères source",
    "latency_ms": "Latence (ms)",
}

METHOD_LABELS = {
    "fixed": "Fixe",
    "recursive": "Récursif",
    "semantic": "Sémantique",
    "hybrid": "Hybride",
}
MODE_LABELS = {"baseline": "Original", "contextualized": "Enrichi"}


def average_metrics(rows):
    return {
        key: float(np.mean([r[key] for r in rows if r.get(key) is not None]))
        for key in METRICS
        if any(r.get(key) is not None for r in rows)
    }


def index_summary(index):
    """Conserve la configuration ; résume uniquement la liste volumineuse des tailles."""
    result = {key: value for key, value in index.items() if key != "token_distribution"}
    sizes = index.get("token_distribution", [])
    if sizes:
        result["token_statistics"] = {
            "count": len(sizes),
            "min": int(np.min(sizes)),
            "median": float(np.median(sizes)),
            "p90": float(np.quantile(sizes, 0.9)),
            "max": int(np.max(sizes)),
        }
    return result


def summarize(data):
    grouped = defaultdict(list)
    for r in data.get("rows", []):
        grouped[(r["method"], r["mode"])].append(r)
    averages = []
    for (method, mode), rows in grouped.items():
        avg = average_metrics(rows)
        averages.append(dict(method=method, mode=mode, questions=len(rows), **avg))
    # Les meilleurs scores observés ne constituent pas une victoire statistique.
    leaders = []
    for mode in sorted({r["mode"] for r in averages}):
        for metric in METRICS:
            candidates = [r for r in averages if r["mode"] == mode and metric in r]
            if not candidates:
                continue
            best = (min if metric == "latency_ms" else max)(r[metric] for r in candidates)
            leaders.append(
                {
                    "mode": mode,
                    "metric": metric,
                    "value": best,
                    "methods": [
                        r["method"]
                        for r in candidates
                        if np.isclose(r[metric], best, atol=1e-12, rtol=0)
                    ],
                    "interpretation": "Meilleur score observé dans ce mode ; aucune supériorité générale démontrée.",
                }
            )
    questions = {q["id"]: q for q in data.get("dataset", []) if q.get("id")}
    typed = defaultdict(list)
    for row in data.get("rows", []):
        kind = questions.get(row["question_id"], {}).get("question_type", "non_renseigne")
        typed[(kind, row["method"], row["mode"])].append(row)
    by_type = [
        dict(
            question_type=kind,
            method=method,
            mode=mode,
            questions=len(rows),
            **average_metrics(rows),
        )
        for (kind, method, mode), rows in sorted(typed.items())
    ]
    hierarchy = []
    for (method, mode), rows in grouped.items():
        expanded = [r for r in rows if r.get("expanded_reference_coverage") is not None]
        if expanded:
            values = {}
            for key in (
                "expansion_ms",
                "retrieval_with_expansion_ms",
                "seed_context_tokens",
                "expanded_context_tokens",
            ):
                measured = [r[key] for r in expanded if r.get(key) is not None]
                if measured:
                    values[key] = float(np.mean(measured))
            differences = [
                r["expanded_reference_coverage"] - r["baseline_context_coverage"]
                for r in expanded
                if r.get("baseline_context_coverage") is not None
            ]
            if differences:
                values["coverage_difference"] = float(np.mean(differences))
            for key in ("baseline_context_coverage", "expanded_reference_coverage"):
                measured = [r[key] for r in expanded if r.get(key) is not None]
                if measured:
                    values[key] = float(np.mean(measured))
            hierarchy.append(
                dict(
                    method=method,
                    mode=mode,
                    questions=len(expanded),
                    **values,
                )
            )
    pairs = []
    keys = sorted(grouped)
    rng = np.random.default_rng(42)
    for i, a in enumerate(keys):
        for b in keys[i + 1 :]:
            # Isoler une variable : chunking OU contextualisation.
            if a[0] != b[0] and a[1] != b[1]:
                continue
            ra = {r["question_id"]: r["mrr"] for r in grouped[a]}
            rb = {r["question_id"]: r["mrr"] for r in grouped[b]}
            shared = sorted(ra.keys() & rb.keys())
            if not shared:
                continue
            deltas = np.array([ra[q] - rb[q] for q in shared])
            samples = rng.choice(deltas, size=(2000, len(deltas)), replace=True).mean(axis=1)
            lo, hi = np.quantile(samples, [0.025, 0.975])
            pairs.append(
                {
                    "a": list(a),
                    "b": list(b),
                    "questions": len(shared),
                    "mrr_difference": float(deltas.mean()),
                    "ci95": [float(lo), float(hi)],
                    "interpretation": "Différence descriptive ; comparaisons multiples non corrigées.",
                }
            )
    return {
        "averages": averages,
        "paired_comparisons": pairs,
        "observed_leaders": leaders,
        "by_question_type": by_type,
        "hierarchical_effects": hierarchy,
        "conclusion": "Résultat non concluant pour une supériorité générale : échantillon non représentatif et comparaisons multiples non corrigées.",
        "seed": 42,
        "bootstrap_iterations": 2000,
    }


def report(data):
    summary = summarize(data)

    def escape(x):
        return html.escape(str(x))

    # Quatre colonnes au maximum : huit colonnes débordent de la page PDF A4.
    tables = []
    for mode in sorted({r["mode"] for r in summary["averages"]}):
        values = [r for r in summary["averages"] if r["mode"] == mode]
        header = (
            "<tr><th>Mesure</th>"
            + "".join(
                "<th>" + escape(METHOD_LABELS.get(r["method"], r["method"])) + "</th>"
                for r in values
            )
            + "</tr>"
        )
        body = "".join(
            "<tr><th>"
            + escape(label)
            + "</th>"
            + "".join(
                "<td>" + (escape(round(r[key], 4)) if key in r else "Non mesuré") + "</td>"
                for r in values
            )
            + "</tr>"
            for key, label in METRICS.items()
        )
        tables.append(
            "<h3>"
            + escape(MODE_LABELS.get(mode, mode))
            + "</h3><table>"
            + header
            + body
            + "</table>"
        )
    measured_tables = "".join(tables)
    configurations = [index_summary(i) for i in data.get("indexes", [])]
    bars = "".join(
        f'<div class="bar"><span>{escape(METHOD_LABELS.get(r["method"], r["method"]))} / {escape(MODE_LABELS.get(r["mode"], r["mode"]))}</span><meter min="0" max="1" value="{r.get("mrr", 0)}"></meter> {r.get("mrr", 0):.3f}</div>'
        for r in summary["averages"]
    )
    dataset = "".join(
        "<li>"
        + escape(q["question"])
        + " — "
        + escape(q.get("validation_method", "Validation déclarée dans l’application"))
        + "</li>"
        for q in data.get("dataset", [])
    )
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Rapport scientifique BAM RAG</title>
<style>body{{font:15px system-ui;max-width:1100px;margin:40px auto;padding:20px;color:#203b31}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccd8d0;padding:8px}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}.bar{{margin:12px 0}}.bar span{{display:inline-block;width:240px}}meter{{width:250px}}@media print{{body{{margin:0}}details{{display:block}}}}</style>
<h1>BAM RAG Intelligence Lab</h1><p>Rapport calculé à partir des résultats persistés. Corpus fourni : édition fin 2023.</p>
<h2>Objectif et méthodologie</h2><p>Comparer le découpage fixe, récursif et sémantique, puis l’effet de la contextualisation avec des embeddings, pages, questions et Top-K identiques. Top-K : {escape(data.get("top_k", "—"))}.</p>
<h2>Algorithmes</h2><p>Fixe : fenêtres de tokens avec chevauchement. Récursif : séparateurs hiérarchisés. Sémantique : ruptures de similarité entre phrases et tailles bornées. Original et contexte enrichi sont conservés séparément.</p>
<h2>Données de référence</h2><p>{len(data.get("dataset", []))} questions retenues ; {len(data.get("excluded_question_ids", []))} questions hors périmètre explicitement exclues.</p><ol>{dataset}</ol>
<h2>Définition des métriques</h2><p>Version : {escape(data.get("metric_version", "non renseignée"))}. Les archives version 2 utilisaient une précision de passages non redondants ; ne pas comparer directement cette colonne avec la version 3.</p><p>Pertinence sur passages source avec couverture minimale de 50 %. En version 3, Précision@K compte les chunks distincts pertinents ; la précision non redondante est conservée séparément. Le rappel et le nDCG reposent sur les passages de référence distincts pour éviter de récompenser plusieurs fois le même passage. MRR : inverse du premier rang pertinent ; nDCG : gain actualisé normalisé. Les latences incluent l’embedding de requête et l’accès vectoriel. Une couverture source ne garantit pas l’exactitude d’une réponse générée.</p>
<h2>Résultats mesurés</h2>{measured_tables}
<h2>Graphique MRR</h2>{bars}<h2>Analyse appariée</h2><pre>{escape(json.dumps(summary["paired_comparisons"], ensure_ascii=False, indent=2))}</pre>
<h2>Meilleurs scores observés par mode</h2><p>Les égalités sont conservées ; ce classement descriptif ne démontre pas une supériorité générale.</p><pre>{escape(json.dumps(summary["observed_leaders"], ensure_ascii=False, indent=2))}</pre>
<h2>Résultats par type de question</h2><pre>{escape(json.dumps(summary["by_question_type"], ensure_ascii=False, indent=2))}</pre>
<h2>Effet de la récupération hiérarchique</h2><p>Comparaison de la couverture des graines et du contexte étendu dans le budget enregistré. Les mesures absentes des archives ne sont pas remplacées par zéro.</p><pre>{escape(json.dumps(summary["hierarchical_effects"], ensure_ascii=False, indent=2))}</pre>
<h2>Limites et conclusion</h2><p>{escape(summary["conclusion"])}</p><p>Références positives relues par l’agent ou validées dans l’interface ; elles ne sont pas présentées comme annotations humaines. Le dataset ne représente pas uniformément toutes les parties. Aucune évaluation générative humaine n’est déduite de ces mesures.</p>
<details><summary>Configuration exacte et versions des index</summary><p>La distribution complète des tailles est disponible dans l’export JSON ; ses statistiques descriptives figurent ici. Les durées d’indexation incluent les effets du cache partagé et ne sont pas des coûts à froid comparables.</p><pre>{escape(json.dumps(configurations, ensure_ascii=False, indent=2))}</pre></details></html>"""


def comparison_report(data):
    def esc(value):
        return html.escape(str(value))

    science = data.get("scientific_scores", {})

    def number(value):
        return "Non disponible" if value is None else f"{value:.4f}"

    k = data.get("configuration", {}).get("top_k", 5)
    references = "".join(
        f"<blockquote>{esc(r.get('text') or 'Texte non disponible')}<p>Référence {esc(r.get('legal_text_reference'))} · Article {esc(r.get('article_number'))} · Page PDF {esc(r['page'])}</p></blockquote>"
        for r in science.get("references", [])
    )
    rows = []
    cards = []
    for method, result in data.get("results", {}).items():
        label = METHOD_LABELS.get(method, method)
        value = science.get("question", {}).get(method, {})
        rows.append(
            "<tr>"
            + "".join(
                "<td>" + esc(v) + "</td>"
                for v in [
                    label,
                    "Non évaluable"
                    if value.get("passage_correct") is None
                    else "Oui"
                    if value["passage_correct"]
                    else "Non",
                    value.get("first_relevant_rank") or "—",
                    number((value.get("metrics") or {}).get("recall_at_k")),
                    number(value.get("score")),
                ]
            )
            + "</tr>"
        )
        answer = result.get("answer", {})
        sources = "".join(
            f"<li>Page {esc(h['pdf_page_start'])} · {esc('RRF' if h.get('score_type') == 'rrf' else 'cosinus')} {esc(h['score'])}<blockquote>{esc(h['source_text'])}</blockquote></li>"
            for h in result["hits"]
        )
        cards.append(
            f"<section><h2>{esc(label)}</h2><p>Recherche : {esc(result['latency_ms'])} ms</p><p>Métriques individuelles : {esc(json.dumps(value.get('metrics'), ensure_ascii=False))}</p><p>{esc(answer.get('text', result.get('generation_error', 'Génération non demandée.')))}</p><p>Qualité générative, contrôles non certifiants : {esc(json.dumps(answer.get('answer_quality'), ensure_ascii=False))}</p><ol>{sources}</ol></section>"
        )
    historical = science.get("historical", {})
    history = "".join(
        f"<li>{esc(METHOD_LABELS.get(r['method'], r['method']))} · {esc(MODE_LABELS.get(r['mode'], r['mode']))} · K=5 · {r['score']:.4f}/100 · {r['questions']} questions · P={r['precision_at_k']:.4f}, R={r['recall_at_k']:.4f}, MRR={r['mrr']:.4f}, nDCG={r['ndcg']:.4f}</li>"
        for r in historical.get("rows", [])
    )
    return (
        '<!doctype html><html lang="fr"><meta charset="utf-8"><title>Comparaison BAM RAG</title><style>body{font:12px system-ui;max-width:1000px;margin:30px auto}blockquote,pre{white-space:pre-wrap;overflow-wrap:anywhere}table{width:100%;border-collapse:collapse}td,th{padding:5px;border:1px solid #ddd}</style><h1>Comparaison des quatre stratégies</h1><p>'
        + esc(data["question"])
        + f"</p><p>Corpus BAM édition fin 2023. Question actuelle : K={k}.</p><h2>Référence attendue</h2>"
        + references
        + "<p>"
        + esc(science.get("annotation_status") or "Aucune référence de validation")
        + "</p><h2>Pertinence par question</h2><table><tr><th>Méthode</th><th>Passage correct</th><th>Premier rang</th><th>Rappel@K</th><th>Note /100</th></tr>"
        + "".join(rows)
        + "</table><p>"
        + esc(science.get("precision_definition", ""))
        + "</p><p>Note = 100 × (0,35 nDCG + 0,30 Rappel + 0,20 Précision + 0,15 MRR).</p><h2>Conclusion pour cette question</h2><p>"
        + esc(data["conclusion"])
        + "</p><h2>Benchmark historique distinct, K=5</h2><p>"
        + esc(science.get("historical_difference", ""))
        + "</p><ul>"
        + history
        + "</ul><p>"
        + esc(historical.get("notice", ""))
        + "</p><p>"
        + esc(json.dumps(historical.get("benchmark_ids", [])))
        + "</p>"
        + "".join(cards)
        + "</html>"
    )


def pdf_report(data):
    """Rapport paginé à partir des données réelles, sans service externe."""
    import io

    import pymupdf

    output = io.BytesIO()
    writer = pymupdf.DocumentWriter(output)
    story = pymupdf.Story(html=comparison_report(data) if "results" in data else report(data))
    try:
        story.write(
            writer,
            lambda number, filled: (
                pymupdf.Rect(0, 0, 595, 842),
                pymupdf.Rect(36, 36, 559, 806),
                None,
            ),
        )
    finally:
        writer.close()
    return output.getvalue()
