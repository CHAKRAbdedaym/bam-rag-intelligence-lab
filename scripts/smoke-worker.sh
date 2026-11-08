#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
../.venv/bin/python - <<'PY'
from redis import Redis
from rq import Queue
j=Queue('bam',connection=Redis.from_url('redis://localhost:6388/0')).enqueue('app.services.worker_health')
print(j.id)
PY
../.venv/bin/rq worker --url redis://localhost:6388/0 --burst bam
