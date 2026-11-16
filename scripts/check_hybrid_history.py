"""PostgreSQL/Redis/Qdrant réels, Gemini simulé ; CRUD et navigateur des quatre assistants."""
import json, os, sys, uuid
from urllib.request import Request, urlopen
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import main, services
client=TestClient(main.app)
created=[];checks=[];errors=[]
def remote_search(**params):
 # Réutilise le modèle déjà chargé dans le backend, sans deuxième copie en RAM.
 request=Request('http://127.0.0.1:8000/api/v1/retrieval',data=json.dumps(params).encode(),headers={'Content-Type':'application/json'},method='POST')
 with urlopen(request,timeout=120) as response:return json.load(response)

prefix='QA-HYB-'+uuid.uuid4().hex[:8]
labels={'fixed':'Découpage fixe','recursive':'Découpage récursif','semantic':'Découpage sémantique','hybrid':'Assistant hybride'}
try:
 with patch.dict(os.environ,{'GEMINI_API_KEY':'synthetic-test-only'}), patch.object(services,'search',side_effect=remote_search):
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
   page=browser.new_page(viewport={'width':1440,'height':1000})
   page.on('pageerror',lambda e:errors.append(str(e)))
   for method,label in labels.items():
    ids=[]
    for suffix in ['A','B']:
     c=client.post('/api/v1/conversations',json={'method':method,'mode':'contextualized','title':f'{prefix}-{method}-{suffix}'}).json()['id'];ids.append(c);created.append(c)
     for turn in range(2 if suffix=='A' else 1):
      with patch.object(services,'generate',return_value=iter([SimpleNamespace(text=f'Réponse synthétique QA {method}-{suffix}-{turn} [S1].')])):
       r=client.post(f'/api/v1/conversations/{c}/messages',json={'question':'Quel est l’objectif principal de Bank Al-Maghrib ?' if not turn else 'Et où est situé son siège ?','method':method,'mode':'contextualized'})
      events=[json.loads(line) for line in r.text.splitlines()]
      assert events[-1].get('done') and not events[-1]['invalid_citations']
    a,b=ids
    records=client.get('/api/v1/conversations').json();conv=next(c for c in records if c['id']==a)
    assert [m['role'] for m in conv['messages']]==['user','assistant','user','assistant']
    assert all(m['mode']=='contextualized' and m['method']==method for m in conv['messages'])
    assert records.index(next(c for c in records if c['id']==b))<records.index(conv)
    # Échec Gemini : aucun couple partiel persisté ni doublon.
    with patch.object(services,'generate',side_effect=RuntimeError('synthetic-stream-failure')):
     failed=client.post(f'/api/v1/conversations/{a}/messages',json={'question':'Question de test après erreur','method':method,'mode':'baseline'})
    assert json.loads(failed.text.splitlines()[-1])['error_code']=='GEMINI_STREAM_ERROR'
    assert len(next(c for c in client.get('/api/v1/conversations').json() if c['id']==a)['messages'])==4
    assert client.post(f'/api/v1/conversations/{a}/messages',json={'question':'Méthode incompatible','method':'fixed' if method!='fixed' else 'hybrid'}).status_code==404
    page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded');page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    page.locator('aside').get_by_role('button',name=label,exact=True).click()
    assert page.get_by_role('region',name='Réponse enregistrée',exact=True).count()==0
    page.get_by_role('button',name=f'{prefix}-{method}-A',exact=True).click()
    assert page.get_by_role('region',name='Votre message',exact=True).count()==2
    assert page.get_by_role('region',name='Réponse enregistrée',exact=True).count()==2
    assert page.get_by_role('combobox',name='Contexte',exact=True).input_value()=='contextualized'
    page.get_by_role('button',name='[S1]',exact=True).first.click();page.get_by_role('dialog').wait_for()
    assert '#page=' in page.get_by_role('link',name='Consulter la page PDF').get_attribute('href');page.keyboard.press('Escape')
    page.reload(wait_until='domcontentloaded');page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    page.locator('aside').get_by_role('button',name=label,exact=True).click();page.get_by_role('button',name=f'{prefix}-{method}-A',exact=True).click()
    page.once('dialog',lambda d:d.accept(f'{prefix}-{method}-renommée'))
    with page.expect_response(lambda r:r.url.endswith('/conversations/'+a) and r.request.method=='PATCH',timeout=60000) as renamed:
     page.get_by_role('button',name=f'{prefix}-{method}-A',exact=True).locator('..').get_by_role('button',name='Renommer',exact=True).click()
    assert renamed.value.status==200,renamed.value.text()
    page.get_by_role('button',name=f'{prefix}-{method}-renommée',exact=True).wait_for()
    page.get_by_label('Votre question en français').fill('Brouillon à effacer')
    with page.expect_response(lambda r:r.url.endswith('/conversations') and r.request.method=='POST') as response:
     page.get_by_role('button',name='Nouvelle conversation',exact=True).click()
    empty=response.value.json()['id'];created.append(empty)
    page.wait_for_function("document.querySelector('#question').value === ''")
    assert page.get_by_role('region',name='Réponse enregistrée',exact=True).count()==0
    page.get_by_role('button',name=f'{prefix}-{method}-B',exact=True).click()
    assert page.get_by_role('region',name='Réponse enregistrée',exact=True).count()==1
    page.get_by_role('button',name=f'{prefix}-{method}-renommée',exact=True).locator('..').get_by_role('button',name='Supprimer',exact=True).click()
    page.get_by_role('button',name=f'{prefix}-{method}-renommée',exact=True).wait_for(state='detached')
    assert page.get_by_role('region',name='Réponse enregistrée',exact=True).count()==1
    page.get_by_role('button',name=f'{prefix}-{method}-B',exact=True).locator('..').get_by_role('button',name='Supprimer',exact=True).click()
    page.get_by_role('button',name=f'{prefix}-{method}-B',exact=True).wait_for(state='detached')
    assert page.get_by_role('region',name='Réponse enregistrée',exact=True).count()==0
    checks.append(method+': deux échanges, modes/sources/citations, ordre, erreur atomique, isolation, reload, renommage, nouvelle conversation et suppression')
    print('Historique vérifié : '+method,flush=True)
   assert not errors,errors
   browser.close()
 Path('experiments/hybrid-history-check.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'postgres':'real','qdrant':'real','redis':'real','gemini':'mocked','retrieval':'real backend HTTP; existing model reused','synthetic_records_cleaned':True},ensure_ascii=False,indent=2))
 print(json.dumps({'checks':checks,'gemini_called':False},ensure_ascii=False))
finally:
 for identity in created: client.delete('/api/v1/conversations/'+identity)
