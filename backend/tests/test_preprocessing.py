from app.preprocessing import reading_view, repeated_margins


def test_reading_view_keeps_obligation_and_exact_character_provenance():
    source = "La\u00a0 Banque\t doit con\u00adserver les fonds.\r\nUne obliga-\ntion."
    result = reading_view(source)
    assert result["source_text"] == source
    assert "doit conserver les fonds." in result["reading_text"]
    assert "obliga-\ntion" in result["reading_text"]
    assert result["ambiguous_hyphenations"]
    assert len(result["reading_text"]) == len(result["character_source_offsets"])
    for char, span in zip(result["reading_text"], result["character_source_offsets"]):
        assert (
            source[span["start"] : span["end"]] == char
            or source[span["start"]] in "\u00a0\u202f\t\r"
        )


def test_repeated_margin_is_only_flagged_and_never_deleted():
    pages = [
        {
            "page": i,
            "text": "BANK AL-MAGHRIB\nArticle " + str(i) + " : obligation.\nRecueil fin 2023",
        }
        for i in range(1, 5)
    ]
    original = [dict(p) for p in pages]
    found = repeated_margins(pages)
    assert pages == original
    assert len(found) == 8
    assert all(item["occurrences"] == 4 for item in found)
