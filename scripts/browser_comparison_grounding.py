"""QA ciblée réelle de comparaison ; génération UI explicitement simulée, aucun appel fournisseur."""
import csv,io,json,os,sys,unicodedata
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from google import genai
from playwright.sync_api import sync_playwright
import pymupdf
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import db,main
reference=next(q for q in db.listing('question') if 'objectif principal' in q.get('question','').lower() and q.get('validated'))
question='Quel est l’objectif principal de Bank Al-Maghrib ?'
checks=[];errors=[];synthetic=[]
# Préparer une réponse via FastAPI/SQL/retrieval réels avec SDK simulé ; jamais un score fabriqué.
def fake_generation(**kw):return iter([SimpleNamespace(text='Réponse synthétique pour tester l’affichage des citations [S1].')])
try:
 with patch.dict(os.environ,{'GEMINI_API_KEY':'synthetic-sdk-only'}),patch.object(genai,'Client',return_value=SimpleNamespace(models=SimpleNamespace(generate_content_stream=fake_generation),close=lambda:None)):
  mocked=TestClient(main.app).post('/api/v1/comparisons',json={'question':question,'top_k':2,'mode':'baseline','reference_question_id':reference['id'],'reference_confirmed':True,'generate':True}).json()
  synthetic.append(mocked['id'])
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
  page=browser.new_page(viewport={'width':1440,'height':1050});page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(os.getenv('UI_BASE_URL','http://127.0.0.1:3000'),wait_until='domcontentloaded');page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
  page.locator('aside').get_by_role('button',name='Comparaison',exact=True).click()
  def compare():
   with page.expect_response(lambda r:r.url.endswith('/comparisons') and r.request.method=='POST',timeout=120000) as pending:
    page.get_by_role('button',name='Comparer les quatre méthodes',exact=True).click()
   response=pending.value;assert response.status==200,response.text()
   data=response.json();page.get_by_role('status').filter(has_text=data['scientific_scores']['conclusion']).wait_for();table=page.get_by_role('table',name='Pertinence par question',exact=True);table.wait_for()
   assert table.locator('tbody tr').count()==4
   assert page.get_by_role('table',name='Benchmark historique K=5',exact=True).locator('tbody tr').count()==4
   for method,v in data['scientific_scores']['question'].items():
    label={'fixed':'Fixe','recursive':'Récursif','semantic':'Sémantique','hybrid':'Hybride'}[method]
    row=table.locator('tbody tr').filter(has=page.get_by_role('rowheader',name=label,exact=True))
    assert (f"{v['score']:.2f}" if v['score'] is not None else 'Score non disponible') in row.inner_text()
    if v['metrics'] is None:
     assert row.locator('td[colspan="7"]').count()==1
     assert 'aucune référence associée' in row.inner_text()
    else:
     assert row.locator('td').nth(1).inner_text()==(str(v['first_relevant_rank']) if v['first_relevant_rank'] else 'Non retrouvé')
   return data
  page.get_by_label('Top-K',exact=True).fill('2')
  page.get_by_label('Votre question en français').fill('Question libre sans annotation pour contrôler la comparaison scientifique')
  free=compare();assert free['scientific_scores']['leaders']==[]
  page.get_by_text('Cette question ne dispose pas encore d’une référence de validation.',exact=True).wait_for()
  assert 'Impossible' in page.get_by_role('status').filter(has_text='Impossible de déterminer').inner_text()
  assert free['scientific_scores']['historical']['rows'] and 'K=2' in free['scientific_scores']['historical_difference']
  checks.append('question libre : aucune note individuelle ni gagnant ; historique K=5 disponible malgré K=2')
  selector=page.get_by_role('combobox',name='Question du jeu d’évaluation',exact=True)
  selector.select_option(reference['id']);assert page.get_by_label('Votre question en français').input_value()==reference['question']
  known=compare();assert all(v['score'] is not None for v in known['scientific_scores']['question'].values())
  page.get_by_text('stabilité des prix',exact=False).first.wait_for()
  assert page.get_by_role('link',name='Page PDF 21',exact=True).get_attribute('href').endswith('#page=21')
  checks.append('question du dataset : texte attendu, loi/article/page et statut des références visibles')
  page.get_by_label('Votre question en français').fill(question)
  with page.expect_response(lambda r:r.url.endswith('/comparisons') and r.request.method=='POST') as pending:
   page.get_by_role('button',name='Comparer les quatre méthodes',exact=True).click()
  assert pending.value.status==409
  page.get_by_role('alert').filter(has_text='Confirmez explicitement').wait_for()
  page.get_by_role('checkbox',name='Je confirme que la référence sélectionnée convient à cette nouvelle formulation.',exact=True).check()
  results=[]
  for mode in ['baseline','contextualized']:
   for k in [2,5]:
    page.get_by_role('combobox',name='Contexte',exact=True).select_option(mode);page.get_by_label('Top-K',exact=True).fill(str(k))
    result=compare();results.append(result)
    science=result['scientific_scores']
    assert science['top_k']==k and science['historical']['top_k']==5
    assert science['conclusion'] in page.locator('main').inner_text()
    if mode=='baseline' and k==2:
     assert science['leaders']==['hybrid','semantic']
     assert science['question']['semantic']['first_relevant_rank']==2
     assert abs(science['question']['semantic']['score']-69.582541375001)<1e-8
    checks.append(mode+f' K={k} : scores/rangs API = interface, égalités explicites')
  current=results[-1]
  exported=page.request.get(f"http://127.0.0.1:8000/api/v1/exports/{current['id']}?format=json").json()
  assert exported['scientific_scores']==current['scientific_scores']
  rows=list(csv.DictReader(io.StringIO(page.request.get(f"http://127.0.0.1:8000/api/v1/exports/{current['id']}?format=csv").text())))
  assert len(rows)==4
  for row in rows:assert abs(float(row['scientific_score'])-current['scientific_scores']['question'][row['method']]['score'])<1e-9
  html=page.request.get(f"http://127.0.0.1:8000/api/v1/exports/{current['id']}?format=html").text()
  assert 'quatre stratégies' in html and 'Pertinence par question' in html
  with page.expect_download(timeout=120000) as download:page.get_by_role('link',name='Exporter PDF',exact=True).click()
  download.value.save_as('experiments/comparison-question-report.pdf')
  with pymupdf.open('experiments/comparison-question-report.pdf') as pdf:
   text=unicodedata.normalize('NFKC',''.join(p.get_text() for p in pdf))
   assert '84.0000' in text and 'Conclusion pour cette question' in text
  checks.append('exports JSON/CSV/HTML/PDF actuels cohérents avec API et interface')
  # Empêcher toute génération distante : seule la phase UI de réponses utilise une réponse SDK simulée.
  page.get_by_role('combobox',name='Contexte',exact=True).select_option('baseline');page.get_by_label('Top-K',exact=True).fill('2')
  path='**/api/v1/comparisons'
  page.route(path,lambda route:route.fulfill(status=200,json=mocked))
  page.get_by_role('checkbox',name='Générer les quatre réponses Gemini',exact=True).check()
  compare()
  page.get_by_text('Réponse synthétique pour tester l’affichage des citations',exact=False).first.wait_for()
  card=page.get_by_role('heading',name='Découpage fixe',exact=True).locator('..')
  card.get_by_role('button',name='[S1]',exact=True).click();page.get_by_role('dialog').wait_for()
  expected=mocked['results']['fixed']['answer']['generation_hits'][0]['pdf_page_start']
  assert '#page='+str(expected) in page.get_by_role('link',name='Consulter la page PDF').get_attribute('href');page.keyboard.press('Escape')
  checks.append('quatre réponses simulées étiquetées, contrôles séparés du retrieval et citation vers la source réellement transmise')
  page.unroute(path)
  unavailable=deepcopy(mocked)
  for result in unavailable['results'].values():
   result.pop('answer',None);result['generation_error']='Quota Gemini épuisé ; passages conservés.'
  page.route(path,lambda route:route.fulfill(status=200,json=unavailable))
  compare();page.get_by_role('alert').filter(has_text='Quota Gemini épuisé').first.wait_for();assert page.get_by_role('alert').filter(has_text='Quota Gemini épuisé').count()==4
  assert page.get_by_role('table',name='Pertinence par question').locator('tbody tr').count()==4
  checks.append('quota indisponible simulé : quatre retrievals conservés sans fausse réponse')
  page.unroute(path)
  for width in [1440,768,390]:
   page.set_viewport_size({'width':width,'height':1050})
   page.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=5000)
   checks.append('responsive '+str(width))
  page.screenshot(path='experiments/comparison-grounding-mobile.png',full_page=False)
  page.set_viewport_size({'width':1440,'height':1050});page.get_by_role('table',name='Pertinence par question').scroll_into_view_if_needed();page.screenshot(path='experiments/comparison-grounding-scientific.png',full_page=False)
  assert not errors,errors
  browser.close()
 result={'checks':checks,'page_errors':errors,'provider_called':False,'generation_ui':'mocked, SDK simulated and labelled','retrieval_and_scores':'real','data_exports_verified':True}
 (ROOT/'experiments/browser-comparison-grounding.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print(json.dumps(result,ensure_ascii=False))
finally:
 with db.Session.begin() as session:
  for identity in synthetic:
   record=session.get(db.Record,identity)
   if record:session.delete(record)
