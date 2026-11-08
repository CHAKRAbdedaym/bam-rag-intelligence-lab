"""Vérifie le microscope recalculé et sa provenance sur le PDF réel."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000});errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
    page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    page.locator('aside').get_by_role('button',name='Explorateur documentaire',exact=True).click()
    page.get_by_label('Page',exact=True).fill('21')
    with page.expect_response(lambda r:'/chunks/microscope?' in r.url,timeout=120000) as pending:
        page.get_by_role('button',name='Comparer les découpages de cette page',exact=True).click()
    response=pending.value;assert response.status==200,(response.status,response.text()[:500])
    methods=response.json();assert set(methods)=={'fixed','recursive','semantic'}
    raw=page.request.get('http://127.0.0.1:8000/api/v1/documents/pages/21').json()['text']
    count=0
    for chunks in methods.values():
        assert chunks
        for chunk in chunks:
            assert chunk['document_id']!='microscope'
            restored=''.join(raw[s['start']:s['end']] for s in chunk['source_offsets'])
            assert restored==chunk['source_text'];count+=1
    page.locator('button.source').filter(has_text='Rabat').first.click()
    page.get_by_role('dialog').wait_for()
    assert page.locator('#close-source').evaluate('(e)=>e===document.activeElement')
    page.keyboard.press('Escape');page.get_by_role('dialog').wait_for(state='hidden')
    page.get_by_label('Périmètre du microscope',exact=True).select_option('range')
    page.get_by_label('Début de la plage',exact=True).fill('200')
    page.get_by_label('Fin de la plage',exact=True).fill('800')
    with page.expect_response(lambda r:'/chunks/microscope?' in r.url,timeout=120000) as scoped:
        page.get_by_role('button',name='Comparer les découpages de cette page',exact=True).click()
    assert scoped.value.status==200
    for chunks in scoped.value.json().values():
        assert chunks
        for chunk in chunks:
            assert all(200 <= span['start'] < span['end'] <= 800 for span in chunk['source_offsets'])
            assert ''.join(raw[s['start']:s['end']] for s in chunk['source_offsets'])==chunk['source_text']
    nodes=page.request.get('http://127.0.0.1:8000/api/v1/documents/hierarchy').json()
    node=next(n for n in nodes if n['type']=='article' and n['page_start']==21)
    page.get_by_label('Périmètre du microscope',exact=True).select_option('node')
    page.get_by_role('button',name='Charger les sections et articles',exact=True).click()
    page.get_by_label('Section ou article du microscope',exact=True).select_option(node['id'])
    with page.expect_response(lambda r:'/chunks/microscope?' in r.url,timeout=120000) as scoped:
        page.get_by_role('button',name='Comparer les découpages de cette page',exact=True).click()
    assert scoped.value.status==200 and all(scoped.value.json().values())
    page_texts={}
    for chunks in scoped.value.json().values():
        for chunk in chunks:
            for span in chunk['source_offsets']:
                if span['page'] not in page_texts:
                    page_texts[span['page']]=page.request.get('http://127.0.0.1:8000/api/v1/documents/pages/'+str(span['page'])).json()['text']
                assert node['page_start'] <= span['page'] <= node['page_end']
            assert ''.join(page_texts[s['page']][s['start']:s['end']] for s in chunk['source_offsets'])==chunk['source_text']
    page.get_by_role('button',name='Changer le thème',exact=True).click()
    assert page.locator('.app').evaluate('(e)=>e.classList.contains("dark")')
    page.screenshot(path='experiments/microscope-dark.png',full_page=True)
    assert not errors,errors
    Path('experiments/browser-microscope-check.json').write_text(json.dumps({'methods':3,'chunks_verified':count,'page':21,'exact_source_offsets':True,'range_scope_verified':True,'article_scope_verified':True,'keyboard_modal':True,'dark_mode':True,'page_errors':errors},indent=2))
    browser.close()
print('Microscope réel, offsets, dialogue clavier et thème sombre validés.')
