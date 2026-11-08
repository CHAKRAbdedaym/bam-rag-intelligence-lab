"""Intégration RAG réel + PostgreSQL ; génération explicitement simulée, aucun appel Gemini."""
import json,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from fastapi.testclient import TestClient
from app.main import app
from app import services
client=TestClient(app)
conversation=client.post('/api/v1/conversations',json={'method':'fixed','title':'Contrôle intégré avec génération simulée'}).json()['id']
def grounded_mock(question, hits):
    rank=next(i for i,h in enumerate(hits,1) if h.get('legal_text_reference')=='40-17' and h.get('article_number')=='6' and 'stabilité des prix' in h['source_text'])
    return iter([SimpleNamespace(text=f'La Banque a pour objectif principal la stabilité des prix [S{rank}].')])
try:
    with patch.object(services,'generate',side_effect=grounded_mock):
        response=client.post('/api/v1/conversations/'+conversation+'/messages',json={'method':'fixed','mode':'baseline','question':'Quel est l’objectif principal de Bank Al-Maghrib ?','top_k':5})
    assert response.status_code==200,response.text
    events=[json.loads(line) for line in response.text.splitlines()]
    assert any(h.get('legal_text_reference')=='40-17' and h.get('article_number')=='6' for h in events[0]['sources']['hits'])
    assert events[-1]['done'] and not events[-1]['invalid_citations']
    reopened=next(c for c in client.get('/api/v1/conversations').json() if c['id']==conversation)
    assert len(reopened['messages'])==2
    assert any(h.get('article_number')=='6' and h.get('legal_text_reference')=='40-17' for h in reopened['messages'][1]['sources']['hits'])
    first_question=reopened['messages'][0]['text']
    previous_answer=reopened['messages'][1]['text']
    with patch.object(services,'generate',return_value=iter([SimpleNamespace(text='Réponse synthétique de contrôle du suivi [S1].')])):
        followup=client.post('/api/v1/conversations/'+conversation+'/messages',json={'method':'fixed','mode':'baseline','question':'Et où se trouve son siège ?','top_k':5})
    assert followup.status_code==200,followup.text
    followup_events=[json.loads(line) for line in followup.text.splitlines()]
    reformulated=followup_events[0]['sources']['retrieval_question']
    assert first_question in reformulated and 'Et où se trouve son siège ?' in reformulated
    assert previous_answer not in reformulated
    assert followup_events[-1]['done']
    final_conversation=next(c for c in client.get('/api/v1/conversations').json() if c['id']==conversation)
    assert len(final_conversation['messages'])==4
    assert len(final_conversation['messages'][3]['sources']['hits'])>0
    assert client.post('/api/v1/conversations/'+conversation+'/messages',json={'method':'semantic','question':'Question incompatible'}).status_code==404
    Path('experiments/chat-integration-mocked-generation.json').write_text(json.dumps({'retrieval':'real','postgres_persistence':'real','generation':'mocked','gemini_real_call':False,'citations_valid':True,'reopened_messages':4,'followup_user_context_verified':True,'previous_assistant_answer_excluded_from_retrieval_query':True,'assistant_method_isolation':True},indent=2))
    print('Retrieval et persistance réels ; génération simulée ; citations et réouverture validées.')
finally:client.delete('/api/v1/conversations/'+conversation)
