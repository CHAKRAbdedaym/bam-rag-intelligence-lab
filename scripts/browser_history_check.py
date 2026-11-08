"""Historique PostgreSQL réel ; réponse de test explicitement synthétique, sans appel Gemini."""
import json
import sys
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app import db

def request(path, data=None, method=None):
    req = urllib.request.Request('http://127.0.0.1:8000/api/v1/' + path,
        data=json.dumps(data).encode() if data else None,
        headers={'Content-Type':'application/json'}, method=method)
    return json.load(urllib.request.urlopen(req, timeout=120))

question = 'Quel est l’objectif principal de Bank Al-Maghrib ?'
sources = request('retrieval', {'question':question,'method':'fixed','mode':'baseline','top_k':5})
citation_rank=next(i for i,h in enumerate(sources['hits'],1) if h['pdf_page_start']==21)
identity = request('conversations', {'title':'Contrôle navigateur historique simulé','method':'fixed'})['id']
db.save(identity,'conversation', {'title':'Contrôle navigateur historique simulé','method':'fixed','messages':[
    {'role':'user','text':question},
    {'role':'assistant','text':f'Réponse synthétique de contrôle des citations [S{citation_rank}].','sources':sources,'invalid_citations':[]}]})
errors=[]
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':1000})
        page.on('pageerror',lambda e:errors.append(str(e)))
        for reloaded in [False,True]:
            page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
            page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=60000)
            page.locator('aside').get_by_role('button',name='Découpage fixe',exact=True).click()
            page.get_by_role('button',name='Contrôle navigateur historique simulé',exact=True).click()
            page.get_by_role('region',name='Votre message',exact=True).wait_for()
            page.get_by_role('region',name='Réponse enregistrée',exact=True).wait_for()
            page.get_by_role('button',name=f'[S{citation_rank}]',exact=True).click()
            page.get_by_role('dialog').wait_for()
            assert '#page=21' in page.get_by_role('link',name='Consulter la page PDF').get_attribute('href')
            page.keyboard.press('Escape')
            page.get_by_role('button',name='Consulter les sources de cette réponse',exact=True).click()
            assert page.locator('button.source').count()==5
        page.locator('aside').get_by_role('button',name='Évaluation scientifique',exact=True).click()
        try:
            page.get_by_label('Réponse à examiner',exact=True).select_option(identity+':1')
        except Exception:
            page.screenshot(path='experiments/review-failure.png',full_page=True)
            (ROOT/'experiments/review-failure.txt').write_text(page.locator('main').inner_text())
            raise
        page.get_by_label('Auteur du jugement',exact=True).fill('Contrôle automatisé : jugement synthétique')
        for dimension in ['Pertinence de la réponse','Fidélité aux sources','Couverture des éléments attendus','Exactitude des citations','Absence d’affirmations non supportées']:
            page.get_by_label(dimension,exact=True).select_option('3')
        page.get_by_label('Justification et limites',exact=True).fill('Fixture de test ; aucune annotation scientifique réelle.')
        page.get_by_role('button',name='Enregistrer le jugement',exact=True).click()
        page.get_by_role('status').filter(has_text='Évaluation enregistrée comme jugement déclaré.').wait_for()
        page.screenshot(path='experiments/answer-review-real-sources.png',full_page=True)
        review = next(r for r in db.listing('answer_review') if r['conversation_id']==identity)
        assert review['relevance']==3 and review['answer_snapshot']['sources']['hits'][citation_rank-1]['pdf_page_start']==21
        page.locator('aside').get_by_role('button',name='Découpage récursif',exact=True).click()
        assert page.get_by_role('button',name='Contrôle navigateur historique simulé',exact=True).count()==0
        page.locator('aside').get_by_role('button',name='Découpage fixe',exact=True).click()
        page.get_by_role('button',name='Contrôle navigateur historique simulé',exact=True).click()
        page.get_by_role('button',name='Supprimer',exact=True).last.click()
        page.get_by_role('button',name='Contrôle navigateur historique simulé',exact=True).wait_for(state='hidden')
        assert page.get_by_role('region',name='Réponse enregistrée',exact=True).count()==0
        assert not errors, errors
        browser.close()
    (ROOT/'experiments/browser-history-check.json').write_text(json.dumps({'retrieval':'real','database':'PostgreSQL réel','generation':'réponse de test synthétique','gemini_called':False,'reopen_after_reload':True,'roles_separated':True,'citations_pdf_page':21,'declared_answer_review_persisted':True,'method_isolation':True,'deletion_clears_messages':True,'page_errors':errors},ensure_ascii=False,indent=2))
    print('Historique persistant, rôles, citations PDF, isolation et suppression vérifiés ; génération synthétique.')
finally:
    with db.Session.begin() as session:
        for row in session.query(db.Record).filter_by(kind='answer_review').all():
            if row.data.get('conversation_id') == identity:
                session.delete(row)
    request('conversations/'+identity,method='DELETE')
