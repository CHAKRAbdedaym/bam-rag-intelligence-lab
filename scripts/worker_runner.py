"""Laisse finir un worker en arrêt gracieux avant d'en lancer un autre."""
import os,time
from pathlib import Path
from redis import Redis
from rq import Worker
connection=Redis.from_url(os.getenv('REDIS_URL','redis://localhost:6388/0'))
while any(w.state=='busy' for w in Worker.all(connection=connection)):
    time.sleep(3)
rq=str(Path(__file__).resolve().parents[1]/'.venv'/'bin'/'rq')
os.execv(rq,[rq,'worker','--url',os.getenv('REDIS_URL','redis://localhost:6388/0'),'bam'])
