"""Algorithmes explicites. Offsets semi-ouverts dans le texte brut de chaque page."""

import hashlib
import itertools
import re
import threading
import uuid
from functools import lru_cache
from pathlib import Path

import numpy as np
import pymupdf as fitz


def stable(value):
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def article_labels(page):
    labels = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = line["spans"]
            raw = "".join(s["text"] for s in spans).strip()
            if re.match(r"^Articles?\s+(?:\d|premier|unique)", raw, re.IGNORECASE):
                size = max(s["size"] for s in spans)
                clean = "".join(
                    s["text"] for s in spans if not s["flags"] & 1 and s["size"] >= size * 0.8
                ).strip()
                labels.append({"raw": raw, "clean": clean})
    return labels


def extract(path, limit=None):
    with fitz.open(path) as doc:
        result = []
        for i in range(min(len(doc), limit or len(doc))):
            text = doc[i].get_text(sort=True)
            result.append(
                {
                    "page": i + 1,
                    "text": text,
                    "blocks": doc[i].get_text("blocks"),
                    "empty": not text.strip(),
                    "article_labels": article_labels(doc[i]),
                }
            )
        return result


def hierarchy(pages, document_id):
    nodes, active = [], []
    pattern = re.compile(
        r"^[ \t]*(PARTIE\s+(?:[IVXLCDM]+|[0-9]+)\s*[-:.–][^\n]+|SECTION\s+.+|SOUS.SECTION\s+.+|CHAPITRE\s+.+|(?:Loi|Dahir|Circulaire|Directive|Décision)\s+[^\n]{3,180}|Articles?\s+(?:\d+|premier|unique)[^\n]*)",
        re.IGNORECASE | re.MULTILINE,
    )
    from collections import Counter

    observed = {}
    for page in pages:
        h = re.match(r"^\s*(1[01]|[1-9])\.\s+([^\n]+)", page["text"])
        if h:
            t = " ".join(h.group(2).removesuffix("PUBLIC").split())
            if t.isupper():
                observed.setdefault(h.group(1), Counter())[t] += 1
    canonical = {number: counts.most_common(1)[0][0] for number, counts in observed.items()}
    current_part = None
    seen_parts = set()
    for p in pages:
        heading = re.match(r"^\s*(1[01]|[1-9])\.\s+([^\n]+)", p["text"])
        if heading:
            title = " ".join(heading.group(2).removesuffix("PUBLIC").split())
            if (
                title == canonical.get(heading.group(1))
                and heading.group(1) not in seen_parts
                and (current_part is None or int(heading.group(1)) > int(current_part))
            ):
                active = []
                current_part = heading.group(1)
                seen_parts.add(current_part)
                part = {
                    "id": stable(f"{document_id}:part:{current_part}"),
                    "type": "partie",
                    "title": title,
                    "parent_id": None,
                    "level": 1,
                    "page_start": p["page"],
                    "offset": heading.start(),
                    "confidence": 0.8,
                    "hierarchy_path": [title],
                }
                nodes.append(part)
                active.append(part)
        for m in pattern.finditer(p["text"]):
            title = m.group(1).strip()
            raw_title = title
            kind = title.split()[0].lower()
            if kind == "articles":
                kind = "article"
            if kind in ("loi", "dahir", "circulaire", "directive", "décision"):
                if not title[0].isupper() or not re.match(
                    r"^(?:Loi|Dahir|Circulaire|Directive|Décision)\s+(?:n[°ºo]\s*)?\d", title
                ):
                    continue
            article_number = None
            if kind == "article":

                def normalized(value):
                    return re.sub(r"\s+", "", value).casefold()

                label = next(
                    (
                        candidate
                        for candidate in p.get("article_labels", [])
                        if normalized(title).startswith(normalized(candidate["raw"]))
                    ),
                    None,
                )
                if label:
                    title = label["clean"]
                number = re.match(
                    r"Articles?\s+((?:\d+(?:[-.]\d+)*|premier|unique)(?:\s+(?:bis|ter|quater))?)",
                    title,
                    re.IGNORECASE,
                )
                if number and (label or len(number.group(1)) <= 3):
                    article_number = number.group(1)

            level = {
                "partie": 1,
                "section": 2,
                "sous-section": 3,
                "loi": 4,
                "dahir": 4,
                "circulaire": 4,
                "directive": 4,
                "décision": 4,
                "chapitre": 6,
                "article": 9,
            }.get(kind, 3)
            if kind == "section" and any(
                n["type"] in ("loi", "dahir", "circulaire", "directive", "décision") for n in active
            ):
                level = 7
            if kind == "sous-section" and any(n["level"] >= 4 for n in active):
                level = 8
            while active and active[-1]["level"] >= level:
                active.pop()
            node = {
                "id": stable(f"{document_id}:{p['page']}:{m.start()}"),
                "type": kind,
                "title": title,
                "parent_id": active[-1]["id"] if active else None,
                "level": level,
                "article_number": article_number,
                "detected_title": raw_title,
                "page_start": p["page"],
                "offset": m.start(),
                "confidence": 0.7,
            }
            node["hierarchy_path"] = [x["title"] for x in active] + [title]
            nodes.append(node)
            active.append(node)
            if kind == "dahir":
                region = p["text"][m.start() : m.end() + 300]
                law = re.search(r"\bloi\s+n[°ºo]\s*(\d+(?:[-/]\d+)+)[^\n]*", region, re.I)
                if law and "promulgation" in region[: law.start()].casefold():
                    law_title = " ".join(law.group().split())
                    law_offset = m.start() + law.start()
                    child = {
                        "id": stable(f"{document_id}:{p['page']}:{law_offset}:promulgated-law"),
                        "type": "loi",
                        "title": law_title,
                        "parent_id": node["id"],
                        "level": 5,
                        "article_number": None,
                        "detected_title": law.group(),
                        "page_start": p["page"],
                        "offset": law_offset,
                        "confidence": 0.85,
                        "hierarchy_path": node["hierarchy_path"] + [law_title],
                    }
                    nodes.append(child)
                    active.append(child)
    for i, node in enumerate(nodes):
        boundary = next((n for n in nodes[i + 1 :] if n["level"] <= node["level"]), None)
        node["page_end"] = boundary["page_start"] if boundary else pages[-1]["page"]
        node["offset_end"] = boundary["offset"] if boundary else len(pages[-1]["text"])
        reference = (
            re.search(r"(?:n[°ºo]\s*)?(\d+(?:[/-][A-Z0-9]+)+)", node["title"], re.I)
            if node["type"] in ("loi", "dahir", "circulaire", "directive", "décision")
            else None
        )
        node["legal_reference"] = reference.group(1) if reference else None
    return nodes


def model_revision():
    import os

    revision = os.getenv("EMBEDDING_REVISION")
    if revision:
        return revision
    if (
        os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
        == "intfloat/multilingual-e5-base"
    ):
        return "d128750597153bb5987e10b1c3493a34e5a4502a"
    raise ValueError("Précisez EMBEDDING_REVISION pour figer la version du modèle choisi.")


@lru_cache(maxsize=1)
def _load_model():
    import os

    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(int(os.getenv("TORCH_THREADS", "2")))
    return SentenceTransformer(
        os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base"),
        device=os.getenv("EMBEDDING_DEVICE", "cpu"),
        revision=model_revision(),
    )


_model_lock = threading.Lock()
_encode_lock = threading.Lock()


def model():
    with _model_lock:
        return _load_model()


def embed(texts, query=False):
    """Fenêtres bornées au modèle ; moyenne normalisée, aucune troncature silencieuse."""
    import os

    m = None
    prefix = (
        ("query: " if query else "passage: ")
        if "e5" in os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
        else ""
    )
    cache = Path(
        os.getenv(
            "EMBEDDING_CACHE",
            str(Path(__file__).resolve().parents[2] / "data" / "processed" / "embeddings"),
        )
    )
    cache.mkdir(parents=True, exist_ok=True)
    outputs = []
    for text in texts:
        key = stable(
            os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
            + ":"
            + model_revision()
            + ":window-mean-v1:"
            + prefix
            + text
        )
        path = cache / (key + ".npy")
        if path.exists():
            try:
                cached = np.load(path, allow_pickle=False)
                if (
                    cached.ndim != 1
                    or not np.issubdtype(cached.dtype, np.floating)
                    or not np.all(np.isfinite(cached))
                    or not np.isclose(np.linalg.norm(cached), 1, rtol=1e-3, atol=1e-5)
                ):
                    raise ValueError("Vecteur en cache invalide")
                outputs.append(cached)
                continue
            except (EOFError, ValueError, OSError):
                try:
                    path.replace(cache / (path.name + ".corrupt-" + uuid.uuid4().hex))
                except FileNotFoundError:
                    pass
        if m is None:
            m = model()
        offsets = m.tokenizer(
            text,
            add_special_tokens=False,
            return_offsets_mapping=True,
            truncation=False,
        )["offset_mapping"]
        budget = m.max_seq_length - 16
        windows = (
            [
                prefix + text[offsets[i][0] : offsets[min(i + budget, len(offsets)) - 1][1]]
                for i in range(0, len(offsets), budget - 32)
            ]
            if offsets
            else [prefix]
        )
        with _encode_lock:
            vectors = m.encode(
                windows,
                batch_size=8,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        vector = np.mean(vectors, axis=0)
        vector = vector / max(float(np.linalg.norm(vector)), 1e-12)
        if not np.all(np.isfinite(vector)) or not np.isclose(
            np.linalg.norm(vector), 1, rtol=1e-3, atol=1e-5
        ):
            raise ValueError("Embedding invalide calculé par le modèle")
        temporary = cache / (key + "." + uuid.uuid4().hex + ".npy")
        with temporary.open("wb") as file:
            np.save(file, vector)
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(path)
        outputs.append(vector)
    return np.stack(outputs)


class SourceTokenizer:
    def __init__(self, graph):
        self.graph = graph

    def __call__(self, text, **options):
        encoded = self.graph.encode(
            text, add_special_tokens=options.get("add_special_tokens", False)
        )
        return {"offset_mapping": encoded.offsets, "input_ids": encoded.ids}


@lru_cache(maxsize=1)
def tokenizer():
    """Graphe rapide de la révision figée ; aucun import de torch ou de transformers."""
    import os

    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    path = hf_hub_download(
        repo_id=os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base"),
        filename="tokenizer.json",
        revision=model_revision(),
    )
    graph = Tokenizer.from_file(path)
    graph.no_truncation()
    graph.no_padding()
    return SourceTokenizer(graph)


class BaseChunker:
    def __init__(self, size=500, overlap=100):
        if size < 8 or not 0 <= overlap < size:
            raise ValueError("Taille ou chevauchement invalide")
        self.size, self.overlap = size, overlap

    def spans(self, text):
        raise NotImplementedError

    def tokens(self, text):
        # Tokenisation exacte du modèle, offsets du tokenizer rapide.
        return tokenizer()(
            text,
            add_special_tokens=False,
            return_offsets_mapping=True,
            truncation=False,
        )["offset_mapping"]


class FixedChunker(BaseChunker):
    def spans(self, text):
        offsets = self.tokens(text)
        for i in range(0, len(offsets), self.size - self.overlap):
            end = min(i + self.size, len(offsets))
            yield offsets[i][0], offsets[end - 1][1]
            if end == len(offsets):
                break


class RecursiveChunker(FixedChunker):
    def spans(self, text):
        offsets = self.tokens(text)
        i = 0
        while i < len(offsets):
            end = min(i + self.size, len(offsets))
            if end < len(offsets):
                low, high = (
                    offsets[min(i + self.size // 2, end - 1)][0],
                    offsets[end - 1][1],
                )
                for separator in ["\n\n", "\n", ". ", "; ", " "]:
                    pos = text.rfind(separator, low, high)
                    if pos >= low:
                        end = next(
                            (j for j in range(i + 1, end) if offsets[j][0] >= pos + len(separator)),
                            end,
                        )
                        break
            yield offsets[i][0], offsets[end - 1][1]
            if end == len(offsets):
                break
            i = max(i + 1, end - self.overlap)


class SemanticChunker(FixedChunker):
    def __init__(self, size=500, overlap=100, threshold=0.72, min_tokens=100, window=1):
        super().__init__(size, overlap)
        if not -1 <= threshold <= 1 or not 1 <= window <= 10 or min_tokens < 1:
            raise ValueError("Paramètres sémantiques invalides")
        self.threshold = threshold
        self.min_tokens = min(min_tokens, size)
        self.window = window

    def spans(self, text):
        sentences = list(re.finditer(r"[^.!?]+(?:[.!?]+|$)", text))
        if not sentences:
            return
        vectors = embed([s.group() for s in sentences])
        if self.window > 1:
            vectors = np.array(
                [
                    np.mean(vectors[i : min(i + self.window, len(vectors))], axis=0)
                    for i in range(len(vectors))
                ]
            )
            vectors = vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
        start = sentences[0].start()
        for i, s in enumerate(sentences):
            length = len(self.tokens(text[start : s.end()]))
            change = (
                i + 1 < len(sentences)
                and float(np.dot(vectors[i], vectors[i + 1])) < self.threshold
            )
            if (
                length >= self.size
                or (length >= self.min_tokens and change)
                or i == len(sentences) - 1
            ):
                for a, b in super().spans(text[start : s.end()]):
                    yield start + a, start + b
                start = s.end()


class ContextEnricher:
    def enrich(self, chunk, parent, preceding="", following=""):
        description = " > ".join(parent.get("hierarchy_path", []))[-600:] if parent else ""
        return dict(
            chunk,
            context_description=description,
            preceding_context=preceding[-200:],
            following_context=following[:200],
            contextualized_text=(description + "\n" + chunk["source_text"]).strip(),
            metadata_confidence=parent.get("confidence", 0) if parent else 0,
        )


def chunk_pages(
    pages,
    nodes,
    method,
    document_id,
    size=500,
    overlap=100,
    semantic_threshold=0.72,
    semantic_min_tokens=100,
    semantic_window=1,
):
    """Concaténation sans ajout de caractères ; provenance exacte même entre pages."""
    chunker = (
        SemanticChunker(size, overlap, semantic_threshold, semantic_min_tokens, semantic_window)
        if method == "semantic"
        else {"fixed": FixedChunker, "recursive": RecursiveChunker}[method](size, overlap)
    )
    intervals = []
    texts = []
    position = 0
    for page in pages:
        intervals.append((position, position + len(page["text"]), page))
        texts.append(page["text"])
        position += len(page["text"])
    text = "".join(texts)
    starts = {p["page"]: a for a, b, p in intervals}
    bases = {p["page"]: p.get("source_start", 0) for p in pages}

    def position_of(node):
        return starts[node["page_start"]] + node["offset"] - bases[node["page_start"]]

    ordered = sorted(
        [n for n in nodes if n["page_start"] in starts],
        key=lambda n: (n["page_start"], n["offset"]),
    )
    boundaries = sorted(
        {0, len(text)}
        | {
            position_of(n)
            for n in ordered
            if 0 <= position_of(n) <= len(text)
            and n["type"] in ("article", "loi", "dahir", "circulaire", "directive", "décision")
        }
    )
    by_id = {n["id"]: n for n in nodes}
    result = []
    for left, right in itertools.pairwise(boundaries):
        for a, b in chunker.spans(text[left:right]):
            a, b = a + left, b + left
            provenance = [
                {
                    "page": p["page"],
                    "start": max(a, x) - x + p.get("source_start", 0),
                    "end": min(b, y) - x + p.get("source_start", 0),
                }
                for x, y, p in intervals
                if max(a, x) < min(b, y)
            ]
            if not provenance:
                continue
            candidates = [n for n in ordered if position_of(n) <= a]
            # Pour une page isolée, retrouver aussi le parent commencé auparavant.
            if not candidates:
                candidates = sorted(
                    [n for n in nodes if n["page_start"] < provenance[0]["page"]],
                    key=lambda n: (n["page_start"], n["offset"]),
                )
            parent = candidates[-1] if candidates else None
            c = {
                "id": stable(f"{document_id}:multipage-v2:{method}:{size}:{overlap}:{provenance}"),
                "document_id": document_id,
                "corpus_version": "fin-2023",
                "method": method,
                "source_text": text[a:b],
                "pdf_page_start": provenance[0]["page"],
                "pdf_page_end": provenance[-1]["page"],
                "source_offsets": provenance,
                "parent_id": parent["id"] if parent else None,
                "hierarchy_path": parent["hierarchy_path"] if parent else [],
                "chunk_position": len(result),
                "tokens": len(chunker.tokens(text[a:b])),
            }
            chain = []
            cursor = parent
            seen = set()
            while cursor and cursor["id"] not in seen:
                chain.append(cursor)
                seen.add(cursor["id"])
                cursor = by_id.get(cursor["parent_id"])
            for key, kinds in [
                ("part", ("partie",)),
                ("section", ("section",)),
                ("subsection", ("sous-section",)),
                ("legal_text", ("loi", "dahir", "circulaire", "directive", "décision")),
            ]:
                node = next((n for n in chain if n["type"] in kinds), None)
                c[key + "_id"] = node["id"] if node else None
                c[key + "_title"] = node["title"] if node else None
                if key == "legal_text":
                    c["legal_text_type"] = node["type"] if node else None
                    c["legal_text_reference"] = node.get("legal_reference") if node else None
            article = next((n for n in chain if n["type"] == "article"), None)
            c["article_number"] = article.get("article_number") if article else None
            result.append(ContextEnricher().enrich(c, parent, text[:a], text[b:]))
    return result
