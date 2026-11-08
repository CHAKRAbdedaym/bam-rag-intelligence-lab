"""Réutilise les archives publiques déjà téléchargées, sans copier de compte ni de jeton."""
from pathlib import Path
from packaging.tags import sys_tags
from email.parser import BytesParser
import re,shutil,zipfile,json
root=Path(__file__).resolve().parents[1]
required={name.lower().replace('-','_'):version for name,version in (line.split('==',1) for line in (root/'backend/requirements.lock').read_text().splitlines() if '==' in line)}
target=root/'backend/wheelhouse';target.mkdir(exist_ok=True)
found=set()
for path in (Path.home()/'.cache/pip').rglob('*.body'):
    try:
        if not zipfile.is_zipfile(path):continue
        with zipfile.ZipFile(path) as z:
            metadata=next((n for n in z.namelist() if n.endswith('.dist-info/METADATA')),None)
            if not metadata:continue
            parsed=BytesParser().parsebytes(z.read(metadata));name=parsed['Name'].lower().replace('-','_');version=parsed['Version']
            if required.get(name)!=version:continue
            wheel=metadata.rsplit('/',1)[0]+'/WHEEL'
            tags=BytesParser().parsebytes(z.read(wheel)).get_all('Tag')
            if not tags:continue
            supported={str(tag) for tag in sys_tags()}
            selected=next((tag for tag in tags if tag in supported),None)
            if selected is None:continue
            filename=f'{name}-{version}-{selected}.whl'
            if not re.fullmatch(r'[A-Za-z0-9_.+\-]+\.whl',filename):continue
            destination=target/filename
            if not destination.exists():shutil.copyfile(path,destination)
            found.add(name)
    except (OSError,zipfile.BadZipFile,KeyError,StopIteration):continue
missing={name:version for name,version in required.items() if name not in found}
(root/'experiments/wheel-cache-audit.json').write_text(json.dumps(dict(required=len(required),available=len(found),missing=missing),indent=2))
print(json.dumps(dict(required=len(required),available=len(found),missing=missing)))
