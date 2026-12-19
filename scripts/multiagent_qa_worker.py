"""Worker RQ QA dédié : aucun appel fournisseur, aucune file de production consommée."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "scripts")]
from multiagent_qa_provider import install

install()
from app.multiagent.engine import redis
from rq import Queue, SimpleWorker

connection = redis()
worker = SimpleWorker(
    [Queue(os.environ["MULTIAGENT_QUEUE"], connection=connection)],
    connection=connection,
    name="bam-ma-software-qa",
)
worker.work(with_scheduler=False)
