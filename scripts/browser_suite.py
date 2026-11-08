"""Régression des parcours disponibles ; les simulations restent nommées dans chaque artefact."""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
results=[]
started_at=datetime.now(timezone.utc).isoformat()
(ROOT/'experiments'/'browser-suite.json').write_text(json.dumps({'started_at':started_at,'results':[],'all_passed':False,'gemini_real_call':False},indent=2))
scripts = ['browser_check.py','browser_rag_check.py','browser_pdf_check.py','browser_microscope_check.py','browser_history_check.py','browser_jobs_check.py','browser_errors_check.py','browser_reading_view_check.py','browser_benchmark_history_check.py','browser_scientific_summary_check.py','browser_benchmark_job_check.py']
for script in scripts:
    start=time.perf_counter()
    completed=subprocess.run([sys.executable,str(ROOT/'scripts'/script)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    log=ROOT/'experiments'/('suite-'+script.removesuffix('.py')+'.log')
    log.write_text(completed.stdout)
    results.append({'script':script,'returncode':completed.returncode,'seconds':round(time.perf_counter()-start,2),'log':log.name})
    (ROOT/'experiments'/'browser-suite.json').write_text(json.dumps({'started_at':started_at,'updated_at':datetime.now(timezone.utc).isoformat(),'results':results,'all_passed':len(results)==len(scripts) and all(r['returncode']==0 for r in results),'gemini_real_call':False},ensure_ascii=False,indent=2))
    print(script,completed.returncode,flush=True)
    if completed.returncode:
        print(completed.stdout[-4000:],flush=True)
        sys.exit(completed.returncode)
