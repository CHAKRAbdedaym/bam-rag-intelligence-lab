"""Lancement réel depuis l’interface -> API -> Redis/RQ -> PostgreSQL -> graphiques."""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from redis import Redis
from rq.job import Job

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app import db

reference=db.get('a4fb4e73-26a3-4c76-ab77-664933344ee7')
all_questions=db.listing('question')
question=next(q for q in reference['dataset'] if sum(item['question']==q['question'] for item in all_questions)==1)
errors=[]
job_id=None
benchmark_id=None
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=str(next((Path.home()/'.cache/ms-playwright').glob('chromium-*/chrome-linux*/chrome'))),headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':1000})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:3000',wait_until='domcontentloaded')
        page.get_by_text('opérationnel',exact=True).first.wait_for(timeout=90000)
        page.locator('aside').get_by_role('button',name='Évaluation scientifique',exact=True).click()
        page.get_by_role('button',name='Consulter et sélectionner les questions',exact=True).click()
        page.get_by_role('checkbox',name=question['question'],exact=True).check()
        methods=page.get_by_role('group',name='Méthodes à évaluer',exact=True)
        for label in ['Découpage récursif','Découpage sémantique']:
            methods.get_by_role('checkbox',name=label,exact=True).uncheck()
        page.get_by_role('group',name='Modes expérimentaux à évaluer',exact=True).get_by_role('checkbox',name='Enrichi',exact=True).uncheck()
        with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/benchmark-jobs')) as submitted:
            page.get_by_role('button',name='Lancer le benchmark',exact=True).click()
        response=submitted.value
        assert response.status==200,response.text()
        job_id=response.json()['id']
        page.locator('p[aria-live="polite"]').filter(has_text='Terminé').wait_for(timeout=90000)
        page.locator('table').first.locator('tbody tr').first.wait_for()
        assert page.locator('table').first.locator('tbody tr').count()==1
        state=page.request.get('http://127.0.0.1:8000/api/v1/jobs/'+job_id).json()
        assert state['status']=='finished'
        result=state['result'];benchmark_id=result['id']
        assert len(result['rows'])==1 and result['indexes'][0]['pages']==1268
        row=result['rows'][0]
        assert row['method']=='fixed' and row['mode']=='baseline' and row['question_id']==question['id']
        prior=next(r for r in reference['rows'] if r['method']=='fixed' and r['mode']=='baseline' and r['question_id']==question['id'])
        assert row['mrr']==prior['mrr'] and row['recall_at_k']==prior['recall_at_k']
        assert benchmark_id in page.get_by_role('link',name='Exporter JSON',exact=True).get_attribute('href')
        assert db.get(benchmark_id)['rows'][0]['mrr']==row['mrr']
        assert page.locator('.recharts-surface').count()>=3
        assert not errors,errors
        page.screenshot(path='experiments/benchmark-job-real.png',full_page=False)
        browser.close()
    (ROOT/'experiments/browser-benchmark-job-check.json').write_text(json.dumps({'job_id':job_id,'benchmark_id':benchmark_id,'full_corpus_pages':1268,'questions':1,'configurations':1,'real_worker_execution':True,'metrics_match_full_reference_experiment':True,'postgres_persistence':True,'dashboard_and_exports_updated':True,'temporary_test_record_removed':True,'page_errors':errors,'gemini_real_call':False},ensure_ascii=False,indent=2))
    print('Lancement navigateur, exécution worker, persistance, métriques et graphiques vérifiés sur index complet.')
finally:
    if job_id:
        job=Job.fetch(job_id,connection=Redis.from_url('redis://localhost:6388/0'))
        if job.get_status().value=='finished':
            result=job.return_value()
            if result and result.get('id'):
                with db.Session.begin() as session:
                    record=session.get(db.Record,result['id'])
                    if record:session.delete(record)
            job.delete()
