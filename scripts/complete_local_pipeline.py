"""Suite locale autonome : sous-ensemble, contrôles, corpus complet si ressources disponibles.
Aucun appel Gemini ; aucun résultat écrit avant calcul réel.
"""
import json,os,subprocess,sys,time,argparse
from datetime import datetime,timezone
from pathlib import Path
from redis import Redis
from rq import Queue
from rq.job import Job
import psutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.services import ingest
connection=Redis.from_url('redis://localhost:6388/0')
state_path=ROOT/'experiments'/'pipeline-state.json'

def state(stage,**details):
    data=dict(stage=stage,updated_at=datetime.now(timezone.utc).isoformat(),**details)
    temporary=state_path.with_suffix('.tmp');temporary.write_text(json.dumps(data,ensure_ascii=False,indent=2));temporary.replace(state_path)
    print(json.dumps(data,ensure_ascii=False),flush=True)

def wait_job(id):
    last=None
    while True:
        job=Job.fetch(id,connection=connection);status=job.get_status().value
        observation=(status,job.meta.get('stage'),job.meta.get('done'))
        if observation!=last: state('indexation',job_id=id,status=status,progress=job.meta);last=observation
        if status=='finished':return
        if status in {'failed','stopped','canceled'}:raise RuntimeError('Traitement interrompu : '+id+' ('+status+')')
        time.sleep(5)

def verify(label):
    state('vérification',corpus=label)
    subprocess.run([sys.executable,'scripts/verify_real_indexes.py','--pages',label.split('-')[0]],cwd=ROOT,check=True,env={**os.environ,'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'})
    artifact=ROOT/'experiments'/'real-index-verification.json'
    (ROOT/'experiments'/f'verification-{label}.json').write_bytes(artifact.read_bytes())

parser=argparse.ArgumentParser()
parser.add_argument('--resume-job')
args=parser.parse_args()
try:
    if args.resume_job:
        wait_job(args.resume_job);verify('1268-pages')
    else:
        first=json.loads((ROOT/'experiments'/'index-start.json').read_text())['id']
        wait_job(first);verify('30-pages')
        if psutil.virtual_memory().available<1_500_000_000 or psutil.disk_usage(ROOT).free<4_000_000_000:
            state('ressources insuffisantes pour le corpus complet',subset_validated=True)
            sys.exit(0)
        full=Queue('bam',connection=connection).enqueue(ingest,limit=1268,job_timeout=86400,result_ttl=86400)
        state('corpus complet demandé',job_id=full.id)
        wait_job(full.id);verify('1268-pages')
    state('pipeline RAG et benchmarks terminés',note='Les autres fonctionnalités applicatives exigent leur audit distinct.')

except Exception as exc:
    state('interrompu',error_type=type(exc).__name__,message=str(exc)[:500])
    raise
