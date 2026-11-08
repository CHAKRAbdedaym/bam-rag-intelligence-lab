"""Recalcule les métriques à partir des hits réels sauvegardés, sans refaire le retrieval."""
import json,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app import db
from app.evaluation import metrics
ids=[json.loads(Path('experiments/verification-30-pages.json').read_text())['benchmark_id']]
d=Path('experiments/experiment-D-30-pages.json')
if d.exists():ids.append(json.loads(d.read_text())['id'])
results=[]
for id in ids:
    original=db.get(id);data={k:v for k,v in original.items() if k!='id'}
    questions={q['id']:q for q in data['dataset']}
    for row in data['rows']:row.update(metrics(row['hits'],questions[row['question_id']]['references'],data['top_k']))
    data.update(metric_version='source-coverage-v3',derived_from=id,retrieval_reexecuted=False)
    new_id=str(uuid.uuid4());db.save(new_id,'benchmark',data)
    results.append(dict(original=id,recalculated=new_id,rows=len(data['rows']),retrieval_reexecuted=False))
Path('experiments/metrics-v3-recalculation.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
