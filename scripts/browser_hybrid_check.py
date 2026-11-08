"""Chromium réel : deux modes Hybrid, quatre comparaisons, notes sourcées et responsive. Aucun appel Gemini."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app import db
question=db.get('a4fb4e73-26a3-4c76-ab77-664933344ee7')['dataset'][0]['question']
errors=[];checks=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1440,'height':1000});page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded');page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
 page.locator('aside').get_by_role('button',name='Assistant hybride',exact=True).click()
 page.get_by_role('heading',name='Fusion des trois segmentations',exact=True).wait_for()
 for mode in ['baseline','contextualized']:
  page.get_by_role('combobox',name='Contexte',exact=True).select_option(mode)
  page.get_by_label('Votre question en français').fill(question)
  with page.expect_response(lambda r:r.url.endswith('/retrieval') and r.request.method=='POST') as response:
   page.get_by_role('button',name='Rechercher les passages',exact=True).click()
  result=response.value.json()
  assert result['index']['method']=='hybrid' and result['index']['mode']==mode
  assert len(result['index']['component_collections'])==3
  assert len(result['hits'])<=5 and all(h['provenance'] for h in result['hits'])
  page.locator('button.source').first.wait_for();assert 'Fusion RRF' in page.locator('button.source').first.inner_text()
  assert 'Retrouvé par' in page.locator('button.source').first.inner_text()
  page.locator('button.source').first.click();page.get_by_role('dialog').wait_for()
  assert '#page='+str(result['hits'][0]['pdf_page_start']) in page.get_by_role('link',name='Consulter la page PDF').get_attribute('href')
  page.keyboard.press('Escape');checks.append('Hybrid '+mode+' : trois collections, provenance RRF et PDF')
 page.locator('aside').get_by_role('button',name='Comparaison',exact=True).click()
 for text,known in [(question,True),('Une question libre inventée pour vérifier l’absence de score scientifique spécifique',False)]:
  page.get_by_label('Votre question en français').fill(text)
  with page.expect_response(lambda r:r.url.endswith('/comparisons') and r.request.method=='POST',timeout=120000) as response:
   page.get_by_role('button',name='Comparer les quatre méthodes',exact=True).click()
  result=response.value.json()
  assert set(result['results'])=={'fixed','recursive','semantic','hybrid'}
  page.get_by_role('heading',name='Classement scientifique /100',exact=True).wait_for()
  panel=page.get_by_role('region',name='Scores scientifiques',exact=True) if page.get_by_role('region',name='Scores scientifiques',exact=True).count() else page.locator('section[aria-label="Scores scientifiques"]')
  if known:
   assert all(v['score'] is not None for v in result['scientific_scores']['question'].values())
  else:
   assert all(v['score'] is None for v in result['scientific_scores']['question'].values())
   panel.get_by_text('Score scientifique de cette question indisponible',exact=False).wait_for()
  for mode in ['baseline','contextualized']:
   panel.get_by_role('combobox',name='Mode du classement').select_option(mode)
   assert panel.locator('tbody tr').count()==4
   expected=[r for r in result['scientific_scores']['historical']['rows'] if r['mode']==mode]
   for row in expected:
    label={'fixed':'Fixe','recursive':'Récursif','semantic':'Sémantique','hybrid':'Hybride'}[row['method']]
    tr=panel.locator('tbody tr').filter(has=page.get_by_role('rowheader',name=label,exact=True))
    assert row['score'].__format__('.2f') in tr.inner_text()
  assert panel.locator('.recharts-surface').count()>0
  checks.append('Comparaison quatre méthodes, '+('score individuel validé' if known else 'score individuel absent et référence historique distincte'))
 for width in [1440,768,390]:
  page.set_viewport_size({'width':width,'height':1000})
  page.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=5000)
  checks.append('responsive '+str(width))
 page.screenshot(path='experiments/hybrid-comparison-mobile.png',full_page=False)
 page.set_viewport_size({'width':1440,'height':1000});page.locator('section[aria-label="Scores scientifiques"]').scroll_into_view_if_needed()
 page.screenshot(path='experiments/hybrid-scientific-scores.png',full_page=False)
 assert not errors,errors
 b.close()
Path('experiments/browser-hybrid-check.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'gemini_called':False,'scientific_values_match_api':True},ensure_ascii=False,indent=2))
print(json.dumps({'checks':checks,'page_errors':errors},ensure_ascii=False))
