"""QA UI/présentation en lecture seule ; aucune génération, indexation ou benchmark."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
base=os.getenv('UI_BASE_URL','http://127.0.0.1:3000');errors=[];checks=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1440,'height':1050});page.emulate_media(reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
 def stable():page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=90000)
 page.goto(base,wait_until='domcontentloaded');stable()
 status=page.request.get(base+'/api/v1/status').json();science=page.request.get(base+'/api/v1/scientific-scores').json()
 page.locator('.benchmark-number').wait_for(timeout=90000)
 expected=max(r['score'] for r in science['rows'] if r['mode']=='contextualized')
 assert f'{expected:.2f}' in page.locator('.benchmark-number').inner_text()
 assert page.locator('.strategy-card').count()==4
 assert str(len([i for i in status['indexes'] if i['active']])) in page.locator('.metric').nth(2).inner_text()
 for name in ['Explorer','Interroger','Analyser','Configuration']:assert page.locator('.nav-group-label').filter(has_text=name).count()==1
 checks.append('dashboard : quatre stratégies, statistiques et meilleure note comparées au backend')
 page.screenshot(path='experiments/ui-dashboard-desktop.png')
 for label in ['Découpage fixe','Découpage récursif','Découpage sémantique','Assistant hybride']:
  page.locator('aside').get_by_role('button',name=label,exact=True).click()
  page.get_by_role('heading',name=label,exact=True,level=1).wait_for()
  assert page.get_by_role('region',name='Historique des conversations').is_visible()
  assert page.get_by_role('region',name='Historique des conversations').locator(':scope > button').filter(has_text='Nouvelle conversation').is_visible()
  assert page.get_by_role('button',name='Rechercher les passages',exact=True).is_disabled()
  assert page.get_by_role('button',name='Interroger Gemini',exact=True).is_disabled()
 checks.append('quatre assistants : panneau historique et contrôles conservés')
 page.screenshot(path='experiments/ui-assistant-desktop.png')
 for label in ['Comparaison','Explorateur documentaire','Évaluation scientifique','Paramètres']:
  page.locator('aside').get_by_role('button',name=label,exact=True).click();page.get_by_role('heading',name=label,exact=True,level=1).wait_for()
 checks.append('navigation des écrans comparaison, documents, évaluation et paramètres')
 page.get_by_role('button',name='Changer le thème',exact=True).click();assert page.evaluate('document.documentElement.dataset.theme')=='dark'
 page.reload(wait_until='domcontentloaded');stable();page.wait_for_function("document.documentElement.dataset.theme === 'dark'")
 page.get_by_role('button',name='Changer le thème',exact=True).click();page.wait_for_function("document.documentElement.dataset.theme === 'light'")
 page.get_by_role('button',name='Réduire la navigation',exact=True).click();assert page.locator('aside').evaluate('e=>e.getBoundingClientRect().width')<100
 page.get_by_role('button',name='Réduire la navigation',exact=True).click()
 checks.append('thème persistant après reload et navigation rétractable au clavier')
 for width in [768,390]:
  page.set_viewport_size({'width':width,'height':950})
  page.get_by_role('button',name='Ouvrir la navigation',exact=True).click()
  assert page.locator('aside').is_visible()
  page.keyboard.press('Escape');assert not page.locator('aside').is_visible()
  page.get_by_role('button',name='Ouvrir la navigation',exact=True).click()
  page.locator('aside').get_by_role('button',name='Assistant hybride',exact=True).click()
  assert not page.locator('aside').is_visible()
  if width==390:
   page.get_by_role('button',name='Historique des conversations',exact=True).click();assert page.get_by_role('region',name='Historique des conversations').is_visible()
   page.get_by_role('button',name='Historique des conversations',exact=True).click()
  page.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=5000)
  checks.append('navigation mobile et absence de débordement '+str(width))
 page.screenshot(path='experiments/ui-assistant-mobile.png')
 for width in [390,768,1440]:
  page.set_viewport_size({'width':width,'height':950})
  for view,title in [('dashboard','BAM RAG Intelligence Lab'),('documents','Explorateur documentaire'),('evaluation','Évaluation scientifique'),('settings','Paramètres')]:
   page.goto(base+'/?view='+view,wait_until='domcontentloaded')
   page.get_by_role('heading',name=title,exact=True,level=1).wait_for(timeout=90000)
   page.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=5000)
  checks.append('dashboard, explorateur, évaluation et paramètres responsive '+str(width))
 page.set_viewport_size({'width':1440,'height':1050});page.goto(base+'/presentation',wait_until='domcontentloaded')
 page.get_by_role('heading',level=1).wait_for(timeout=90000)
 page.get_by_role('button',name='Écran 8 — Résultats scientifiques',exact=True).click()
 table=page.get_by_role('table',name='Métriques scientifiques enregistrées');table.wait_for(timeout=90000)
 assert table.locator('tbody tr').count()==4
 for row in science['rows']:
  if row['mode']=='contextualized':assert f"{row['score']:.2f}" in page.locator('.score-bars').inner_text()
 checks.append('présentation : métriques et quatre notes réellement enregistrées')
 for i in range(9):
  page.get_by_role('button',name=f'Écran {i+1} — '+['Problématique','Architecture','Trois segmentations','Métadonnées','Fusion hybride','Génération sourcée','Une question réelle','Résultats scientifiques','Conclusion'][i],exact=True).click()
  page.get_by_role('region',name=f'Écran {i+1} : '+['Problématique','Architecture','Trois segmentations','Métadonnées','Fusion hybride','Génération sourcée','Une question réelle','Résultats scientifiques','Conclusion'][i],exact=True).wait_for()
  if i==6:
   example=page.get_by_role('table',name='Exemple réel enregistré');example.wait_for(timeout=90000)
   assert example.locator('tbody tr').count()==4
   page.get_by_role('combobox',name='Mode de l’exemple').select_option('contextualized')
   assert example.locator('tbody tr').count()==4
 checks.append('neuf écrans de présentation et exemple persistant dans les deux modes')
 page.keyboard.press('Home');page.get_by_role('region',name='Écran 1 : Problématique').wait_for()
 page.keyboard.press('ArrowRight');page.get_by_role('region',name='Écran 2 : Architecture').wait_for()
 page.keyboard.press('ArrowLeft');page.get_by_role('region',name='Écran 1 : Problématique').wait_for()
 page.get_by_role('button',name='Passer en plein écran').click();page.wait_for_function('!!document.fullscreenElement')
 page.get_by_role('button',name='Quitter le plein écran').click();page.wait_for_function('!document.fullscreenElement')
 checks.append('présentation : navigation clavier et plein écran')
 page.get_by_role('button',name='Écran 8 — Résultats scientifiques').click();page.screenshot(path='experiments/ui-presentation-results.png')
 for width in [1440,768,390]:
  page.set_viewport_size({'width':width,'height':950})
  for i in [0,1,2,4,6,7,8]:
   page.get_by_role('button',name=f'Écran {i+1} — '+['Problématique','Architecture','Trois segmentations','Métadonnées','Fusion hybride','Génération sourcée','Une question réelle','Résultats scientifiques','Conclusion'][i],exact=True).click()
   page.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=5000)
  checks.append('présentation responsive '+str(width))
 page.get_by_role('button',name='Changer le thème',exact=True).click();page.wait_for_function("document.documentElement.dataset.theme === 'dark'")
 page.screenshot(path='experiments/ui-presentation-dark-mobile.png')
 page.goto(base+'/?view=evaluation',wait_until='domcontentloaded');page.get_by_role('heading',name='Évaluation scientifique',exact=True,level=1).wait_for(timeout=90000)
 checks.append('liens de démonstration directs et thème partagé avec l’application')
 assert not errors,errors
 browser.close()
Path('experiments/ui-design-browser-check.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'provider_called':False,'benchmark_started':False},ensure_ascii=False,indent=2))
print(json.dumps({'checks':checks,'page_errors':errors},ensure_ascii=False))
