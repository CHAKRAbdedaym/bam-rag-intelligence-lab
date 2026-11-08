"""Suivi réel du job existant après rechargement, aucune soumission de travail."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

identity='8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64'
errors=[];posts=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:posts.append(r.url) if r.method=='POST' else None)
    for attempt in range(2):
        page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
        page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
        page.locator('aside').get_by_role('button',name='Paramètres',exact=True).click()
        page.get_by_role('heading',name='Suivi des traitements',exact=True).wait_for()
        page.get_by_text(identity,exact=True).wait_for(timeout=30000)
        assert page.get_by_role('progressbar',name='Progression du traitement').count()>=1
    state=page.request.get('http://127.0.0.1:8000/api/v1/jobs/'+identity).json()
    assert state['status'] in ['started','finished']
    page.screenshot(path='experiments/jobs-real-desktop.png',full_page=True)
    page.set_viewport_size({'width':390,'height':900})
    page.wait_for_function('document.documentElement.scrollWidth <= innerWidth')
    assert not errors and not posts,(errors,posts)
    browser.close()
Path('experiments/browser-jobs-check.json').write_text(json.dumps({'job_id':identity,'real_status':state['status'],'real_progress':state['progress'],'survives_page_reload':True,'mobile_width':390,'new_jobs_submitted':False,'page_errors':errors},ensure_ascii=False,indent=2))
print('Suivi du job réel, rechargement et mobile validés ; aucune nouvelle soumission.')
