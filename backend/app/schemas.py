from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SourceSpan(BaseModel):
    page: int = Field(ge=1)
    start: int = Field(ge=0)
    end: int = Field(ge=0)


class RetrievedChunk(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    document_id: str
    source_text: str
    contextualized_text: str
    pdf_page_start: int
    pdf_page_end: int
    source_offsets: list[SourceSpan]
    hierarchy_path: list[str]
    score: float
    rank: int
    tokens: int
    legal_text_id: str | None = None
    legal_text_reference: str | None = None
    article_number: str | None = None


class IndexInfo(BaseModel):
    model_config = ConfigDict(extra="allow")
    collection: str
    document_id: str
    method: Literal["fixed", "recursive", "semantic", "hybrid"]
    mode: Literal["baseline", "contextualized"]
    model: str
    dimension: int
    count: int
    pages: int
    status: str


class RetrievalResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    hits: list[RetrievedChunk]
    latency_ms: float
    embedding_ms: float
    vector_search_ms: float
    index: IndexInfo


class HierarchicalResponse(RetrievalResponse):
    parents: list[dict | None]
    neighbors: list[dict]


class JobSummary(BaseModel):
    id: str
    type: str
    status: str
    progress: dict
    pages_requested: int | None = None
    state_origin: Literal["redis", "postgres_only"]
