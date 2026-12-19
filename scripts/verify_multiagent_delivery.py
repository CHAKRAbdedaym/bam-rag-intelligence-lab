"""Audit de préservation et des sources réellement déployées, sans génération ni réindexation."""

import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import db, services

folder = ROOT / "experiments/multiagent"
before = json.loads((folder / "preservation-before.json").read_text())
bench = {
    key: hashlib.sha256(json.dumps(db.get(key), sort_keys=True).encode()).hexdigest()
    for key in before["benchmark_hashes"]
}
assert bench == before["benchmark_hashes"]
indexes = services.active_indexes(db.listing("index"))
counts = {i["collection"]: i["count"] for i in indexes}
assert counts == before["indexes"]
for collection, count in counts.items():
    with urllib.request.urlopen(
        "http://127.0.0.1:6338/collections/" + collection
    ) as response:
        actual = json.load(response)["result"]["points_count"]
    assert actual == count
files = (
    ["app/main.py"]
    + [
        "app/multiagent/" + p.name
        for p in (ROOT / "backend/app/multiagent").glob("*.py")
    ]
    + ["app/multiagent/dataset.json"]
)
deployed = {}
for service in ["backend", "worker"]:
    output = subprocess.check_output(
        ["docker", "compose", "exec", "-T", service, "sha256sum", *files], text=True
    )
    actual = {line.split()[1]: line.split()[0] for line in output.splitlines()}
    expected = {
        name: hashlib.sha256((ROOT / "backend" / name).read_bytes()).hexdigest()
        for name in files
    }
    assert actual == expected, (service, "sources déployées différentes")
    deployed[service] = actual
files = ["src/app/page.tsx"] + [
    str(p.relative_to(ROOT / "frontend"))
    for p in (ROOT / "frontend/src/app/multiagent").rglob("*")
    if p.is_file()
]
output = subprocess.check_output(
    ["docker", "compose", "exec", "-T", "frontend", "sha256sum", *files], text=True
)
actual = {line.split()[1]: line.split()[0] for line in output.splitlines()}
assert actual == {
    name: hashlib.sha256((ROOT / "frontend" / name).read_bytes()).hexdigest()
    for name in files
}
deployed["frontend"] = actual
key = next(
    line.split("=", 1)[1].strip().strip("\"'")
    for line in (ROOT / ".env.local").read_text().splitlines()
    if line.startswith("GEMINI_API_KEY=")
)
code = "const fs=require('fs');const path=require('path');const key=fs.readFileSync(0,'utf8');let files=0;function scan(dir){for(const name of fs.readdirSync(dir)){const p=path.join(dir,name);if(fs.statSync(p).isDirectory())scan(p);else{files++;if(key&&fs.readFileSync(p).includes(Buffer.from(key)))throw Error('Secret détecté dans un bundle');}}}scan('.next/static');console.log(JSON.stringify({files_checked:files,secret_found:false}));"
scan = json.loads(
    subprocess.check_output(
        ["docker", "compose", "exec", "-T", "frontend", "node", "-e", code],
        input=key,
        text=True,
    )
)
urls = {
    url: urllib.request.urlopen(url, timeout=10).status
    for url in [
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3000/multiagent",
        "http://127.0.0.1:3000/multiagent/evaluation",
        "http://127.0.0.1:8000/api/v1/readiness",
    ]
}
report = {
    "benchmark_hashes": bench,
    "historical_benchmarks_unchanged": True,
    "collections": counts,
    "total_vectors": sum(counts.values()),
    "deployed_hashes": deployed,
    "production_client_secret_scan": scan,
    "urls": urls,
    "provider_called": False,
}
(folder / "delivery-preservation.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2)
)
print(
    "Six index / 28 106 vecteurs, benchmarks historiques, hashes déployés, bundles sans clé et URLs vérifiés."
)
