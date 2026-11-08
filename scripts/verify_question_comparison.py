"""Quelques recherches réelles, sans Gemini, indexation ou recalcul des benchmarks."""
import json,sys,hashlib
from pathlib import Path
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import db, services
from app.main import app

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
ids=['a4fb4e73-26a3-4c76-ab77-664933344ee7','880a6130-e19b-4840-a46e-e46e0f11f042','c9d51e5c-23e7-4c44-be5e-11e4ff71a0f2']
before={i:digest(db.get(i)) for i in ids}
collections=sorted(c.name for c in services.qdrant().get_collections().collections)
reference=next(q for q in db.listing('question') if 'objectif principal' in q.get('question','').lower() and q.get('validated'))
client=TestClient(app);cases=[]
for mode in ['baseline','contextualized']:
 for k in [2,5]:
  response=client.post('/api/v1/comparisons',json={'question':'Quel est l’objectif principal de Bank Al-Maghrib ?','reference_question_id':reference['id'],'reference_confirmed':True,'mode':mode,'top_k':k,'generate':False})
  assert response.status_code==200,response.text
  data=response.json();science=data['scientific_scores']
  assert len(science['historical']['rows'])==8
  assert science['historical']['top_k']==5 and science['top_k']==k
  ref=science['references'][0]
  assert ref['source_verified'] and ref['page']==21 and ref['article_number']=='6' and ref['legal_text_reference']=='40-17',ref
  assert 'stabilité des prix' in ref['text']
  cases.append({'comparison_id':data['id'],'mode':mode,'top_k':k,'reference':ref,'methods':science['question'],'leaders':science['leaders'],'conclusion':science['conclusion'],'historical_difference':science['historical_difference']})
assert before=={i:digest(db.get(i)) for i in ids}
assert collections==sorted(c.name for c in services.qdrant().get_collections().collections)
result={'cases':cases,'historical_hashes':before,'historical_benchmarks_unchanged':True,'qdrant_collections_unchanged':True,'gemini_called':False,'reference_association':'Variante explicitement associée par agent aux passages déjà relus, pas une validation humaine indépendante'}
(ROOT/'experiments/comparison-question-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
for case in cases:print(json.dumps({'mode':case['mode'],'k':case['top_k'],'first_ranks':{m:v['first_relevant_rank'] for m,v in case['methods'].items()},'scores':{m:v['score'] for m,v in case['methods'].items()},'conclusion':case['conclusion']},ensure_ascii=False))
