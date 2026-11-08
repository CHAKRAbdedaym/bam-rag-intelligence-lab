"""Reprise contrôlée d'un job existant : aucune duplication d'un worker vivant."""
import argparse,json,sys
from datetime import UTC,datetime
from pathlib import Path
from redis import Redis
from rq import Queue,Worker
from rq.job import Job
from rq.registry import StartedJobRegistry
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app import db

def resume(id):
    connection=Redis.from_url('redis://localhost:6388/0')
    with connection.lock('bam:resume:'+id,timeout=30,blocking_timeout=2):
        job=Job.fetch(id,connection=connection)
        status=job.get_status().value
        if status in {'finished','queued','deferred'}:
            print('Aucune reprise nécessaire :',status,id);return
        for worker in Worker.all(connection=connection):
            if worker.get_current_job_id()==id:
                print('Job déjà en cours : aucune duplication.',id);return
        heartbeat=job.last_heartbeat
        if status=='started' and heartbeat and (datetime.now(UTC)-heartbeat).total_seconds()<180:
            print('Heartbeat du job récent : reprise différée pour éviter une duplication.',id);return
        if status not in {'started','failed','stopped'}:
            raise RuntimeError('Statut non repris automatiquement : '+status)
        event={'job_id':id,'previous_status':status,'previous_stage':job.meta.get('stage'),'previous_done':job.meta.get('done'),'resumed_at':datetime.now(UTC).isoformat()}
        job.meta.update(resume_count=job.meta.get('resume_count',0)+1,resumed_at=event['resumed_at'],stage='Reprise contrôlée à partir des caches',done=0)
        job.save_meta()
        if status=='started':
            StartedJobRegistry('bam',connection=connection).remove_executions(job)
            Queue('bam',connection=connection).enqueue_job(job)
        else:job.requeue()
        record=db.get(id)
        if record:db.save(id,'job',dict(record,status='queued',resume_count=job.meta['resume_count']))
        journal=ROOT/'experiments/resume-events.json'
        events=json.loads(journal.read_text()) if journal.exists() else []
        events.append(event);temporary=journal.with_suffix('.tmp');temporary.write_text(json.dumps(events,ensure_ascii=False,indent=2));temporary.replace(journal)
        print('Job remis en file, identifiant conservé :',id)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job',required=True)
    resume(parser.parse_args().job)
