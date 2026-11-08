"""Rapport français dérivé exclusivement des benchmarks complets et de leur audit."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.reporting import METHOD_LABELS, MODE_LABELS, METRICS, summarize, report, pdf_report


def write_results(vector, hierarchical, provenance):
    indexes = vector['indexes']
    assert len(indexes) == 6 and all(i['pages'] == 1268 for i in indexes)
    assert {i['collection'] for i in indexes} == {i['collection'] for i in hierarchical['indexes']}
    assert {q['id'] for q in vector['dataset']} == {q['id'] for q in hierarchical['dataset']}
    assert vector['top_k'] == hierarchical['top_k']
    assert len(provenance['indexes']) == 6
    assert all(i['uncovered_alphanumeric_characters'] == 0 and i['hierarchy_and_context_checked'] for i in provenance['indexes'])
    assert {i['collection'] for i in indexes} == {i['collection'] for i in provenance['indexes']}
    summary = summarize(vector)
    expanded = summarize(hierarchical)
    timestamp = datetime.now(timezone.utc).isoformat()
    output = dict(generated_at=timestamp, vector_benchmark_id=vector['id'],
                  hierarchical_benchmark_id=hierarchical['id'], vector=summary,
                  hierarchical=expanded, annotation_status='Revue par agent, sans validation humaine indépendante')
    (ROOT / 'experiments/full-benchmark-summary.json').write_text(json.dumps(output, ensure_ascii=False, indent=2))
    lines = [
        '# Résultats scientifiques — corpus complet BAM', '',
        f'Calcul réel du {timestamp}. Édition fin 2023, 1268 pages ; aucun appel Gemini dans ces expériences.', '',
        f"Jeu figé : {len(vector['dataset'])} questions positives, Top-K {vector['top_k']}, embeddings identiques et collections versionnées. "
        'Les références sont relues par un agent et vérifiées par offsets ; aucune annotation humaine indépendante n’est revendiquée. '
        'Les défis sans réponse ne figurent pas dans ces métriques positives.', '',
        f"A/B/C : `{vector['id']}`. D : `{hierarchical['id']}`. "
        'A et B comparent les méthodes au sein de chaque mode ; C compare les deux modes à méthode constante. '
        'Ces analyses partagent les mêmes mesures vectorielles ; ce ne sont pas trois jeux de résultats indépendants.', '',
        '## Mesures A/B/C', '',
        '| Méthode | Mode | Précision@K | Rappel@K | MRR | nDCG@K | Hit Rate | Couverture caractères | Latence ms |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for row in summary['averages']:
        values = [f"{row[k]:.4f}" if k in row else 'Non mesuré' for k in METRICS]
        lines.append('| ' + METHOD_LABELS[row['method']] + ' | ' + MODE_LABELS[row['mode']] + ' | ' + ' | '.join(values) + ' |')
    lines += ['', '## Meilleurs scores observés et limites', '']
    for leader in summary['observed_leaders']:
        methods = ', '.join(METHOD_LABELS[m] for m in leader['methods'])
        lines.append(f"- {MODE_LABELS[leader['mode']]} — {METRICS[leader['metric']]} : {methods}, {leader['value']:.4f}. Classement descriptif.")
    lines += ['', '## Effet de la contextualisation', '']
    for pair in summary['paired_comparisons']:
        if pair['a'][0] != pair['b'][0]:
            continue
        lo, hi = pair['ci95']
        lines.append(f"- {METHOD_LABELS[pair['a'][0]]} : différence MRR {MODE_LABELS[pair['a'][1]]} moins {MODE_LABELS[pair['b'][1]]} = {pair['mrr_difference']:.4f}, intervalle bootstrap descriptif à 95 % [{lo:.4f}, {hi:.4f}].")
    lines += ['', '## Expérience D — parents et voisins', '',
              f"Budget commun : {hierarchical['context_token_budget']} tokens. Les graines sont tronquées au budget avant comparaison ; le rang vectoriel reste inchangé. "
              'La couverture étendue est comparée à celle des graines, sans assimiler les nouveaux passages à de nouveaux rangs vectoriels.']
    for row in expanded['hierarchical_effects']:
        lines.append(f"- {METHOD_LABELS[row['method']]} / {MODE_LABELS[row['mode']]} : variation de couverture {row['coverage_difference']:.4f}, "
                     f"expansion {row['expansion_ms']:.2f} ms, contexte initial {row['seed_context_tokens']:.1f} tokens, étendu {row['expanded_context_tokens']:.1f} tokens.")
    lines += ['', '## Coût d’indexation et provenance', '',
              '| Méthode | Mode | Chunks | Indexation mesurée (s) | Découpage mesuré (s) | Vecteurs float32 logiques (octets) | Payload JSON logique (octets) |',
              '|---|---|---:|---:|---:|---:|---:|']
    audits = {i['collection']: i for i in provenance['indexes']}
    for idx in indexes:
        measured = audits[idx['collection']]
        lines.append(f"| {METHOD_LABELS[idx['method']]} | {MODE_LABELS[idx['mode']]} | {idx['count']} | {idx['seconds']:.2f} | {idx['chunking_seconds']:.2f} | {measured['dense_float32_vector_bytes']} | {measured['payload_json_utf8_bytes']} |")
    lines += ['', 'Les durées reflètent le cache partagé et les reprises ; elles ne constituent pas un benchmark à froid. '
              'Le stockage logique exclut HNSW, WAL, compression et allocation disque. '
              'Les tailles détaillées et statistiques par type de question figurent dans les exports JSON/HTML/PDF.', '',
              '## Conclusion académique', '', summary['conclusion'], '',
              'Les tableaux indiquent quelle méthode obtient le meilleur score sur le jeu disponible, selon la métrique et le mode. '
              'Ils ne suffisent pas à établir un gagnant universel pour le droit bancaire : références sans revue humaine indépendante, '
              'répartition inégale entre parties, absence de test négatif validé et intervalles sans correction des comparaisons multiples. '
              'La fidélité des réponses générées est une question distincte, non évaluée par ces seuls scores de retrieval.', '']
    (ROOT / 'docs/SCIENTIFIC_RESULTS.md').write_text('\n'.join(lines))
    for label, data in [('vector', vector), ('hierarchical', hierarchical)]:
        (ROOT / f'experiments/full-{label}-report.html').write_text(report(data))
        (ROOT / f'experiments/full-{label}-report.pdf').write_bytes(pdf_report(data))
    return output
