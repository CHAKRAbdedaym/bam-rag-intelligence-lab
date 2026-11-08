import json

import pymupdf
import pytest

from app import services


def make_pdf(path):
    with pymupdf.open() as document:
        for title in ["Article 1. Premier passage.", "Article 2. Deuxieme page."]:
            page = document.new_page()
            page.insert_text((60, 70), title)
        document.save(path)


def test_fresh_source_cache_covers_entire_pdf_and_is_reused(tmp_path, monkeypatch):
    pdf = tmp_path / "fixture.pdf"
    make_pdf(pdf)
    processed = tmp_path / "processed"
    pages = services.source_pages(pdf, "fixture-doc", processed)
    assert len(pages) == 2 and "Deuxieme page" in pages[1]["text"]
    assert json.loads((processed / "manifest.json").read_text())["document_id"] == "fixture-doc"
    assert json.loads((processed / "pages.json").read_text())[1]["page"] == 2
    original = (processed / "pages.json").read_bytes()

    def forbidden(*args, **kwargs):
        raise AssertionError("Extraction inutile malgré cache complet valide")

    monkeypatch.setattr(services.rag, "extract", forbidden)
    assert services.source_pages(pdf, "fixture-doc", processed) == pages
    assert (processed / "pages.json").read_bytes() == original


def test_partial_legacy_master_cache_is_completed_from_real_pdf(tmp_path):
    pdf = tmp_path / "fixture.pdf"
    make_pdf(pdf)
    processed = tmp_path / "processed"
    processed.mkdir()
    (processed / "pages.json").write_text(
        json.dumps([{"page": 1, "text": "Ancien extrait partiel"}])
    )
    (processed / "manifest.json").write_text(json.dumps({"document_id": "fixture-doc", "pages": 1}))
    pages = services.source_pages(pdf, "fixture-doc", processed)
    assert len(pages) == 2
    assert "Premier passage" in pages[0]["text"]
    assert json.loads((processed / "manifest.json").read_text())["pages"] == 2


def test_portable_dataset_preserves_annotation_status_and_checks_quotes():
    from scripts.import_evaluation_dataset import validate_dataset

    data = {
        "document_id": "doc",
        "questions": [
            {
                "id": "positive",
                "question": "Question sourcée",
                "validated": True,
                "validation_method": "Revue agent, aucune revue humaine indépendante",
                "references": [{"document_id": "doc", "page": 1, "start": 0, "end": 5}],
                "passage": "Texte",
            },
            {
                "id": "challenge",
                "question": "Défi non validé",
                "validated": False,
                "references": [],
            },
        ],
    }
    records = validate_dataset(data, "doc", [{"page": 1, "text": "Texte source"}])
    assert records[1]["validated"] is False
    assert records[0]["validation_method"] == data["questions"][0]["validation_method"]


@pytest.mark.parametrize("defect", ["document", "offsets", "quote"])
def test_portable_dataset_rejects_incompatible_references(defect):
    from scripts.import_evaluation_dataset import validate_dataset

    data = {
        "document_id": "doc",
        "questions": [
            {
                "id": "question",
                "validated": True,
                "references": [{"document_id": "doc", "page": 1, "start": 0, "end": 5}],
                "passage": "Texte",
            }
        ],
    }
    if defect == "document":
        data["document_id"] = "other"
    elif defect == "offsets":
        data["questions"][0]["references"][0]["end"] = 1000
    else:
        data["questions"][0]["passage"] = "Autre texte"
    with pytest.raises(ValueError):
        validate_dataset(data, "doc", [{"page": 1, "text": "Texte source"}])
