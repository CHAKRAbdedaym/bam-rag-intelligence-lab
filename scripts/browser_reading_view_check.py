"""Contrôle de la vue normalisée sur le document original réel."""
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
    page.locator('aside').get_by_role('button',name='Explorateur documentaire',exact=True).click()
    page.get_by_label('Page',exact=True).fill('21')
    with page.expect_response(lambda r:'/reading-view/21' in r.url,timeout=60000) as result:
        page.get_by_role('button',name='Vue de lecture et traçabilité du nettoyage',exact=True).click()
    assert result.value.status==200
    data=result.value.json()
    assert data['source_text'] and data['reading_text']
    assert len(data['reading_text'])==len(data['character_source_offsets'])
    for char, span in zip(data['reading_text'],data['character_source_offsets']):
        source=data['source_text'][span['start']:span['end']]
        assert source==char or source in ['\u00a0','\u202f','\t','\r']
    page.get_by_text(data['policy'],exact=True).wait_for()
    page.get_by_text('Correspondance caractère par caractère vers la source',exact=True).click()
    page.get_by_text('Correspondance caractère par caractère vers la source',exact=True).click()
    page.screenshot(path='experiments/reading-view-real.png',full_page=True)
    assert not errors,errors
    browser.close()
Path('experiments/browser-reading-view-check.json').write_text(json.dumps({'page':21,'characters_verified':len(data['reading_text']),'raw_source_preserved':True,'page_errors':errors},indent=2))
print('Vue de lecture réelle et provenance de chaque caractère vérifiées.')
