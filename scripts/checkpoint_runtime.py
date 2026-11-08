"""Checkpoint du runtime sans secret, sans mutation des jobs ni collections."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from redis import Redis
from rq.job import Job

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app import db,services
identity='8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64'
job=Job.fetch(identity,connection=Redis.from_url('redis://localhost:6388/0'))
indexes=db.listing('index')
fields=['collection','method','mode','pages','count','model','model_revision','dimension','status']
pidfile=ROOT/'experiments/pipeline-controller.pid'
pid=int(pidfile.read_text()) if pidfile.exists() else None
snapshot={'observed_at':datetime.now(timezone.utc).isoformat(),
 'job':{'id':identity,'status':job.get_status().value,'last_heartbeat':str(job.last_heartbeat),'progress':job.meta},
 'controller':{'pid':pid,'process_exists':bool(pid and Path('/proc/'+str(pid)).exists())},
 'full_indexes':[{field:i.get(field) for field in fields} for i in indexes if i['pages']==1268],
 'active_indexes':[{field:i.get(field) for field in fields} for i in services.active_indexes(indexes)],
 'gemini_real_generation_validated':False,'complete_project_validated':False}
(ROOT/'experiments/current-runtime-checkpoint.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2))
print(snapshot['observed_at'],snapshot['job']['status'],len(snapshot['full_indexes']),'index complets enregistrés ; contrôleur',snapshot['controller']['process_exists'])
