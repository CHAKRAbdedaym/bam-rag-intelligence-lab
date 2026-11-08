"""Ajoute uniquement deux configurations réelles Hybrid sur le dataset historique figé."""
import json,sys,time,hashlib
from pathlib import Path
import urllib.request
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import db,services
BASE='a4fb4e73-26a3-4c76-ab77-664933344ee7'
D='880a6130-e19b-4840-a46e-e46e0f11f042'
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def request(path,payload=None):
 req=urllib.request.Request('http://127.0.0.1:8000/api/v1/'+path,data=json.dumps(payload).encode() if payload is not None else None,headers={'Content-Type':'application/json'})
 return json.load(urllib.request.urlopen(req,timeout=120))
completed=ROOT/'experiments/hybrid-benchmark-verification.json'
if completed.exists():
 existing=json.loads(completed.read_text())
 saved=db.get(existing['benchmark_id'])
 if saved and len(saved.get('rows',[]))==130:
  print('Benchmark Hybrid déjà persisté : '+existing['benchmark_id']+' ; aucun nouveau job.')
  sys.exit(0)
state=ROOT/'experiments/hybrid-benchmark-job.json'
original=db.get(BASE);before={i:digest(db.get(i)) for i in [BASE,D]}
collections=sorted(c.name for c in services.qdrant().get_collections().collections)
# Ne jamais lancer un second job lors d'une reprise de ce script.
if state.exists(): job=json.loads(state.read_text())
else:
 job=request('benchmark-jobs',{'methods':['hybrid'],'modes':['baseline','contextualized'],'top_k':5,'question_ids':[q['id'] for q in original['dataset']]})
 state.write_text(json.dumps(job,indent=2))
print('Job Hybrid :',job['id'],flush=True)
while True:
 current=request('jobs/'+job['id'])
 if current['status'] in ['finished','failed','stopped','canceled']:break
 time.sleep(3)
assert current['status']=='finished',current
result=current['result']; rows=result['rows'];assert len(rows)==130 and {r['method'] for r in rows}=={'hybrid'}
from app.scientific_scores import fingerprint,ranking,score
assert fingerprint(result['dataset'])==fingerprint(original['dataset'])
assert before=={i:digest(db.get(i)) for i in [BASE,D]}
assert collections==sorted(c.name for c in services.qdrant().get_collections().collections)
for row in rows:
 assert sum(h['tokens']+16 for h in row['hits'])<=4000
 assert len(row['hits'])<=5
 assert all(h['score_type']=='rrf' and h['provenance'] for h in row['hits'])
summary=ranking();assert len(summary['rows'])==8,summary
(ROOT/'experiments/hybrid-score-ranking.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
(ROOT/'experiments/hybrid-benchmark-verification.json').write_text(json.dumps({'job_id':job['id'],'benchmark_id':result['id'],'rows':len(rows),'questions':len(result['dataset']),'historical_benchmarks_unchanged':True,'historical_hashes':before,'qdrant_collections_unchanged':True,'collections':collections,'dataset_identical':True,'policy':rows[0]['index']['fusion_policy'],'gemini_called':False,'ranking':summary},ensure_ascii=False,indent=2))
print(json.dumps({'benchmark':result['id'],'rows':len(rows),'ranking':summary['rows']},ensure_ascii=False),flush=True)
