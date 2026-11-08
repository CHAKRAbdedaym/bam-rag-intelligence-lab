import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app import db
from app.experiments import run_benchmark
base_id=json.loads(Path('experiments/verification-30-pages.json').read_text())['benchmark_id']
base=db.get(base_id)
request=dict(dataset=base['dataset'],indexes=base['indexes'],top_k=base['top_k'],retrieval_type='hierarchical',context_token_budget=2500)
result=run_benchmark(request)
differences=[r['expanded_reference_coverage']-r['baseline_context_coverage'] for r in result['rows']]
report=dict(id=result['id'],baseline_benchmark_id=base_id,questions=len(base['dataset']),rows=len(result['rows']),mean_context_coverage_delta=sum(differences)/len(differences),note='Les métriques du classement vectoriel restent séparées de la couverture des sources ajoutées dans le budget de contexte.')
Path('experiments/experiment-D-30-pages.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False))
