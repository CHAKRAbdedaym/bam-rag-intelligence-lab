"""Import portable après vérification du PDF et des références ; aucun statut humain inventé."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app import db, rag, services


def validate_dataset(dataset, document_id, pages):
    if dataset['document_id'] != document_id:
        raise ValueError('Le dataset ne correspond pas au PDF présent.')
    identities = set()
    for question in dataset['questions']:
        if question['id'] in identities:
            raise ValueError('Identifiant de question dupliqué.')
        identities.add(question['id'])
        references = question.get('references', [])
        if question.get('validated') and not references:
            raise ValueError('Question positive sans référence.')
        passages = []
        for ref in references:
            if ref.get('document_id') != document_id or not 1 <= ref['page'] <= len(pages):
                raise ValueError('Document ou page de référence incompatible.')
            raw = pages[ref['page']-1]['text']
            if not 0 <= ref['start'] < ref['end'] <= len(raw):
                raise ValueError('Offsets de référence invalides.')
            passages.append(raw[ref['start']:ref['end']])
        expected = question.get('passages') or ([question['passage']] if question.get('passage') else None)
        if expected is not None and expected != passages:
            raise ValueError('Le passage enregistré ne correspond pas aux offsets source.')
    return dataset['questions']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=ROOT/'experiments/evaluation-dataset-reviewed-v2.json')
    args = parser.parse_args()
    path = services.pdf()
    identity = rag.stable(path.read_bytes().hex())
    pages = services.source_pages(path, identity, services.DATA/'processed')
    records = validate_dataset(json.loads(args.file.read_text()), identity, pages)
    for record in records:
        db.save(record['id'], 'question', {k:v for k,v in record.items() if k!='id'})
    print(f'{len(records)} questions importées ; statuts d’annotation originaux conservés.')


if __name__ == '__main__':
    main()
