#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -x /home/timsilo/.nvm/versions/node/v22.22.3/bin/node ]]; then
  export PATH="/home/timsilo/.nvm/versions/node/v22.22.3/bin:$PATH"
fi
node -e 'if (Number(process.versions.node.split(".")[0]) < 22) { console.error("Node.js 22 ou plus récent est requis."); process.exit(1); }'
.venv/bin/ruff check backend
(cd backend && ../.venv/bin/python -m pytest -q)
(cd frontend && npm run typecheck && npm run build)
docker compose config --quiet
.venv/bin/python - <<'PY'
import json
import urllib.request
for path in ('health', 'readiness', 'status'):
    with urllib.request.urlopen('http://127.0.0.1:8000/api/v1/' + path, timeout=15) as response:
        data = json.load(response)
    if path == 'status':
        assert all(value == 'opérationnel' for value in data['services'].values()), data['services']
    print(path + ' : OK')
PY
