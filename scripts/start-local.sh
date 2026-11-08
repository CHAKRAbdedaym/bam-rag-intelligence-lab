#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -x "$HOME/.nvm/versions/node/v22.22.3/bin/node" ]; then
  export PATH="$HOME/.nvm/versions/node/v22.22.3/bin:$PATH"
fi
if [ "$(node -p 'Number(process.versions.node.split(".")[0])')" -lt 22 ]; then
  echo 'Node.js 22.13 ou plus récent est requis.' >&2; exit 1
fi
docker volume create bam-rag-redis >/dev/null
docker compose up -d postgres qdrant redis
for attempt in $(seq 1 60); do
  if docker compose exec -T postgres pg_isready -U bam >/dev/null 2>&1 && docker compose exec -T redis redis-cli ping >/dev/null 2>&1 && curl -fsS http://127.0.0.1:6338/readyz >/dev/null; then break; fi
  if [ "$attempt" = 60 ]; then echo 'Les dépendances ne sont pas prêtes.' >&2; exit 1; fi
  sleep 1
done
export DATABASE_URL=postgresql+psycopg://bam:bam_local@localhost:5438/bam
export QDRANT_URL=http://localhost:6338
export REDIS_URL=redis://localhost:6388/0
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false
cd backend
../.venv/bin/alembic upgrade head
pids=()
cleanup(){ kill "${pids[@]}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM
../scripts/worker-local.sh & pids+=($!)
../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 & pids+=($!)
cd ../frontend
npm run dev & pids+=($!)
wait -n "${pids[@]}"
