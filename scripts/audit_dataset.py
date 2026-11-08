"""Audit des références enregistrées et diversité, sans qualification humaine inventée."""
import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app import db, services, rag

pages=json.loads((services.DATA/'processed/pages.json').read_text())
document=rag.stable(services.pdf().read_bytes().hex())
questions={q['question'].strip().casefold():q for q in db.listing('question') if q['validated'] and q['references'] and all(r.get('document_id')==document for r in q['references'])}
parts=sorted([n for n in db.listing('node') if n['type']=='partie'],key=lambda n:n['page_start'])
for q in questions.values():
    passages=q.get('passages') or ([q['passage']] if q.get('passage') else [])
    for i,reference in enumerate(q['references']):
        assert reference['document_id']==document
        text=pages[reference['page']-1]['text']
        assert 0<=reference['start']<reference['end']<=len(text)
        if i<len(passages):assert text[reference['start']:reference['end']]==passages[i]
near=[]
items=list(questions.values())
for i,a in enumerate(items):
    for b in items[i+1:]:
        similarity=difflib.SequenceMatcher(None,a['question'].casefold(),b['question'].casefold()).ratio()
        if similarity>=0.85:near.append({'a':a['id'],'b':b['id'],'text_similarity':similarity,'action':'À examiner ; aucune exclusion automatique'})
result={'excluded_unbound_question_ids':[q['id'] for q in db.listing('question') if q['validated'] and any(r.get('document_id')!=document for r in q['references'])], 'questions':len(items),'reference_count':sum(len(q['references']) for q in items),'all_offsets_checked':True,
 'independent_human_validation_claimed':False,'near_duplicates_to_review':near,
 'parts':[{'title':part['title'],'questions':sum(any(part['page_start']<=r['page']<part['page_end'] for r in q['references']) for q in items)} for part in parts],
 'limits':'Références positives relues par l’agent, répartition inégale ; les exemples sans référence validée sont exclus.'}
Path('experiments/dataset-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(result['questions'],'questions ;',result['reference_count'],'références vérifiées ;',len(near),'paires proches à examiner.')
