"""Vérifie l’absence de la clé configurée dans les sources, rapports et bundles client, sans l’afficher."""
import json
import stat
from pathlib import Path

root = Path(__file__).resolve().parents[1]
config = root / '.env.local'
secrets = [line.split('=',1)[1].strip().strip('\"\'') for line in config.read_text().splitlines() if line.startswith('GEMINI_API_KEY=')]
assert secrets and secrets[0], 'Clé serveur absente : contrôle impossible'
assert stat.S_IMODE(config.stat().st_mode) == 0o600, 'Permissions du secret trop larges'
checked=0
excluded={'node_modules','.next-dev','__pycache__','wheelhouse','.pytest_cache','.ruff_cache'}
paths=[]
for area in ['backend/app','backend/tests','frontend/src','frontend/.next/static','docs','scripts','experiments']:
    for path in (root/area).rglob('*'):
        if not path.is_file() or any(part in excluded for part in path.relative_to(root).parts):
            continue
        paths.append(path)
for path in paths:
    content=path.read_bytes()
    assert not any(value.encode() in content for value in secrets), 'Secret présent dans ' + str(path.relative_to(root))
    checked+=1
patterns = (root/'.gitignore').read_text().splitlines()
assert '.env.local' in patterns or ('.env.*' in patterns and '!.env.local' not in patterns)
(root/'experiments/secret-exposure-check.json').write_text(json.dumps({'files_checked':checked,'secret_found':False,'env_permissions':'600','ignored_by_config':True},indent=2))
print(f'{checked} fichiers contrôlés ; clé absente des sources, rapports et bundles inspectés.')
