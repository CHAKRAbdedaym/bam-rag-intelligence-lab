"""Contrats explicites, bornés et indépendants des anciens benchmarks de retrieval."""

import math
from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


def now():
    return datetime.now(UTC).isoformat()


def identity():
    return str(uuid4())


class Status(StrEnum):
    QUEUED = "QUEUED"
    RETRIEVING = "RETRIEVING"
    DRAFTING = "DRAFTING"
    VALIDATING = "VALIDATING"
    REVISING = "REVISING"
    FINALIZING = "FINALIZING"
    VALIDATED = "VALIDATED"
    PARTIALLY_VALIDATED = "PARTIALLY_VALIDATED"
    BLOCKED = "BLOCKED"
    TIMEOUT = "TIMEOUT"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


AGENTS = {
    "main_synthesis_agent": "Agent principal — analyse et synthèse",
    "reference_verifier_agent": "Vérification des références",
    "synthesis_reviewer_agent": "Contrôle de la synthèse",
    "consistency_verifier_agent": "Contrôle de cohérence",
    "completeness_research_agent": "Recherche d’éléments manquants",
}
CONTROLLERS = list(AGENTS)[1:]
TERMINAL = {
    Status.VALIDATED,
    Status.PARTIALLY_VALIDATED,
    Status.BLOCKED,
    Status.TIMEOUT,
    Status.FAILED,
    Status.CANCELLED,
}


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=8, max_length=4000)
    context: str = Field(default="", max_length=4000)
    selected_retrieval_method: Literal["fixed", "recursive", "semantic", "hybrid"] = "hybrid"
    selected_context_mode: Literal["baseline", "contextualized"] = "contextualized"
    top_k: int = Field(default=5, ge=1, le=10)
    max_cycles: int = Field(default=3, ge=1, le=5)
    timeout_seconds: int = Field(default=900, ge=10, le=900)
    max_llm_calls: int = Field(default=16, ge=1, le=26)
    max_searches: int = Field(default=4, ge=1, le=8)
    context_token_budget: int = Field(default=7000, ge=1000, le=12000)
    configuration: Literal["baseline", "multiagent"] = "multiagent"
    idempotency_key: str = Field(default_factory=identity, pattern=r"^[a-zA-Z0-9_-]{1,100}$")


class MultiAgentQuestion(RunRequest):
    run_id: str
    deadline: str
    created_at: str = Field(default_factory=now)
    status: Status = Status.QUEUED


class Proof(BaseModel):
    source_id: str
    quote: str = Field(min_length=8, max_length=2500)
    page: int = Field(ge=1)
    article_number: str | None = None
    legal_reference: str | None = None


class LegalClaim(BaseModel):
    claim_id: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=5, max_length=2500)
    proofs: list[Proof] = Field(default_factory=list, max_length=6)
    qualification: Literal["obligation", "condition", "interdiction", "possibilite", "limite"]


class Option(BaseModel):
    option_id: str
    title: str
    conditions: list[str]
    advantages: list[str]
    risks: list[str]
    claim_ids: list[str]
    missing_information: list[str] = Field(default_factory=list)
    recommendation: str = ""


class RetrievalRequest(BaseModel):
    query: str = Field(min_length=5, max_length=1500)
    article_number: str | None = Field(default=None, max_length=60)
    legal_text_id: str | None = Field(default=None, max_length=100)
    section_id: str | None = Field(default=None, max_length=100)


class DraftContent(BaseModel):
    retrieval_requests: list[RetrievalRequest] = Field(default_factory=list, max_length=2)
    summary: str = Field(min_length=10, max_length=5000)
    subquestions: list[str] = Field(min_length=1, max_length=12)
    user_facts: list[str]
    assumptions: list[str]
    legal_claims: list[LegalClaim] = Field(max_length=25)
    options: list[Option] = Field(max_length=8)
    risks: list[str]
    missing_information: list[str]
    source_ids: list[str]
    recommendation: str
    # Sous-questions effectivement traitées, jamais seulement énumérées.
    addressed_subquestions: list[int]
    insufficient_evidence: bool = False

    @model_validator(mode="after")
    def unique_ids(self):
        for values in (
            [c.claim_id for c in self.legal_claims],
            [o.option_id for o in self.options],
        ):
            if len(values) != len(set(values)):
                raise ValueError("Identifiants dupliqués")
        if any(i < 1 or i > len(self.subquestions) for i in self.addressed_subquestions):
            raise ValueError("Sous-question inconnue")
        return self


class AgentDraft(DraftContent):
    draft_id: str = Field(default_factory=identity)
    run_id: str
    iteration: int
    created_at: str = Field(default_factory=now)
    status: Literal["DRAFT_UNVERIFIED"] = "DRAFT_UNVERIFIED"


class FindingContent(BaseModel):
    severity: Literal["CRITIQUE", "MAJEURE", "MINEURE", "INFORMATION"]
    verdict: Literal["FAIL", "UNCERTAIN", "PASS"]
    description: str = Field(min_length=8, max_length=2500)
    affected_claims: list[str]
    supporting_source_ids: list[str]
    proposed_correction: str
    requires_new_retrieval: bool = False


class AgentFinding(FindingContent):
    finding_id: str = Field(default_factory=identity)
    agent_id: str
    iteration: int
    resolved: bool = False


class ClaimAssessment(BaseModel):
    claim_id: str
    verdict: Literal["SUPPORTED", "UNSUPPORTED", "UNCERTAIN"]
    source_ids: list[str]
    justification: str = Field(min_length=10, max_length=1800)


class ReviewContent(BaseModel):
    retrieval_requests: list[RetrievalRequest] = Field(default_factory=list, max_length=2)
    verdict: Literal["PASS", "FAIL", "UNCERTAIN"]
    findings: list[FindingContent] = Field(max_length=30)
    citations_checked: list[str]
    questions_covered: list[int]
    claim_assessments: list[ClaimAssessment]
    resolved_finding_ids: list[str] = Field(default_factory=list)


class ValidationReport(ReviewContent):
    run_id: str
    iteration: int
    agent_id: str
    findings: list[AgentFinding]
    created_at: str = Field(default_factory=now)
    duration_ms: float


class FinalDecision(BaseModel):
    run_id: str
    question: str
    status: Status
    final_answer: str
    options: list[Option]
    resolved_problems: list[AgentFinding]
    unresolved_problems: list[AgentFinding]
    evidence: list[dict]
    risks: list[str]
    limitations: list[str]
    visual_summary: dict
    validation_summary: dict
    total_duration_ms: float
    iterations: int
    model_usage: dict
    created_at: str = Field(default_factory=now)


class IssueJudgment(BaseModel):
    issue_id: str
    resolved: bool
    claim_ids: list[str]
    justification: str = Field(min_length=10)


class OptionJudgment(BaseModel):
    expected_option_id: str
    actual_option_ids: list[str]
    pertinent: bool
    justified: bool
    justification: str = Field(min_length=10)


class EvaluationJudgment(BaseModel):
    issues: list[IssueJudgment]
    options: list[OptionJudgment]
    legal_grounding: float = Field(ge=0, le=1)
    consistency: float = Field(ge=0, le=1)
    synthesis_quality: float = Field(ge=0, le=1)
    critical_legal_error: bool
    justification: str = Field(min_length=20)


class EvaluationRequest(BaseModel):
    question_ids: list[str] = Field(default_factory=list, max_length=20)
    free_tier_confirmed: bool = False
    max_questions: int = Field(default=20, ge=1, le=20)
    max_total_calls: int = Field(default=180, ge=2, le=400)
    max_cycles: int = Field(default=3, ge=1, le=3)
    weights: dict[str, float] = Field(
        default_factory=lambda: {
            "issue_coverage": 30,
            "option_exploration": 25,
            "legal_grounding": 20,
            "consistency": 15,
            "synthesis_quality": 10,
        }
    )

    @model_validator(mode="after")
    def valid_weights(self):
        if (
            set(self.weights)
            != {
                "issue_coverage",
                "option_exploration",
                "legal_grounding",
                "consistency",
                "synthesis_quality",
            }
            or abs(sum(self.weights.values()) - 100) > 1e-8
            or any(not math.isfinite(v) or v < 0 for v in self.weights.values())
        ):
            raise ValueError("Cinq poids positifs totalisant 100 sont requis.")
        return self
