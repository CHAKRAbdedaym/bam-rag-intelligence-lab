"""Régression des références : PostgreSQL et retrieval réels, aucune génération Gemini."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import db
created=[];checks=[];errors=[]
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
  page=browser.new_page(viewport={'width':1440,'height':1050});page.emulate_media(reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
  def open_comparison():
   page.goto('http://127.0.0.1:3000/?view=comparison',wait_until='domcontentloaded')
   page.wait_for_function("document.querySelector('#reference-question')?.options.length > 1",timeout=60000)
  def compare(evaluable=True):
   with page.expect_response(lambda r:r.url.endswith('/comparisons') and r.request.method=='POST',timeout=120000) as pending:
    page.get_by_role('button',name='Comparer les quatre méthodes',exact=True).click()
   response=pending.value;assert response.status==200,response.text();result=response.json();created.append(result['id']);assert result['configuration']['generate'] is False
   page.get_by_role('status').filter(has_text=result['scientific_scores']['conclusion']).wait_for()
   table=page.get_by_role('table',name='Pertinence par question',exact=True)
   assert table.locator('tbody tr').count()==4
   for name,v in result['scientific_scores']['question'].items():
    row=table.locator('tbody tr').filter(has=page.get_by_role('rowheader',name={'fixed':'Fixe','recursive':'Récursif','semantic':'Sémantique','hybrid':'Hybride'}[name],exact=True))
    if evaluable:
     assert v['metrics'] is not None and v['score'] is not None
     assert row.locator('td').nth(6).inner_text()==f"{v['score']:.2f}"
     assert '—' not in row.inner_text()
    else:
     assert v['score'] is None and row.locator('td[colspan="7"]').count()==1
   return result
  open_comparison()
  page.get_by_role('combobox',name='Question du jeu d’évaluation',exact=True).select_option('85fa71a1-071f-47e7-8df1-542d418d14b2')
  a=compare();b=compare();assert a['scientific_scores']['reference_question_id']==b['scientific_scores']['reference_question_id']
  checks.append('ancienne question date : quatre notes disponibles lors de deux comparaisons successives')
  open_comparison();page.get_by_label('Votre question en français').fill('Quel est l’objectif principal de Bank Al-Maghrib ?')
  a=compare();b=compare();assert a['scientific_scores']['reference_question_id']==b['scientific_scores']['reference_question_id']
  assert 'déjà explicitement confirmée' in b['scientific_scores']['reference_association']
  page.get_by_role('combobox',name='Contexte',exact=True).select_option('contextualized');c=compare()
  assert c['scientific_scores']['reference_question_id']==a['scientific_scores']['reference_question_id']
  page.screenshot(path='experiments/comparison-reference-repeat.png',full_page=True)
  checks.append('même formulation BAM libre : association confirmée réutilisée, notes répétables, deux modes')
  open_comparison();page.get_by_label('Votre question en français').fill('Quel est l’objectif principal de Bank Al-Maghrib ?');compare()
  checks.append('rechargement navigateur : références et notes conservées pour la même formulation')
  page.get_by_label('Votre question en français').fill('À quelle date le recueil est-il mis à jour ?Quel est l’objectif principal de Bank Al-Maghrib ?')
  compare(evaluable=False)
  page.get_by_role('button',name='Choisir une question évaluée',exact=True).wait_for()
  assert page.get_by_role('table',name='Benchmark historique K=5').locator('tbody tr').count()==4
  checks.append('deux questions concaténées : absence de note inventée, explication et benchmark global conservés')
  assert not errors,errors
  browser.close()
 Path('experiments/comparison-reference-browser.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'gemini_called':False,'retrieval':'real','synthetic_comparisons_cleaned':True},ensure_ascii=False,indent=2))
 print(json.dumps({'checks':checks,'page_errors':errors},ensure_ascii=False))
finally:
 with db.Session.begin() as session:
  for identity in created:
   record=session.get(db.Record,identity)
   if record:session.delete(record)
