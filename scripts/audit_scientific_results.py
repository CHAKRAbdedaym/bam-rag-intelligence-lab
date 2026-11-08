"""Second calcul indépendant des métriques persistées, par ensembles de caractères source."""
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'backend'))
from app import db


def audit():
    verification = json.loads((ROOT/'experiments/verification-1268-pages.json').read_text())
    counts = []
    for identity in [verification['benchmark_id'], verification['hierarchical_benchmark_id']]:
        data = db.get(identity)
        references = {q['id']:q['references'] for q in data['dataset']}
        for row in data['rows']:
            refs = references[row['question_id']]
            matched = set()
            gains = []
            relevant = []
            character_coverages = [set() for _ in refs]
            seen = set()
            for hit in row['hits'][:data['top_k']]:
                signature = tuple(sorted((s['page'],s['start'],s['end']) for s in hit['source_offsets']))
                found = set()
                for i, ref in enumerate(refs):
                    if hit['document_id'] != ref['document_id']:
                        continue
                    expected = set(range(ref['start'],ref['end']))
                    for span in hit['source_offsets']:
                        if span['page'] != ref['page']:
                            continue
                        overlap = expected.intersection(range(span['start'],span['end']))
                        character_coverages[i].update(overlap)
                        if len(overlap)*2 >= len(expected):
                            found.add(i)
                relevant.append(bool(found) and signature not in seen)
                gains.append(bool(found-matched) and signature not in seen)
                matched.update(found)
                seen.add(signature)
            ideal = sum(1/math.log2(rank+2) for rank in range(min(data['top_k'],len(refs))))
            measured = {
                'precision_at_k':sum(relevant)/data['top_k'],
                'recall_at_k':len(matched)/len(refs),
                'mrr':next((1/(rank+1) for rank,yes in enumerate(relevant) if yes),0),
                'ndcg':sum(g/math.log2(rank+2) for rank,g in enumerate(gains))/ideal,
                'hit_rate':int(bool(matched)),
                'source_character_coverage':sum(map(len,character_coverages))/sum(r['end']-r['start'] for r in refs),
            }
            for key, value in measured.items():
                assert math.isclose(row[key],value,abs_tol=1e-12), (identity,row['question_id'],key)
            if data['retrieval_type']=='hierarchical':
                assert row['seed_context_tokens'] <= row['expanded_context_tokens'] <= data['context_token_budget']
                assert row['retrieval_with_expansion_ms'] >= row['latency_ms']
        counts.append({'benchmark_id':identity,'rows_checked':len(data['rows']),'questions':len(data['dataset']), 'retrieval_type':data['retrieval_type']})
    with (ROOT/'experiments/full-vector-results.csv').open(newline='') as stream:
        exported = list(csv.DictReader(stream))
    vector = db.get(verification['benchmark_id'])
    assert len(exported)==len(vector['rows'])==390
    for actual, row in zip(exported,vector['rows']):
        assert math.isclose(float(actual['mrr']),row['mrr'],abs_tol=1e-12)
    result = {'independent_metric_calculation':'Ensembles de caractères ; aucune utilisation de app.evaluation.metrics', 'benchmarks':counts, 'csv_matches_database':True, 'human_validation_claimed':False}
    (ROOT/'experiments/scientific-independent-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('780 mesures revérifiées indépendamment, budgets D et CSV cohérents.')


if __name__=='__main__':
    audit()
