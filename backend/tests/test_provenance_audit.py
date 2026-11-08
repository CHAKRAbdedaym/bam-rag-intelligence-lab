from copy import deepcopy

import pytest
from scripts.audit_real_provenance import verify_metadata


def source_metadata():
    law = {
        "id": "law",
        "type": "loi",
        "title": "Loi 40-17",
        "document_id": "doc",
        "parent_id": None,
        "hierarchy_path": ["Loi 40-17"],
        "legal_reference": "40-17",
    }
    article = {
        "id": "article",
        "type": "article",
        "title": "Article 6",
        "document_id": "doc",
        "parent_id": "law",
        "hierarchy_path": ["Loi 40-17", "Article 6"],
        "article_number": "6",
    }
    chunk = {
        "method": "fixed",
        "corpus_version": "fin-2023",
        "parent_id": "article",
        "hierarchy_path": article["hierarchy_path"],
        "source_text": "Texte extrait.",
        "legal_text_id": "law",
        "legal_text_title": "Loi 40-17",
        "legal_text_type": "loi",
        "legal_text_reference": "40-17",
        "article_number": "6",
        "context_description": "Loi 40-17 > Article 6",
        "contextualized_text": "Loi 40-17 > Article 6\nTexte extrait.",
    }
    return chunk, {"method": "fixed", "document_id": "doc"}, {"law": law, "article": article}


def test_metadata_audit_accepts_exact_ancestry_and_context():
    verify_metadata(*source_metadata())


@pytest.mark.parametrize(
    "defect", ["missing_parent", "other_document", "wrong_article", "invented_context", "cycle"]
)
def test_metadata_audit_rejects_broken_or_invented_links(defect):
    chunk, index, nodes = deepcopy(source_metadata())
    if defect == "missing_parent":
        chunk["parent_id"] = "missing"
    elif defect == "other_document":
        nodes["law"]["document_id"] = "other"
    elif defect == "wrong_article":
        chunk["article_number"] = "7"
    elif defect == "invented_context":
        chunk["contextualized_text"] = "Obligation inventée.\nTexte extrait."
    else:
        nodes["law"]["parent_id"] = "article"
    with pytest.raises(AssertionError):
        verify_metadata(chunk, index, nodes)
