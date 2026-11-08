"""Parcours navigateur sur les index réellement disponibles, aucune génération distante."""
import json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
question='Quel est l’objectif principal de Bank Al-Maghrib ?'
checks=[];errors=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':1100})
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
 page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=90000)
 for name in ['Découpage fixe','Découpage récursif','Découpage sémantique']:
  page.locator('aside').get_by_role('button',name=name,exact=True).click()
  page.get_by_role('heading',name=name,level=1,exact=True).wait_for()
  page.get_by_label('Votre question en français').fill(question)
  page.get_by_role('button',name='Rechercher les passages',exact=True).click()
  page.locator('button.source').first.wait_for(timeout=120000)
  # Le corpus complet peut modifier les rangs : vérifier la source connue dans Top-K,
  # puis sa citation, sans imposer artificiellement que les trois méthodes la classent première.
  source=page.locator('button.source').filter(has=page.locator('b').filter(has_text=re.compile(r'^Page 21$'))).first
  source.wait_for(timeout=10000)
  source.click();page.get_by_role('heading',name='Texte original',exact=True).wait_for()
  assert '#page=21' in page.get_by_role('link',name='Consulter la page PDF',exact=True).get_attribute('href')
  page.get_by_role('button',name='Fermer',exact=True).click();checks.append(name+' : recherche et source PDF')
 page.locator('aside').get_by_role('button',name='Comparaison',exact=True).click()
 page.get_by_role('heading',name='Comparaison',level=1,exact=True).wait_for()
 page.get_by_label('Votre question en français').fill(question)
 page.get_by_role('button',name='Comparer les quatre méthodes',exact=True).click()
 page.get_by_role('heading',name='Analyse des sources',exact=True).wait_for(timeout=120000)
 assert page.locator('button.source').count()==20
 page.screenshot(path='experiments/comparison-real-desktop.png',full_page=True);checks.append('comparaison quatre stratégies, 20 sources')
 page.locator('aside').get_by_role('button',name='Évaluation scientifique',exact=True).click()
 page.get_by_role('button',name='Charger les derniers résultats enregistrés',exact=True).click()
 page.locator('table').first.locator('tbody tr').first.wait_for(timeout=60000)
 benchmarks=page.request.get('http://127.0.0.1:8000/api/v1/benchmarks').json()
 expected=next(b for b in benchmarks if b.get('metric_version')=='source-coverage-v3' and b.get('retrieval_type')!='hierarchical')
 assert page.locator('table').first.locator('tbody tr').count()==len(expected['rows'])
 page.locator('.recharts-surface').first.wait_for()
 for title in ['Latence moyenne du retrieval','Tailles des chunks des index actifs','Volume et durée de construction']:
  page.get_by_role('heading',name=title,exact=True).wait_for()
 assert page.locator('.recharts-surface').count() >= 3
 checks.append('graphiques latences, distribution des tokens et tableau de construction réels')
 page.screenshot(path='experiments/evaluation-real-desktop.png',full_page=False);checks.append('benchmark enregistré, '+str(len(expected['rows']))+' mesures et graphique')
 report=page.get_by_role('link',name='Exporter HTML',exact=True).get_attribute('href')
 response=page.request.get("http://127.0.0.1:3000"+report)
 assert response.status==200 and 'Rapport' in response.text();checks.append('rapport HTML réel')
 with page.expect_download(timeout=120000) as pending_download:
  page.get_by_role('link',name='Exporter PDF',exact=True).click()
 download=pending_download.value
 download.save_as('experiments/benchmark-download.pdf')
 import pymupdf
 with pymupdf.open('experiments/benchmark-download.pdf') as document:
  assert len(document)>0 and 'BAM RAG' in document[0].get_text()
 checks.append('rapport PDF réel téléchargé depuis le navigateur')
 for width in [768,390]:
  page.set_viewport_size({'width':width,'height':900})
  page.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=5000)
  overflow=page.evaluate("Array.from(document.querySelectorAll('body *')).filter(e=>e.getBoundingClientRect().right>window.innerWidth+1).slice(0,15).map(e=>({tag:e.tagName,class:e.className,right:e.getBoundingClientRect().right}))")
  Path('experiments/responsive-overflow.json').write_text(json.dumps({'width':width,'elements':overflow},default=str,indent=2))
  assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
  checks.append('résultats responsive '+str(width))
 browser.close()
assert not errors,errors
Path('experiments/browser-rag-check.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'gemini_called':False},ensure_ascii=False,indent=2))
print(json.dumps({'checks':len(checks),'page_errors':errors,'gemini_called':False}))
