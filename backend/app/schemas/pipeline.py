"""Core pipeline schemas: PDF extraction, research analysis, evidence, script, job, report."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    """Reject unknown model/API fields instead of silently discarding them."""

    model_config = ConfigDict(extra="forbid")


class JobStage(str, Enum):
    QUEUED = "queued"
    WAITING_FOR_QUOTA = "waiting_for_quota"
    EXTRACTING = "extracting"
    ANALYZING = "analyzing"
    VERIFYING_EVIDENCE = "verifying_evidence"
    WRITING_SCRIPT = "writing_script"
    COMPOSING_STORYBOARD = "composing_storyboard"
    COMPILING_ANIMATION = "compiling_animation"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_STAGES = frozenset({JobStage.COMPLETED, JobStage.FAILED, JobStage.CANCELLED})


class PageText(StrictModel):
    page: int = Field(ge=1)
    text: str
    char_count: int = Field(ge=0)


class SectionSpan(StrictModel):
    name: str = Field(min_length=1, max_length=80)
    start_page: int = Field(ge=1)
    end_page: int = Field(ge=1)
    excerpt: str = Field(max_length=12000)


class PaperExtraction(StrictModel):
    paper_id: str = Field(min_length=1, max_length=64)
    filename: str = Field(min_length=1, max_length=180)
    sha256: str = Field(min_length=64, max_length=64)
    page_count: int = Field(ge=1, le=40)
    title: str = Field(min_length=1, max_length=200)
    authors: list[str] = Field(default_factory=list, max_length=20)
    abstract: str = Field(default="", max_length=4000)
    research_problem: str = Field(default="", max_length=4000)
    existing_approaches: str = Field(default="", max_length=4000)
    proposed_method: str = Field(default="", max_length=6000)
    experimental_findings: str = Field(default="", max_length=6000)
    limitations: str = Field(default="", max_length=4000)
    conclusion: str = Field(default="", max_length=4000)
    sections: list[SectionSpan] = Field(default_factory=list)
    pages: list[PageText] = Field(min_length=1)
    warnings: list[str] = Field(default_factory=list)
    license_info: str = Field(default="unknown", max_length=160)


class ResearchAnalysis(StrictModel):
    title: str = Field(min_length=1, max_length=160)
    main_question: str = Field(min_length=1, max_length=500)
    motivation: str = Field(min_length=1, max_length=500)
    existing_limitation: str = Field(min_length=1, max_length=500)
    proposed_method: str = Field(min_length=1, max_length=700)
    core_mechanism: str = Field(min_length=1, max_length=700)
    key_contribution: str = Field(min_length=1, max_length=500)
    main_result: str = Field(min_length=1, max_length=500)
    limitations: str = Field(min_length=1, max_length=500)
    domain_category: Literal[
        "neural_network",
        "transformer_attention",
        "robotics",
        "algorithm",
        "vision",
        "optimization",
        "data_systems",
    ] = "neural_network"


class EvidenceClaim(StrictModel):
    id: str = Field(min_length=1, max_length=24)
    text: str = Field(min_length=1, max_length=320)
    page: int = Field(ge=1)
    section: str = Field(min_length=1, max_length=80)
    quote: str = Field(min_length=1, max_length=400)
    status: Literal["verified", "flagged", "rejected"] = "verified"
    confidence: float = Field(ge=0.0, le=1.0, default=0.8)
    verification_note: str = Field(default="", max_length=240)


class EvidenceBundle(StrictModel):
    claims: list[EvidenceClaim] = Field(default_factory=list, max_length=16)
    rejected_count: int = Field(ge=0, default=0)


class ScriptSegment(StrictModel):
    role: Literal["hook", "problem", "solution", "mechanism", "result", "limitation"]
    narration: str = Field(min_length=1, max_length=280)
    claim_ids: list[str] = Field(default_factory=list, max_length=6)
    duration_share: float = Field(gt=0.0, le=1.0)


class NarrationScript(StrictModel):
    target_duration_s: Literal[30, 60]
    total_words: int = Field(ge=1)
    segments: list[ScriptSegment] = Field(min_length=3, max_length=8)

    @field_validator("segments")
    @classmethod
    def check_shares(cls, v: list[ScriptSegment]) -> list[ScriptSegment]:
        total = sum(s.duration_share for s in v)
        if not (0.9 <= total <= 1.1):
            raise ValueError(f"duration_share sum must be ~1.0, got {total:.2f}")
        return v


class ReviewVerdict(StrictModel):
    approved: bool
    issues: list[str] = Field(default_factory=list)
    supported_claim_ids: list[str] = Field(default_factory=list)
    rejected_claim_ids: list[str] = Field(default_factory=list)
    notes: str = Field(default="", max_length=600)


class StageTiming(StrictModel):
    stage: JobStage
    duration_ms: int = Field(ge=0)


class GenerationReport(StrictModel):
    job_id: str
    paper_id: str
    title: str
    duration_s: Literal[30, 60]
    provider_name: str = "ollama"
    model_name: str
    status: JobStage
    review_status: Literal[
        "ai_generated",
        "machine_validated",
        "human_reviewed",
        "verification_failed",
    ]
    page_count: int = Field(ge=0)
    supported_claims_count: int = Field(ge=0)
    rejected_claims_count: int = Field(ge=0)
    stage_timings: list[StageTiming] = Field(default_factory=list)
    total_duration_ms: int = Field(ge=0)
    peak_memory_mb: float = Field(ge=0.0)
    ai_requests: int = Field(ge=0, default=0)
    input_tokens: int = Field(ge=0, default=0)
    output_tokens: int = Field(ge=0, default=0)
    cache_hit: bool = False
    warnings: list[str] = Field(default_factory=list)
    error_code: str | None = None
    error: str | None = None


class PaperUploadResponse(StrictModel):
    paper_id: str
    title: str
    authors: list[str]
    page_count: int
    license_info: str
    warnings: list[str]
    sections_detected: list[str]


class CreateJobRequest(StrictModel):
    paper_id: str = Field(min_length=1, max_length=64)
    duration_s: Literal[30, 60] = 30
    provider: Literal["ollama", "gemini", "mock"] = "ollama"
    cloud_consent: bool = False
    document_visibility: Literal["private", "approved_public"] = "private"
    use_cache: bool = True
    defer_on_quota_exhaustion: bool = False
    use_mock_provider: bool = False


class JobStatusResponse(StrictModel):
    job_id: str
    paper_id: str
    duration_s: Literal[30, 60]
    provider_name: str = "ollama"
    stage: JobStage
    error_code: str | None = None
    error: str | None = None
    review_status: str | None = None
    cache_hit: bool = False
    ai_requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    artifacts_available: list[str] = Field(default_factory=list)
    stage_timings: list[StageTiming] = Field(default_factory=list)
    peak_memory_mb: float | None = None
