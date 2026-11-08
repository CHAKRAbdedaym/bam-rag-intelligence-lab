"""Vue de lecture conservatrice : texte brut inchangé et provenance caractère par caractère."""

import re
from collections import Counter


def repeated_margins(pages, minimum_pages=3, fraction=0.6):
    """Signale les lignes de marge répétées, sans supprimer de texte juridique."""
    counts = Counter()
    margins = {}
    for page in pages:
        lines = list(re.finditer(r"[^\n]+", page["text"]))
        candidates = lines[:2] + lines[-2:]
        selected = {(m.start(), m.end()): m for m in candidates if m.group().strip()}
        margins[page["page"]] = list(selected.values())
        counts.update({m.group().strip() for m in selected.values()})
    threshold = max(minimum_pages, int(len(pages) * fraction + 0.999))
    return [
        {
            "page": number,
            "start": m.start(),
            "end": m.end(),
            "text": m.group(),
            "occurrences": counts[m.group().strip()],
            "action": "signalé, conservé dans le texte source",
        }
        for number, lines in margins.items()
        for m in lines
        if counts[m.group().strip()] >= threshold
    ]


def reading_view(text):
    """Normalise espaces, césures discrétionnaires et CR ; les césures ambiguës restent intactes."""
    output = []
    offsets = []
    removed = []
    for position, char in enumerate(text):
        if char == "\u00ad":
            removed.append(
                {"start": position, "end": position + 1, "reason": "tiret discrétionnaire"}
            )
            continue
        replacement = " " if char in "\u00a0\u202f\t" else "\n" if char == "\r" else char
        if (
            replacement == "\n"
            and char == "\r"
            and position + 1 < len(text)
            and text[position + 1] == "\n"
        ):
            removed.append({"start": position, "end": position + 1, "reason": "CR dans CRLF"})
            continue
        if replacement == " " and output and output[-1] == " ":
            removed.append({"start": position, "end": position + 1, "reason": "espace répété"})
            continue
        output.append(replacement)
        offsets.append({"start": position, "end": position + 1})
    return {
        "source_text": text,
        "reading_text": "".join(output),
        "character_source_offsets": offsets,
        "removed_formatting": removed,
        "ambiguous_hyphenations": [
            {"start": m.start(), "end": m.end()} for m in re.finditer(r"\w-\s*\n\s*\w", text)
        ],
        "policy": "Vue de lecture uniquement ; source et embeddings existants inchangés. Césures ambiguës conservées.",
    }
