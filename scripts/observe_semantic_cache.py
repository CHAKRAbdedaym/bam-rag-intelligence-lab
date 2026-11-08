"""Observation du cache des phrases : aucun modèle chargé, aucun job modifié."""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app import db,rag,services
pages=json.loads((services.DATA/'processed/pages.json').read_text())
starts={};parts=[];position=0
for page in pages:
    starts[page['page']]=position;parts.append(page['text']);position+=len(page['text'])
text=''.join(parts)
boundaries=sorted({0,len(text)}|{starts[n['page_start']]+n['offset'] for n in db.listing('node') if n['page_start'] in starts and n['type'] in ('article','loi','dahir','circulaire','directive','décision')})
keys=set();occurrences=0
for left,right in zip(boundaries,boundaries[1:]):
    for match in re.finditer(r'[^.!?]+(?:[.!?]+|$)',text[left:right]):
        keys.add(rag.stable('intfloat/multilingual-e5-base:'+rag.model_revision()+':window-mean-v1:passage: '+match.group()))
        occurrences+=1
cache=services.DATA/'processed/embeddings'
available={p.stem for p in cache.glob('*.npy')}
result={'observed_at':datetime.now(timezone.utc).isoformat(),'sentence_occurrences':occurrences,'unique_sentence_embeddings':len(keys),'cached_sentence_embeddings':len(keys&available),'missing_sentence_embeddings':len(keys-available),'scope':'Phrases du corpus complet selon frontières juridiques courantes et méthode sémantique ; présence des fichiers uniquement, aucune validation de collection et aucune estimation du temps restant.'}
Path('experiments/semantic-cache-observation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps(result,ensure_ascii=False))
