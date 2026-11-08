"""Contrôle exhaustif des passages des six collections actives ; aucun modèle chargé."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app import db, services


def verify_metadata(chunk, index, nodes):
    """Cohérence référentielle ; ne certifie pas l'interprétation juridique des titres."""
    assert chunk['method'] == index['method'], 'Méthode incohérente'
    assert chunk['corpus_version'] == 'fin-2023', 'Édition inattendue'
    chain = []
    seen = set()
    identity = chunk.get('parent_id')
    while identity:
        assert identity not in seen, 'Cycle dans les parents'
        assert identity in nodes, 'Parent absent de la structure persistée'
        node = nodes[identity]
        assert node['document_id'] == index['document_id'], 'Parent provenant d’un autre document'
        seen.add(identity)
        chain.append(node)
        identity = node.get('parent_id')
    assert chunk['hierarchy_path'] == (chain[0]['hierarchy_path'] if chain else [])
    for key, kinds in [
        ('part', ('partie',)), ('section', ('section',)), ('subsection', ('sous-section',)),
        ('legal_text', ('loi', 'dahir', 'circulaire', 'directive', 'décision')),
    ]:
        ancestor = next((n for n in chain if n['type'] in kinds), None)
        assert chunk.get(key + '_id') == (ancestor['id'] if ancestor else None)
        assert chunk.get(key + '_title') == (ancestor['title'] if ancestor else None)
        if key == 'legal_text':
            assert chunk.get('legal_text_type') == (ancestor['type'] if ancestor else None)
            assert chunk.get('legal_text_reference') == (ancestor.get('legal_reference') if ancestor else None)
    article = next((n for n in chain if n['type'] == 'article'), None)
    assert chunk.get('article_number') == (article.get('article_number') if article else None)
    context = ' > '.join(chain[0]['hierarchy_path'])[-600:] if chain else ''
    assert chunk['context_description'] == context, 'Contexte non conforme à la hiérarchie'
    assert chunk['contextualized_text'] == (context + '\n' + chunk['source_text']).strip()


def audit(indexes, pages):
    results = []
    nodes = {node['id']: node for node in db.listing('node')}
    for index in indexes:
        config = services.qdrant().get_collection(index['collection']).config.params.vectors
        assert config.size == index['dimension'], 'Dimension vectorielle incompatible'
        assert config.distance.value == 'Cosine', 'Métrique vectorielle inattendue'
        offset = None
        seen = set()
        covered = set()
        coverage = {p['page']: bytearray(len(p['text'])) for p in pages[:index['pages']]}
        payload_bytes = 0
        source_bytes = 0
        while True:
            points, offset = services.qdrant().scroll(
                index['collection'], limit=128, offset=offset, with_payload=True, with_vectors=False
            )
            for point in points:
                chunk = point.payload
                assert str(point.id).replace('-', '') == chunk['id'].replace('-', '')
                assert point.id not in seen, 'ID dupliqué dans la collection'
                seen.add(point.id)
                assert chunk['document_id'] == index['document_id']
                verify_metadata(chunk, index, nodes)
                assert chunk['source_offsets'], 'Provenance absente'
                parts = []
                for span in chunk['source_offsets']:
                    raw = pages[span['page'] - 1]['text']
                    assert 0 <= span['start'] < span['end'] <= len(raw)
                    assert span['page'] <= index['pages']
                    parts.append(raw[span['start']:span['end']])
                    covered.add(span['page'])
                    coverage[span['page']][span['start']:span['end']] = bytes([1]) * (span['end'] - span['start'])
                assert ''.join(parts) == chunk['source_text'], 'Texte ne correspondant pas à la source'
                assert chunk['pdf_page_start'] == chunk['source_offsets'][0]['page']
                assert chunk['pdf_page_end'] == chunk['source_offsets'][-1]['page']
                assert chunk['source_text'] in chunk['contextualized_text']
                source_bytes += len(chunk['source_text'].encode())
                payload_bytes += len(json.dumps(chunk, ensure_ascii=False, separators=(',', ':')).encode())
            if offset is None:
                break
        assert len(seen) == index['count'] == services.qdrant().count(index['collection'], exact=True).count
        uncovered = []
        missing_count = 0
        for p in pages[:index['pages']]:
            missing = [i for i, c in enumerate(p['text']) if c.isalnum() and not coverage[p['page']][i]]
            missing_count += len(missing)
            if missing:
                uncovered.append({'page': p['page'], 'count': len(missing), 'first_offsets': missing[:20]})
        assert missing_count == 0, f'{missing_count} caractères alphanumériques source non couverts'
        results.append({
            'collection': index['collection'], 'method': index['method'], 'mode': index['mode'],
            'pages_requested': index['pages'], 'chunks_checked': len(seen),
            'covered_pages': len(covered), 'first_source_page': min(covered), 'last_source_page': max(covered),
            'pages_without_chunks': [p['page'] for p in pages[:index['pages']] if p['page'] not in covered],
            'uncovered_alphanumeric_characters': missing_count,
            'uncovered_alphanumeric_pages': uncovered,
            'source_utf8_bytes_with_overlap': source_bytes,
            'payload_json_utf8_bytes': payload_bytes,
            'dense_float32_vector_bytes': len(seen) * index['dimension'] * 4,
            'storage_scope': 'Volume logique ; exclut index HNSW, WAL, compression, réplication et allocation disque.',
            'hierarchy_and_context_checked': True,
            'vector_configuration_checked': True,
        })
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--pages', type=int)
    args = parser.parse_args()
    indexes = services.active_indexes(db.listing('index'))
    assert len(indexes) == 6, 'Six index cohérents requis'
    if args.pages is not None:
        assert all(i['pages'] == args.pages for i in indexes), 'Périmètre différent de celui demandé'
    pages = json.loads((services.DATA / 'processed' / 'pages.json').read_text())
    result = {'indexes': audit(indexes, pages), 'all_source_offsets_checked': True, 'disk_cost_measured': False}
    target = ROOT / 'experiments' / f'provenance-audit-{indexes[0]["pages"]}-pages.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(f'{sum(i["chunks_checked"] for i in result["indexes"])} chunks réellement contrôlés ; {target.name}')
