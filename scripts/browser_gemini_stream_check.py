"""QA Chromium du flux corrigé : erreurs injectées explicites, aucun appel Gemini."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

checks=[]; errors=[]; created=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':900})
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
    page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    page.locator('aside').get_by_role('button',name='Découpage fixe',exact=True).click()
    page.get_by_label('Votre question en français').fill('Test du diagnostic Gemini, sans appel fournisseur')
    def record(response):
        if response.url.endswith('/api/v1/conversations') and response.request.method=='POST': created.append(response.json()['id'])
    page.on('response',record)
    messages='**/api/v1/conversations/*/messages'
    cases=[
        ({'error':'Le modèle Gemini configuré n’est pas accessible à ce projet.','error_code':'GEMINI_MODEL_UNAVAILABLE','provider_http_status':404},'GEMINI_MODEL_UNAVAILABLE'),
        ({'error':'Quota Gemini épuisé ou limite de requêtes atteinte.','error_code':'GEMINI_QUOTA_EXHAUSTED','provider_http_status':429},'GEMINI_QUOTA_EXHAUSTED'),
        ({'error':'Clé Gemini invalide ou expirée.','error_code':'GEMINI_AUTHENTICATION','provider_http_status':400},'GEMINI_AUTHENTICATION'),
        ({'error':'Gemini n’a pas répondu dans le délai prévu.','error_code':'GEMINI_TIMEOUT'},'GEMINI_TIMEOUT'),
        ({'error':'Connexion à Gemini interrompue ou impossible.','error_code':'GEMINI_NETWORK_ERROR'},'GEMINI_NETWORK_ERROR'),
    ]
    for event, expected in cases:
        # Dernière ligne sans saut pour tester également le flush à EOF.
        page.route(messages,lambda route: route.fulfill(status=200,content_type='application/x-ndjson',body=json.dumps(event)))
        page.get_by_role('button',name='Interroger Gemini',exact=True).click()
        page.get_by_role('alert').filter(has_text=expected).wait_for()
        checks.append(expected)
        page.unroute(messages)
    page.route(messages,lambda route:route.fulfill(status=200,content_type='application/x-ndjson',body='{"text":"Réponse partielle"}\n'))
    page.get_by_role('button',name='Interroger Gemini',exact=True).click()
    page.get_by_role('alert').filter(has_text='interrompu avant la confirmation').wait_for()
    checks.append('truncated_stream_detected')
    page.unroute(messages)
    page.screenshot(path='experiments/browser-gemini-stream-check.png')
    for identity in created: page.request.delete('http://127.0.0.1:8000/api/v1/conversations/'+identity)
    assert not errors,errors
    browser.close()
Path('experiments/browser-gemini-stream-check.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'gemini_called':False,'injected_errors':True},ensure_ascii=False,indent=2))
print(json.dumps({'checks':len(checks),'page_errors':errors,'gemini_called':False}))
