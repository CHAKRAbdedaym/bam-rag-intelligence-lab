"""Un véritable appel RAG Gemini gratuit, après confirmation explicite du plan Free.
Ne lancer que sur le projet gratuit confirmé. Aucun retry ni second appel de génération.
"""
import argparse
import json
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--free-tier-confirmed',action='store_true',required=True)
parser.add_argument('--method',choices=['fixed','recursive','semantic','hybrid'],default='fixed')
parser.add_argument('--artifact-prefix')
args=parser.parse_args()
method=args.method
label={'fixed':'Découpage fixe','recursive':'Découpage récursif','semantic':'Découpage sémantique','hybrid':'Assistant hybride'}[method]
artifact_prefix=args.artifact_prefix or ('browser-gemini-hybrid-real' if method=='hybrid' else 'browser-gemini-real')
question='Quel est l’objectif principal de Bank Al-Maghrib ?'
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
    page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    status=page.request.get('http://127.0.0.1:8000/api/v1/status').json()
    assert status['gemini_model']=='gemini-3.6-flash',status['gemini_model']
    page.locator('aside').get_by_role('button',name=label,exact=True).click()
    page.get_by_label('Votre question en français').fill(question)
    # Chromium ne garantit pas Network.getResponseBody pour une réponse fetch streamée.
    # Lire une copie du vrai flux dans le navigateur, sans interception ni réponse simulée.
    page.evaluate("""() => {
      const original = window.fetch.bind(window);
      window.__geminiCapture = {body: '', done: false, reads: 0};
      window.fetch = async (...args) => {
        const response = await original(...args);
        if (String(args[0]).includes('/messages')) {
          const copy = response.clone();
          (async () => {
            const reader = copy.body.getReader(); const decoder = new TextDecoder();
            while (true) {
              const {done, value} = await reader.read();
              if (done) { window.__geminiCapture.body += decoder.decode(); break; }
              window.__geminiCapture.body += decoder.decode(value, {stream: true});
              window.__geminiCapture.reads++;
            }
            window.__geminiCapture.done = true;
          })().catch(() => { window.__geminiCapture.failed = true; });
        }
        return response;
      };
    }""")
    started=time.monotonic()
    with page.expect_response(lambda r:'/messages' in r.url and r.request.method=='POST',timeout=120000) as pending:
        page.get_by_role('button',name='Interroger Gemini',exact=True).click()
    response=pending.value
    page.wait_for_function('window.__geminiCapture.done || window.__geminiCapture.failed',timeout=120000)
    capture=page.evaluate('window.__geminiCapture')
    assert not capture.get('failed')
    body=capture['body']
    events=[json.loads(line) for line in body.splitlines() if line.strip()]
    identity=response.url.split('/conversations/')[1].split('/')[0]
    artifact={'gemini_real_call':True,'free_tier_confirmed_by_user':True,'model':status['gemini_model'],'method':method,'conversation_id':identity,'question':question,'duration_seconds':round(time.monotonic()-started,3),'http_status':response.status,'event_count':len(events),'network_stream_reads':capture['reads']}
    if any('error' in e for e in events):
        artifact['failure']=next(e for e in events if 'error' in e)
        Path(f'experiments/{artifact_prefix}-check.json').write_text(json.dumps(artifact,ensure_ascii=False,indent=2))
        raise AssertionError(artifact['failure'])
    assert events[-1].get('done'),events[-1]
    assert not events[-1]['invalid_citations']
    text=''.join(e.get('text','') for e in events)
    refs=[int(x) for x in re.findall(r'\[S(\d+)\]',text)]
    sources=events[0]['sources']; hits=sources['hits']
    assert 'stabilité des prix' in text.lower(),text
    assert refs
    for rank in refs:
        h=hits[rank-1]
        assert h['id'] in sources['generation_sources']
        assert h['pdf_page_start']==21
        assert h.get('legal_text_reference')=='40-17' and h.get('article_number')=='6'
        assert 'stabilité des prix' in h['source_text']
    # Lecture de l'historique après streaming : aucune simulation de la réponse ou du stockage.
    page.get_by_role('region',name='Réponse enregistrée',exact=True).wait_for(timeout=15000)
    persisted=next(c for c in page.request.get('http://127.0.0.1:8000/api/v1/conversations').json() if c['id']==identity)
    assert persisted['messages'][-1]['text']==text
    page.screenshot(path=f'experiments/{artifact_prefix}-answer.png')
    page.get_by_role('button',name=f'[S{refs[0]}]',exact=True).first.click()
    page.get_by_role('dialog').wait_for()
    assert '#page=21' in page.get_by_role('link',name='Consulter la page PDF').get_attribute('href')
    page.screenshot(path=f'experiments/{artifact_prefix}-citation.png')
    page.keyboard.press('Escape')
    Path(f'experiments/{artifact_prefix}-in-progress.json').write_text(json.dumps(artifact|{'answer':text,'stream_completed':True},ensure_ascii=False,indent=2))
    page.reload(wait_until='domcontentloaded')
    page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
    page.locator('aside').get_by_role('button',name=label,exact=True).click()
    page.get_by_role('button',name=question[:80],exact=True).first.click()
    page.get_by_role('region',name='Réponse enregistrée',exact=True).wait_for()
    assert text in page.get_by_role('region',name='Réponse enregistrée',exact=True).inner_text()
    assert not errors,errors
    artifact.update(success=True,answer=text,citation_ranks=refs,source_verification='Loi 40-17, article 6, page PDF 21 : stabilité des prix',persisted=True,reopened_after_reload=True,page_errors=errors,stream_text_events=sum('text' in e for e in events))
    Path(f'experiments/{artifact_prefix}-check.json').write_text(json.dumps(artifact,ensure_ascii=False,indent=2))
    print(json.dumps(artifact,ensure_ascii=False))
    browser.close()
