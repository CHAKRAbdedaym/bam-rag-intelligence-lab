#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v docker >/dev/null || { echo 'Installez Docker avec le plugin Compose.' >&2; exit 1; }
docker compose version >/dev/null
if [[ ! -f .env ]]; then cp .env.example .env; chmod 600 .env; fi
docker volume create bam-rag-redis >/dev/null
# Une seconde exécution sur cette installation conserve les volumes et les données.
docker compose up -d --build
for attempt in $(seq 1 120); do
  if curl -fsS http://127.0.0.1:8000/api/v1/readiness >/dev/null 2>&1 && curl -fsS http://127.0.0.1:3000 >/dev/null 2>&1; then
    echo 'Application : http://127.0.0.1:3000'
    echo 'API : http://127.0.0.1:8000/docs'
    echo 'L’indexation doit être lancée explicitement dans les paramètres.'
    exit 0
  fi
  sleep 2
done
echo 'Le démarrage prend plus longtemps que prévu. Consultez docker compose ps et docker compose logs.' >&2
exit 1
