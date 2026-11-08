"""Huit pipelines réels de retrieval/SQL/Redis ; SDK Gemini simulé et inspecté."""
import json,os,re,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from google import genai
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import db,services
from app.main import app
client=TestClient(app);created=[];checks=[]
try:
 with patch.dict(os.environ,{'GEMINI_API_KEY':'synthetic-sdk-only'}):
  for method in ['fixed','recursive','semantic','hybrid']:
   for mode in ['baseline','contextualized']:
    identity=client.post('/api/v1/conversations',json={'method':method,'mode':mode,'title':'QA contexte structuré simulé'}).json()['id'];created.append(identity)
    calls=[]
    def generate(**kwargs):
     calls.append(kwargs)
     return iter([SimpleNamespace(text='Réponse synthétique de contrôle du mapping des sources [S1].')])
    with patch.object(genai,'Client',return_value=SimpleNamespace(models=SimpleNamespace(generate_content_stream=generate),close=lambda:None)):
     response=client.post(f'/api/v1/conversations/{identity}/messages',json={'question':'Quel est l’objectif principal de Bank Al-Maghrib ?','method':method,'mode':mode,'top_k':5})
    events=[json.loads(line) for line in response.text.splitlines()]
    assert events[-1].get('done') and len(calls)==1,response.text
    source=events[0]['sources'];used=source['generation_hits'];mapping=source['source_map']
    assert source['index']['method']==method and source['index']['mode']==mode
    assert set(h['id'] for h in used)<=set(h['id'] for h in source['hits'])
    metadata=[json.loads(x) for x in re.findall(r'Métadonnées documentaires \(contexte, non obligations\) : (\{[^\n]+\})',calls[0]['contents'])]
    assert [m['chunk_id'] for m in metadata]==[h['id'] for h in used]
    for n,h in enumerate(used,1):
     assert mapping['S'+str(n)]['chunk_id']==h['id']
     assert json.dumps(h['source_text'],ensure_ascii=False) in calls[0]['contents']
     assert metadata[n-1]['page_pdf_debut']==h['pdf_page_start']
    for h in source['hits'][len(used):]:assert h['id'] not in calls[0]['contents']
    if method=='hybrid':assert all(h['provenance'] for h in used)
    reopened=next(c for c in client.get('/api/v1/conversations').json() if c['id']==identity)
    assert reopened['messages'][-1]['sources']['source_map']==mapping
    assert reopened['messages'][-1]['answer_quality']['citations_valid']
    assert source['context_tokens_embedding_tokenizer']<=4000
    checks.append({'method':method,'mode':mode,'retrieved':len(source['hits']),'transmitted':len(used),'source_ids_match_sdk':True,'persisted_mapping':True})
finally:
 for identity in created:client.delete('/api/v1/conversations/'+identity)
assert not any(c['id'] in created for c in db.listing('conversation'))
result={'checks':checks,'retrieval':'real','postgres':'real','redis':'real','sdk_generation':'mocked, explicitly synthetic','provider_called':False,'synthetic_records_cleaned':True}
(ROOT/'experiments/grounded-contexts-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps(result,ensure_ascii=False))
