"""Régression ciblée : question libre, références, temps et notes réels ; aucun appel Gemini."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app import db
created=[];checks=[];errors=[]
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
  page=browser.new_page(viewport={'width':1440,'height':1050});page.emulate_media(reduced_motion='reduce')
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto('http://127.0.0.1:3000/?view=comparison',wait_until='domcontentloaded')
  page.get_by_role('heading',level=1,name='Comparaison',exact=True).wait_for(timeout=60000)
  selector=page.get_by_role('combobox',name='Question du jeu d’évaluation',exact=True)
  page.wait_for_function("document.querySelector('#reference-question').options.length > 1")
  questions=page.request.get('http://127.0.0.1:8000/api/v1/questions').json()
  ref=next(q for q in questions if q.get('validated') and 'objectif principal' in q['question'])
  def compare():
   with page.expect_response(lambda r:r.url.endswith('/comparisons') and r.request.method=='POST',timeout=120000) as pending:
    page.get_by_role('button',name='Comparer les quatre méthodes',exact=True).click()
   response=pending.value;assert response.status==200,response.text();data=response.json();created.append(data['id'])
   assert not data['configuration'].get('generate'),data['configuration']
   page.get_by_role('status').filter(has_text=data['scientific_scores']['conclusion']).wait_for()
   return data
  page.get_by_label('Top-K',exact=True).fill('2')
  page.get_by_label('Votre question en français').fill('Question libre sans annotation pour contrôler la comparaison scientifique')
  free=compare();assert all(v['metrics'] is None for v in free['scientific_scores']['question'].values())
  table=page.get_by_role('table',name='Pertinence par question',exact=True)
  assert table.locator('td[colspan="7"]').count()==4
  for row in table.locator('tbody tr').all():
   assert 'aucune référence associée' in row.inner_text() and '—' not in row.inner_text()
   assert row.locator('td').last.inner_text().endswith(' ms')
  assert page.get_by_role('table',name='Benchmark historique K=5').locator('tbody tr').count()==4
  page.screenshot(path='experiments/comparison-no-reference-fixed.png',full_page=True)
  page.get_by_role('button',name='Choisir une question évaluée',exact=True).click()
  assert selector.evaluate('e=>e===document.activeElement')
  checks.append('question libre : explication explicite, quatre temps réels, aucune série de tirets, benchmark conservé et accès au sélecteur')
  selector.select_option(ref['id'])
  for mode in ['baseline','contextualized']:
   page.get_by_role('combobox',name='Contexte',exact=True).select_option(mode)
   result=compare()
   for method,values in result['scientific_scores']['question'].items():
    label={'fixed':'Fixe','recursive':'Récursif','semantic':'Sémantique','hybrid':'Hybride'}[method]
    row=table.locator('tbody tr').filter(has=page.get_by_role('rowheader',name=label,exact=True))
    assert values['score'] is not None
    assert row.locator('td').nth(6).inner_text()==f"{values['score']:.2f}"
    assert row.locator('td').nth(1).inner_text()==(str(values['first_relevant_rank']) if values['first_relevant_rank'] else 'Non retrouvé')
   checks.append(mode+' : quatre notes et rangs conformes aux valeurs API')
  page.screenshot(path='experiments/comparison-reference-fixed.png',full_page=True)
  for width in [390,768,1440]:
   page.set_viewport_size({'width':width,'height':950})
   page.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth')
  checks.append('responsive 390/768/1440 ; aucune exception JavaScript')
  assert not errors,errors
  browser.close()
 Path('experiments/comparison-empty-check.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'gemini_called':False,'real_retrieval':True,'synthetic_comparisons_cleaned':True},ensure_ascii=False,indent=2))
 print(json.dumps({'checks':checks,'page_errors':errors},ensure_ascii=False))
finally:
 with db.Session.begin() as session:
  for identity in created:
   record=session.get(db.Record,identity)
   if record:session.delete(record)
