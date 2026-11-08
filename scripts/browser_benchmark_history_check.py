"""Sélection historique réelle et identité des métriques chargées, aucun nouveau benchmark."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
    page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    page.locator('aside').get_by_role('button',name='Évaluation scientifique',exact=True).click()
    methods=page.get_by_role('group',name='Méthodes à évaluer',exact=True)
    modes=page.get_by_role('group',name='Modes expérimentaux à évaluer',exact=True)
    assert methods.get_by_role('checkbox',checked=True).count()==3
    assert modes.get_by_role('checkbox',checked=True).count()==2
    for checkbox in methods.get_by_role('checkbox').all():checkbox.uncheck()
    assert page.get_by_role('button',name='Lancer le benchmark',exact=True).is_disabled()
    methods.get_by_role('checkbox',name='Découpage fixe',exact=True).check()
    assert page.get_by_role('button',name='Lancer le benchmark',exact=True).is_enabled()
    for checkbox in modes.get_by_role('checkbox').all():checkbox.uncheck()
    assert page.get_by_role('button',name='Lancer le benchmark',exact=True).is_disabled()
    for checkbox in methods.get_by_role('checkbox').all():checkbox.check()
    for checkbox in modes.get_by_role('checkbox').all():checkbox.check()
    page.get_by_role('button',name='Consulter l’historique des expériences',exact=True).click()
    selector=page.get_by_label('Expérience enregistrée',exact=True)
    selector.wait_for()
    identity='a456f5fc-6043-4c8d-a1a6-3d1900462055'
    with page.expect_response(lambda r:'/exports/'+identity in r.url) as response:
        selector.select_option(identity)
    data=response.value.json()
    page.get_by_role('link',name='Exporter JSON',exact=True).wait_for()
    assert page.locator('table').first.locator('tbody tr').count()==len(data['rows'])
    assert identity in page.get_by_role('link',name='Exporter JSON',exact=True).get_attribute('href')
    assert not errors,errors
    browser.close()
Path('experiments/browser-benchmark-history-check.json').write_text(json.dumps({'benchmark_id':identity,'metric_version':data['metric_version'],'rows':len(data['rows']),'new_benchmark_submitted':False,'method_and_mode_choices_verified':True,'page_errors':errors},indent=2))
print('Sélection d’une expérience historique et identité des résultats vérifiées.')
