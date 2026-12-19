import json
import os
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue
from sqlalchemy.exc import SQLAlchemyError

from . import db
from . import services as svc
from .gemini_errors import DEFAULT_MODEL, report_generation_failure
from .grounding import PROMPT_VERSION, quality_checks, source_map
from .schemas import HierarchicalResponse, JobSummary, RetrievalResponse


@asynccontextmanager
async def lifespan(app):
    yield


app = FastAPI(title="BAM RAG Intelligence Lab", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValueError)
async def invalid(req, exc):

    return JSONResponse(status_code=409, content={"detail": str(exc)})


def redis():
    return Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6388/0"))


class Query(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=2, max_length=4000)
    method: Literal["fixed", "recursive", "semantic", "hybrid"] = "fixed"
    mode: Literal["baseline", "contextualized"] = "baseline"
    top_k: int = Field(default=5, ge=1, le=20)
    filters: dict[str, str] | None = None


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/status")
def status():
    deps = {}
    for name, check in [
        ("postgres", lambda: db.engine.connect().close()),
        ("qdrant", lambda: svc.qdrant().get_collections()),
        ("redis", lambda: redis().ping()),
    ]:
        try:
            check()
            deps[name] = "opérationnel"
        except Exception:  # noqa: BLE001 — frontière API/SSE : état explicite, erreur sensible masquée.
            deps[name] = "indisponible"
    documents = db.listing("document") if deps.get("postgres") == "opérationnel" else []
    indexes = db.listing("index") if deps.get("postgres") == "opérationnel" else []
    active = {i["collection"] for i in svc.active_indexes(indexes)}
    indexes = [dict(i, active=i["collection"] in active) for i in indexes]
    try:
        from rq import Worker

        deps["worker"] = (
            "opérationnel" if Worker.all(connection=redis()) else "aucun worker disponible"
        )
    except Exception:  # noqa: BLE001 — frontière API/SSE : état explicite, erreur sensible masquée.
        deps["worker"] = "indisponible"
    return {
        "services": deps,
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY")),
        "gemini_model": os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        "embedding_model": os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base"),
        "documents": documents,
        "indexes": indexes,
    }


@app.get("/api/v1/documents")
def documents():
    return db.listing("document")


@app.get("/api/v1/documents/pdf")
def pdf():
    return FileResponse(svc.pdf(), media_type="application/pdf")


@app.get("/api/v1/documents/hierarchy")
def hierarchy():
    return sorted(db.listing("node"), key=lambda n: (n["page_start"], n["offset"]))


@app.get("/api/v1/documents/pages/{page}")
def page(page: int):
    import pymupdf as fitz

    with fitz.open(svc.pdf()) as d:
        if page < 1 or page > len(d):
            raise HTTPException(404, "Page absente")
        return {"page": page, "text": d[page - 1].get_text(sort=True)}


@app.get("/api/v1/documents/reading-view/{number}")
def document_reading_view(number: int):
    from .preprocessing import reading_view, repeated_margins

    original = page(number)
    cache = svc.DATA / "processed" / "pages.json"
    pages = json.loads(cache.read_text()) if cache.exists() else [original]
    return dict(
        page=number,
        **reading_view(original["text"]),
        repeated_margins=[m for m in repeated_margins(pages) if m["page"] == number],
    )


@app.post("/api/v1/retrieval", response_model=RetrievalResponse)
def search(q: Query):
    return svc.search(**q.model_dump())


class IndexRequest(BaseModel):
    pages: int = Field(default=20, ge=1, le=2000)
    size: int = Field(default=500, ge=32, le=2000)
    overlap: int = Field(default=100, ge=0, le=1000)
    semantic_threshold: float = Field(default=0.72, ge=-1, le=1)
    semantic_min_tokens: int = Field(default=100, ge=1, le=2000)
    semantic_window: int = Field(default=1, ge=1, le=10)

    @model_validator(mode="after")
    def validate_overlap(self):
        if self.overlap >= self.size:
            raise ValueError("Le chevauchement doit être inférieur à la taille")
        if self.semantic_min_tokens > self.size:
            raise ValueError("Le minimum sémantique dépasse la taille maximale")
        return self


@app.post("/api/v1/index")
def index(q: IndexRequest):
    from rq.job import Job
    from rq.registry import StartedJobRegistry

    connection = redis()
    queue = Queue("bam", connection=connection)
    with connection.lock("bam:index-submit", timeout=10, blocking_timeout=2):
        pending = (
            queue.get_job_ids() + StartedJobRegistry("bam", connection=connection).get_job_ids()
        )
        for id in pending:
            existing = Job.fetch(id, connection=connection)
            if existing.func_name == "app.services.ingest":
                return {"id": id, "already_running": True}
        job = queue.enqueue(
            svc.ingest,
            limit=q.pages,
            **q.model_dump(exclude={"pages"}),
            job_timeout=86400,
        )
    return {"id": job.id, "already_running": False}


@app.get("/api/v1/jobs", response_model=list[JobSummary])
def jobs():
    from rq.exceptions import NoSuchJobError
    from rq.job import Job
    from rq.registry import StartedJobRegistry

    connection = redis()
    stored = {j["id"]: j for j in db.listing("job")[:20]}
    live = StartedJobRegistry("bam", connection=connection).get_job_ids(cleanup=False)
    live += Queue("bam", connection=connection).get_job_ids(length=20)
    identities = list(dict.fromkeys(live + list(stored)))[:40]
    summaries = []
    for identity in identities:
        record = stored.get(identity, {})
        summary = {
            "id": identity,
            "type": record.get("type", "processing"),
            "status": record.get("status", "unknown"),
            "progress": {},
            "pages_requested": record.get("pages_requested"),
            "state_origin": "postgres_only",
        }
        try:
            task = Job.fetch(identity, connection=connection)
            summary.update(status=task.get_status().value, progress=task.meta, state_origin="redis")
            summary["type"] = "index" if task.func_name == "app.services.ingest" else "evaluation"
        except NoSuchJobError:
            pass
        summaries.append(summary)
    return summaries


@app.get("/api/v1/jobs/{id}")
def job(id: str):
    from rq.job import Job

    try:
        j = Job.fetch(id, connection=redis())
        state = j.get_status()
        return {
            "id": id,
            "status": state,
            "progress": j.meta,
            "result": j.result,
            "error": "Traitement échoué ; consulter les journaux serveur locaux."
            if state == "failed"
            else None,
        }
    except Exception:  # noqa: BLE001 — frontière API/SSE : état explicite, erreur sensible masquée.
        record = db.get(id)
        if record and record.get("type") == "index":
            return dict(id=id, progress={}, **record)
        raise HTTPException(404, "Traitement introuvable")


@app.get("/api/v1/conversations")
def conversations():
    return sorted(
        db.listing("conversation"),
        key=lambda c: c.get("updated_at", c.get("created_at", "")),
        reverse=True,
    )


class Conversation(BaseModel):
    mode: Literal["baseline", "contextualized"] = "baseline"
    title: str = Field(default="Nouvelle conversation", min_length=1, max_length=150)
    method: Literal["fixed", "recursive", "semantic", "hybrid"] = "fixed"


@app.post("/api/v1/conversations")
def create(c: Conversation):
    id = str(uuid.uuid4())
    db.save(
        id,
        "conversation",
        dict(
            **c.model_dump(),
            messages=[],
            created_at=datetime.now(UTC).isoformat(),
            updated_at=datetime.now(UTC).isoformat(),
        ),
    )
    return {"id": id}


@app.patch("/api/v1/conversations/{id}")
def rename(id: str, c: Conversation):
    data = db.get(id)
    if not data:
        raise HTTPException(404, "Conversation absente")
    data["title"] = c.title
    data["updated_at"] = datetime.now(UTC).isoformat()
    db.save(id, "conversation", data)
    return data


@app.delete("/api/v1/conversations/{id}")
def delete(id: str):
    with db.Session.begin() as s:
        row = s.get(db.Record, id)
        if row:
            s.delete(row)
    return {"deleted": True}


def conversation_guard(id: str):
    from redis.exceptions import LockNotOwnedError

    lock = redis().lock("bam:conversation:" + id, timeout=600, blocking=False)
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Une réponse est déjà en cours dans cette conversation.")
    try:
        yield
    finally:
        try:
            lock.release()
        except LockNotOwnedError:
            pass


@app.post("/api/v1/conversations/{id}/messages")
def chat(id: str, q: Query, guard=Depends(conversation_guard)):
    conv = db.get(id)
    if not conv or conv["method"] != q.method:
        raise HTTPException(404, "Conversation incompatible")
    prior = [m["text"] for m in conv["messages"] if m["role"] == "user"][-2:]
    retrieval_query = (
        q.model_copy(
            update={
                "question": (
                    "Contexte des questions précédentes : "
                    + " ; ".join(prior)
                    + "\nQuestion actuelle : "
                    + q.question
                )[-4000:]
            }
        )
        if prior
        else q
    )
    result = search(retrieval_query)
    result["retrieval_question"] = retrieval_query.question
    try:
        _, used, context_tokens = svc.prepare_context(result["hits"])
    except ValueError:
        used, context_tokens = [], 0
    result["generation_sources"] = [h["id"] for h in used]
    result["generation_hits"] = used
    result["source_map"] = source_map(used)
    result["prompt_version"] = PROMPT_VERSION
    result["context_tokens_embedding_tokenizer"] = context_tokens

    def stream():
        answer = ""
        yield json.dumps({"sources": result}, ensure_ascii=False) + "\n"
        if not os.getenv("GEMINI_API_KEY"):
            yield (
                json.dumps(
                    {
                        "error": "Clé Gemini non configurée. Les passages retrouvés restent consultables.",
                        "error_code": "GEMINI_KEY_MISSING",
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            return
        if not used:
            yield (
                json.dumps(
                    {
                        "error": "Les sources récupérées sont insuffisantes pour préparer une réponse. Aucune génération effectuée.",
                        "error_code": "GEMINI_SOURCES_MISSING",
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            return
        try:
            for part in svc.generate(retrieval_query.question, used):
                if part.text:
                    answer += part.text
                    yield json.dumps({"text": part.text}, ensure_ascii=False) + "\n"
            quality = quality_checks(answer, used)
            invalid = quality["invalid_citations"]
            conv["messages"] += [
                {"role": "user", "text": q.question, "mode": q.mode, "method": q.method},
                {
                    "role": "assistant",
                    "mode": q.mode,
                    "method": q.method,
                    "text": answer,
                    "sources": result,
                    "invalid_citations": invalid,
                    "support_checks": quality["claims"],
                    "answer_quality": quality,
                },
            ]
            conv["mode"] = q.mode
            conv["updated_at"] = datetime.now(UTC).isoformat()
            db.save(id, "conversation", conv)
            yield (
                json.dumps(
                    {
                        "done": True,
                        "invalid_citations": invalid,
                        "support_checks": quality["claims"],
                        "answer_quality": quality,
                    }
                )
                + "\n"
            )
        except Exception as exc:  # noqa: BLE001 — message et diagnostic structurés sans secret.
            yield json.dumps(report_generation_failure(exc), ensure_ascii=False) + "\n"

    return StreamingResponse(
        stream(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


class AnswerReview(BaseModel):
    conversation_id: str = Field(min_length=1, max_length=100)
    message_index: int = Field(ge=0)
    relevance: int = Field(ge=0, le=4)
    faithfulness: int = Field(ge=0, le=4)
    coverage: int = Field(ge=0, le=4)
    citation_accuracy: int = Field(ge=0, le=4)
    supported_claims: int = Field(ge=0, le=4)
    reviewer: str = Field(min_length=2, max_length=100)
    notes: str = Field(default="", max_length=4000)


@app.get("/api/v1/answer-reviews")
def answer_reviews():
    return db.listing("answer_review")


@app.post("/api/v1/answer-reviews", status_code=201)
def review_answer(review: AnswerReview):
    conversation = next(
        (c for c in db.listing("conversation") if c["id"] == review.conversation_id), None
    )
    if not conversation or review.message_index >= len(conversation["messages"]):
        raise HTTPException(404, "Réponse introuvable")
    message = conversation["messages"][review.message_index]
    if message["role"] != "assistant":
        raise HTTPException(422, "Sélectionnez une réponse de l’assistant")
    from datetime import UTC, datetime

    identity = str(uuid.uuid4())
    data = dict(
        **review.model_dump(),
        method=conversation["method"],
        answer_snapshot=message,
        reviewed_at=datetime.now(UTC).isoformat(),
        assessment_type="Jugement déclaré par l’utilisateur ; non vérifié indépendamment",
    )
    db.save(identity, "answer_review", data)
    return dict(id=identity, **data)


class ComparisonQuery(Query):
    generate: bool = False
    reference_question_id: str | None = None
    reference_confirmed: bool = False


@app.post("/api/v1/comparisons")
def compare(q: ComparisonQuery):
    results = {
        m: svc.search(q.question, m, q.mode, q.top_k, q.filters)
        for m in ["fixed", "recursive", "semantic", "hybrid"]
    }
    configs = {
        (
            r["index"]["document_id"],
            r["index"]["pages"],
            r["index"]["model"],
            r["index"].get("model_revision"),
            r["index"].get("hierarchy_version"),
            r["index"].get("size"),
            r["index"].get("overlap"),
            r["index"].get("embedding_policy"),
        )
        for r in results.values()
    }
    if len(configs) != 1:
        raise HTTPException(409, "Index incompatibles : corpus, pages ou modèles différents")
    from .scientific_scores import question_scores

    science = question_scores(
        q.question, results, q.top_k, q.filters, q.reference_question_id, q.reference_confirmed
    )
    if q.generate:
        shared_failure = None
        for r in results.values():
            if shared_failure:
                r["generation_error"] = shared_failure["error"]
                r["generation_failure"] = dict(shared_failure, skipped_after_shared_failure=True)
                continue
            if not os.getenv("GEMINI_API_KEY"):
                r["generation_error"] = (
                    "Clé Gemini non configurée ; résultats documentaires conservés."
                )
                r["generation_failure"] = {"error_code": "GEMINI_KEY_MISSING"}
                continue
            try:
                r["answer"] = svc.answer(q.question, r["hits"])
            except Exception as exc:  # noqa: BLE001 — diagnostic sans contenu sensible.
                failure = report_generation_failure(exc)
                r["generation_error"] = failure["error"]
                r["generation_failure"] = failure
                if failure["error_code"] in {
                    "GEMINI_QUOTA_EXHAUSTED",
                    "GEMINI_AUTHENTICATION",
                    "GEMINI_PERMISSION_DENIED",
                    "GEMINI_MODEL_UNAVAILABLE",
                    "GEMINI_NETWORK_ERROR",
                    "GEMINI_PROXY_ERROR",
                    "GEMINI_TIMEOUT",
                }:
                    shared_failure = failure
    data = {
        "scientific_scores": science,
        "question": q.question,
        "configuration": q.model_dump(),
        "generation_configuration": {
            "model": os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
            "temperature": 0,
            "max_output_tokens": 1500,
            "context_budget_embedding_tokens": 4000,
            "prompt_version": PROMPT_VERSION,
            "thinking_level": (
                "low"
                if os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
                .removeprefix("models/")
                .startswith("gemini-3")
                else None
            ),
        },
        "analysis": svc.analyze_comparison(results),
        "results": results,
        "conclusion": science["conclusion"],
    }
    id = str(uuid.uuid4())
    db.save(id, "comparison", data)
    return dict(id=id, **data)


@app.get("/api/v1/comparisons")
def comparisons():
    return db.listing("comparison")


@app.get("/api/v1/questions")
def questions():
    return db.listing("question")


class Reference(BaseModel):
    page: int = Field(ge=1)
    start: int = Field(ge=0)
    end: int = Field(gt=0)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=4000)
    references: list[Reference]
    validated: bool = False


@app.post("/api/v1/questions")
def add_question(q: Question):
    data = validate_question(q)
    id = str(uuid.uuid4())
    db.save(id, "question", data)
    return {"id": id}


def validate_question(q):
    for r in q.references:
        t = page(r.page)["text"]
        if not r.start < r.end <= len(t):
            raise HTTPException(422, "Offsets invalides")
    data = q.model_dump()
    source_id = svc.rag.stable(svc.pdf().read_bytes().hex())
    data["references"] = [dict(r, document_id=source_id) for r in data["references"]]
    return dict(
        **data,
        validation_method="Validation déclarée par l’utilisateur"
        if q.validated
        else "Référence proposée, non validée",
    )


@app.patch("/api/v1/questions/{id}")
def update_question(id: str, q: Question):
    with db.Session() as s:
        record = s.get(db.Record, id)
        if not record or record.kind != "question":
            raise HTTPException(404, "Question introuvable")
    db.save(id, "question", validate_question(q))
    return {"id": id}


@app.post("/api/v1/benchmarks")
def benchmark(q: Query):
    return benchmark_job(BenchmarkRequest(top_k=q.top_k))


@app.get("/api/v1/benchmarks")
def benchmarks():
    return db.listing("benchmark")


@app.get("/api/v1/exports/{id}")
def export(id: str, format: Literal["json", "csv", "html", "pdf"] = "json"):
    data = db.get(id)
    if not data:
        raise HTTPException(404, "Résultat absent")
    if format == "json":
        return data
    if format == "pdf":
        from .reporting import pdf_report

        return Response(
            pdf_report(data),
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=rapport-bam.pdf"},
        )
    if format == "html":
        from .reporting import comparison_report, report

        return Response(
            comparison_report(data) if "results" in data else report(data), media_type="text/html"
        )
    import csv
    import io

    rows = data.get("rows", [])
    if "results" in data:
        rows = [
            {
                "method": method,
                "question": data["question"],
                "retrieval_ms": result["latency_ms"],
                "chunks": len(result["hits"]),
                "pages": [h["pdf_page_start"] for h in result["hits"]],
                "answer": result.get("answer", {}).get("text"),
                "generation_ms": result.get("answer", {}).get("generation_ms"),
                "top_k": data.get("configuration", {}).get("top_k"),
                "passage_correct": data.get("scientific_scores", {})
                .get("question", {})
                .get(method, {})
                .get("passage_correct"),
                "first_relevant_rank": data.get("scientific_scores", {})
                .get("question", {})
                .get(method, {})
                .get("first_relevant_rank"),
                "scientific_score": data.get("scientific_scores", {})
                .get("question", {})
                .get(method, {})
                .get("score"),
                "metrics": data.get("scientific_scores", {})
                .get("question", {})
                .get(method, {})
                .get("metrics"),
                "question_conclusion": data.get("scientific_scores", {}).get("conclusion"),
                "annotation_status": data.get("scientific_scores", {}).get("annotation_status"),
                "answer_quality": result.get("answer", {}).get("answer_quality"),
            }
            for method, result in data["results"].items()
        ]
    rows = [
        {
            key: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else value
            for key, value in row.items()
        }
        for row in rows
    ]
    out = io.StringIO()
    if rows:
        w = csv.DictWriter(out, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return Response(
        out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=resultats.csv"},
    )


@app.get("/api/v1/chunks/microscope")
def microscope(
    page_number: int = 1, start: int = 0, end: int | None = None, node_id: str | None = None
):
    from . import rag

    nodes = db.listing("node")
    selected = next((n for n in nodes if n["id"] == node_id), None) if node_id else None
    if node_id and not selected:
        raise HTTPException(404, "Nœud documentaire introuvable")
    if selected:
        first, last = selected["page_start"], selected["page_end"]
        start = selected["offset"]
        end = selected.get("offset_end")
    else:
        first = last = page_number
    if last - first > 50:
        raise HTTPException(
            422, "Sélection limitée à 51 pages ; choisissez une section plus courte"
        )
    fragments = []
    for number in range(first, last + 1):
        p = page(number)
        left = start if number == first else 0
        right = end if number == last and end is not None else len(p["text"])
        if not 0 <= left <= right <= len(p["text"]):
            raise HTTPException(422, "Plage source invalide")
        p.update(text=p["text"][left:right], source_start=left)
        p["empty"] = not p["text"].strip()
        fragments.append(p)
    if not any(p["text"].strip() for p in fragments):
        raise HTTPException(422, "La sélection ne contient aucun texte")
    return {
        m: rag.chunk_pages(fragments, nodes, m, svc.rag.stable(svc.pdf().read_bytes().hex()))
        for m in ["fixed", "recursive", "semantic"]
    }


@app.post("/api/v1/retrieval/hierarchical", response_model=HierarchicalResponse)
def hierarchical(q: Query):
    if q.method == "hybrid":
        raise HTTPException(
            409,
            "Hybrid utilise déjà la fusion documentaire ; expansion hiérarchique distincte non disponible dans ce mode.",
        )
    r = search(q)
    from qdrant_client import models

    ids = {h["parent_id"] for h in r["hits"] if h.get("parent_id")}
    r["parents"] = [svc.parent_source(id) for id in ids]
    neighbors = []
    for h in r["hits"]:
        points, _ = svc.qdrant().scroll(
            r["index"]["collection"],
            scroll_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="chunk_position",
                        range=models.Range(
                            gte=max(0, h["chunk_position"] - 1),
                            lte=h["chunk_position"] + 1,
                        ),
                    )
                ]
            ),
            limit=3,
        )
        neighbors.extend(p.payload for p in points if p.payload["id"] != h["id"])
    r["neighbors"] = list({p["id"]: p for p in neighbors}.values())
    return r


@app.get("/api/v1/documents/search")
def keyword_search(q: str):
    if len(q.strip()) < 2 or len(q) > 200:
        raise HTTPException(422, "Recherche attendue : 2 à 200 caractères")
    cache = svc.DATA / "processed" / "pages.json"
    if not cache.exists():
        raise HTTPException(409, "Le texte du document doit être extrait")
    found = []
    for p in json.loads(cache.read_text()):
        start = p["text"].casefold().find(q.casefold())
        if start >= 0:
            found.append(
                {
                    "page": p["page"],
                    "snippet": p["text"][max(0, start - 80) : start + len(q) + 160],
                }
            )
        if len(found) >= 100:
            break
    return found


class BenchmarkRequest(BaseModel):
    methods: list[Literal["fixed", "recursive", "semantic", "hybrid"]] = Field(
        default=["fixed", "recursive", "semantic"], min_length=1, max_length=4
    )
    modes: list[Literal["baseline", "contextualized"]] = Field(
        default=["baseline", "contextualized"], min_length=1, max_length=2
    )
    retrieval_type: Literal["vector", "hierarchical"] = "vector"
    context_token_budget: int = Field(default=2500, ge=500, le=10000)
    top_k: int = Field(default=5, ge=1, le=20)
    question_ids: list[str] | None = None


@app.post("/api/v1/benchmark-jobs")
def benchmark_job(request: BenchmarkRequest):
    if "hybrid" in request.methods and request.retrieval_type == "hierarchical":
        raise HTTPException(
            409,
            "Hybrid est évalué par fusion RRF vectorielle ; l’expansion hiérarchique constitue une expérience distincte des trois méthodes originales.",
        )
    from .experiments import run_benchmark

    available = svc.active_indexes(db.listing("index"))
    indexes = []
    for method in ["fixed", "recursive", "semantic"]:
        for mode in ["baseline", "contextualized"]:
            found = [
                i
                for i in available
                if i["method"] == method and i["mode"] == mode and i["status"] == "ready"
            ]
            if not found:
                raise HTTPException(409, "Les six index doivent être disponibles")
            indexes.append(found[0])
    configs = {
        (
            i["document_id"],
            i["pages"],
            i["model"],
            i.get("model_revision"),
            i.get("hierarchy_version"),
            i.get("size"),
            i.get("overlap"),
            i.get("embedding_policy"),
        )
        for i in indexes
    }
    if len(configs) != 1:
        raise HTTPException(
            409, "Les index ne partagent pas le même corpus et les mêmes embeddings"
        )
    if "hybrid" in request.methods:
        from .hybrid import ensemble_index

        for mode in request.modes:
            parts = [i for i in indexes if i["mode"] == mode]
            indexes.append(ensemble_index(parts))
    indexes = [i for i in indexes if i["method"] in request.methods and i["mode"] in request.modes]
    limit = indexes[0]["pages"]
    document_id = indexes[0]["document_id"]
    all_questions = [
        q
        for q in db.listing("question")
        if q["validated"]
        and q["references"]
        and (not request.question_ids or q["id"] in request.question_ids)
    ]
    all_questions = list(
        {q["question"].strip().casefold(): q for q in reversed(all_questions)}.values()
    )
    dataset = [
        q
        for q in all_questions
        if all(r["page"] <= limit and r.get("document_id") == document_id for r in q["references"])
    ]
    if not dataset:
        raise HTTPException(409, "Aucune référence validée dans les pages indexées")
    snapshot = {
        "dataset": dataset,
        "indexes": indexes,
        "top_k": request.top_k,
        "excluded_question_ids": [q["id"] for q in all_questions if q not in dataset],
        "retrieval_type": request.retrieval_type,
        "context_token_budget": request.context_token_budget,
    }
    j = Queue("bam", connection=redis()).enqueue(run_benchmark, snapshot, job_timeout=86400)
    return {
        "id": j.id,
        "questions": len(dataset),
        "excluded": len(all_questions) - len(dataset),
    }


@app.exception_handler(SQLAlchemyError)
async def database_unavailable(request, exception):
    return JSONResponse(
        status_code=503,
        content={"detail": "Base de données indisponible. Vérifiez PostgreSQL et les migrations."},
    )


@app.exception_handler(RedisError)
async def queue_unavailable(request, exception):
    return JSONResponse(
        status_code=503,
        content={"detail": "File de traitement indisponible. Vérifiez Redis et le worker."},
    )


@app.exception_handler(ResponseHandlingException)
@app.exception_handler(UnexpectedResponse)
async def vector_unavailable(request, exception):
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Service vectoriel indisponible. Vérifiez Qdrant et la collection demandée."
        },
    )


@app.get("/api/v1/benchmarks/{id}/summary")
def summary(id: str):
    from .reporting import summarize

    data = db.get(id)
    if not data:
        raise HTTPException(404, "Expérience introuvable")
    return summarize(data)


@app.middleware("http")
async def limit_payload(request, call_next):
    if request.method in {"POST", "PATCH", "PUT"}:
        try:
            if int(request.headers.get("content-length", "0")) > 262144:
                return JSONResponse(
                    status_code=413,
                    content={"detail": "Requête trop volumineuse (maximum 256 Kio)."},
                )
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Taille de requête invalide."})
        if len(await request.body()) > 262144:
            return JSONResponse(
                status_code=413,
                content={"detail": "Requête trop volumineuse (maximum 256 Kio)."},
            )
    return await call_next(request)


@app.get("/api/v1/readiness")
def readiness():
    state = status()
    required = ["postgres", "qdrant", "redis", "worker"]
    return JSONResponse(
        status_code=200
        if all(state["services"].get(s) == "opérationnel" for s in required)
        else 503,
        content={"services": state["services"]},
    )


@app.get("/api/v1/scientific-scores")
def scientific_scores():
    from .scientific_scores import ranking

    return ranking()

# Phase 2 indépendante : cinq rôles spécialisés, checkpoints et expériences séparés.
from .multiagent.api import router as multiagent_router  # noqa: E402
from .multiagent.evaluation import router as multiagent_evaluation_router  # noqa: E402

app.include_router(multiagent_router)
app.include_router(multiagent_evaluation_router)
