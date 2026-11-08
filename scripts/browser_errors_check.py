"""Erreurs frontend injectées et identifiées comme telles ; aucun appel Gemini."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

errors=[];checks=[];created=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':900})
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
    page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    page.locator('aside').get_by_role('button',name='Découpage fixe',exact=True).click()
    assert page.get_by_role('button',name='Rechercher les passages',exact=True).is_disabled()
    page.get_by_label('Votre question en français').fill('  ')
    assert page.get_by_role('button',name='Rechercher les passages',exact=True).is_disabled()
    checks.append('question vide interdite')
    page.get_by_label('Votre question en français').fill('Test erreurs navigateur sans appel IA')
    retrieval='**/api/v1/retrieval'
    page.route(retrieval,lambda route:route.fulfill(status=409,json={'detail':'Index absent : lancez une indexation.'}))
    page.get_by_role('button',name='Rechercher les passages',exact=True).click()
    page.get_by_role('alert').filter(has_text='Index absent').wait_for()
    page.unroute(retrieval);checks.append('index absent, erreur 409 simulée')
    page.route(retrieval,lambda route:route.fulfill(status=502,content_type='text/html',body='<html>Bad Gateway</html>'))
    page.get_by_role('button',name='Rechercher les passages',exact=True).click()
    page.get_by_role('alert').filter(has_text='serveur est temporairement indisponible').wait_for()
    page.unroute(retrieval);checks.append('proxy indisponible, erreur HTML 502 simulée')
    page.route(retrieval,lambda route:route.abort('connectionrefused'))
    page.get_by_role('button',name='Rechercher les passages',exact=True).click()
    page.get_by_role('alert').filter(has_text='Connexion au serveur impossible').wait_for()
    page.unroute(retrieval);checks.append('connexion refusée simulée, message français')
    def record(response):
        if response.url.endswith('/api/v1/conversations') and response.request.method=='POST':
            created.append(response.json()['id'])
    page.on('response',record)
    messages='**/api/v1/conversations/*/messages'
    page.route(messages,lambda route:route.fulfill(status=409,json={'detail':'Gemini non configuré ; utilisez la recherche documentaire.'}))
    page.get_by_role('button',name='Interroger Gemini',exact=True).click()
    page.get_by_role('alert').filter(has_text='Gemini non configuré').wait_for()
    page.unroute(messages);checks.append('Gemini absent, réponse 409 simulée')
    page.route(messages,lambda route:route.fulfill(status=200,content_type='application/x-ndjson',body=json.dumps({'error':'Génération interrompue : quota indisponible.'})+'\n'))
    page.get_by_role('button',name='Interroger Gemini',exact=True).click()
    page.get_by_role('alert').filter(has_text='quota indisponible').wait_for()
    page.unroute(messages);checks.append('erreur de génération NDJSON simulée')
    page.route(messages,lambda route:route.abort('connectionrefused'))
    page.get_by_role('button',name='Interroger Gemini',exact=True).click()
    page.get_by_role('alert').filter(has_text='Connexion interrompue').wait_for()
    page.unroute(messages);checks.append('connexion de chat refusée simulée, message français')
    for identity in created:
        page.request.delete('http://127.0.0.1:8000/api/v1/conversations/'+identity)
    assert not errors,errors
    browser.close()
Path('experiments/browser-errors-check.json').write_text(json.dumps({'checks':checks,'injected_errors':True,'gemini_called':False,'page_errors':errors},ensure_ascii=False,indent=2))
print(json.dumps({'checks':len(checks),'page_errors':errors,'gemini_called':False}))
