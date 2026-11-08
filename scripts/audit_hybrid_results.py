"""Recalcul indépendant ciblé des 130 nouvelles lignes ; aucun retrieval historique relancé."""
import json,sys,math,csv
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import db
from app.hybrid import equivalent
proof=json.loads((ROOT/'experiments/hybrid-benchmark-verification.json').read_text())
data=db.get(proof['benchmark_id']);old=db.get('a4fb4e73-26a3-4c76-ab77-664933344ee7')
refs={q['id']:q['references'] for q in data['dataset']}
for row in data['rows']:
 matched=set();gains=[];relevant=[];seen=set();covered=[set() for r in refs[row['question_id']]]
 for hit in row['hits'][:5]:
  signature=tuple(sorted((s['page'],s['start'],s['end']) for s in hit['source_offsets']));found=set()
  for n,r in enumerate(refs[row['question_id']]):
   if hit['document_id']!=r['document_id']:continue
   expected=set(range(r['start'],r['end']))
   for s in hit['source_offsets']:
    if s['page']!=r['page']:continue
    overlap=expected.intersection(range(s['start'],s['end']));covered[n].update(overlap)
    if len(overlap)*2>=len(expected):found.add(n)
  relevant.append(bool(found) and signature not in seen);gains.append(bool(found-matched) and signature not in seen);matched.update(found);seen.add(signature)
  assert math.isclose(hit['rrf_score'],sum(1/(60+r) for r in hit['method_ranks'].values()),abs_tol=1e-12)
 for i,h in enumerate(row['hits']):assert not any(equivalent(h,o) for o in row['hits'][i+1:])
 expected={'precision_at_k':sum(relevant)/5,'recall_at_k':len(matched)/len(refs[row['question_id']]),'mrr':next((1/(i+1) for i,g in enumerate(gains) if g),0),'ndcg':sum(g/math.log2(i+2) for i,g in enumerate(gains))/sum(1/math.log2(i+2) for i in range(min(5,len(refs[row['question_id']])))),'hit_rate':int(bool(matched)),'source_character_coverage':sum(map(len,covered))/sum(r['end']-r['start'] for r in refs[row['question_id']])}
 for key,value in expected.items(): assert math.isclose(value,row[key],abs_tol=1e-12),(key,row['question_id'])
def score(r):return 100*(.35*r['ndcg']+.30*r['recall_at_k']+.20*r['precision_at_k']+.15*r['mrr'])
comparisons=[]
for mode,method in [('baseline','recursive'),('contextualized','semantic')]:
 a={r['question_id']:score(r) for r in data['rows'] if r['mode']==mode}
 b={r['question_id']:score(r) for r in old['rows'] if r['mode']==mode and r['method']==method}
 diffs=np.array([a[q]-b[q] for q in sorted(a)])
 rng=np.random.default_rng(2026)
 low,high=np.quantile(rng.choice(diffs,size=(2000,len(diffs)),replace=True).mean(axis=1),[.025,.975])
 comparisons.append({'mode':mode,'hybrid_minus':method,'mean_score_difference':float(diffs.mean()),'paired_bootstrap_95pct':[float(low),float(high)],'resamples':2000,'seed':2026})
result={'new_rows_independently_checked':130,'metrics_checked':6,'rrf_scores_checked':True,'deduplicated_outputs_checked':True,'original_benchmarks_retrieved_only':True,'comparisons':comparisons,'conclusion':'Classement descriptif uniquement ; différences faibles et absence de validation humaine indépendante.'}
(ROOT/'experiments/hybrid-independent-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
ranking=json.loads((ROOT/'experiments/hybrid-score-ranking.json').read_text())
with (ROOT/'experiments/hybrid-score-ranking.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=ranking['rows'][0].keys(),lineterminator='\n');w.writeheader();w.writerows(ranking['rows'])
print(json.dumps(result,ensure_ascii=False))
