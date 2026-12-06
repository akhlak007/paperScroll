"""Sequential job pipeline, public caching, artifact storage, cancellation, and cleanup."""

from __future__ import annotations

import json
import shutil
import threading
import time
import tracemalloc
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from ..agents.combined_agents import run_analysis_and_evidence, run_script_and_storyboard
from ..agents.evidence_agent import run_evidence_extractor
from ..agents.research_agent import run_research_analyzer
from ..agents.reviewer_agent import run_reviewer
from ..agents.script_agent import run_script_writer
from ..agents.storyboard_agent import run_storyboard_director
from ..config import settings
from ..providers.base import ModelProvider, ProviderError
from ..providers.gemini_provider import GeminiProvider
from ..providers.ollama_provider import OllamaProvider
from ..schemas.pipeline import (
    TERMINAL_STAGES,
    GenerationReport,
    JobStage,
    JobStatusResponse,
    PaperExtraction,
    StageTiming,
)
from .evidence_service import verify_evidence_bundle
from .pdf_parser import extract_pdf_bytes
from .persistent_queue import PersistentDeferredQueue
from .quota_guard import CloudQuotaGuard
from .reel_cache import PublicReelCache, build_cache_key
from .reel_compiler import ReelCompilationError, compile_storyboard_to_reel

ARTIFACT_FILENAMES = (
    "research_analysis.json",
    "evidence.json",
    "narration_script.txt",
    "storyboard.json",
    "reel.json",
    "generation_report.json",
)


@dataclass
class JobRecord:
    job_id: str
    paper_id: str
    duration_s: Literal[30, 60]
    provider_name: str = "ollama"
    document_visibility: Literal["private", "approved_public"] = "private"
    use_cache: bool = True
    client_id: str = "local-default"
    defer_on_quota_exhaustion: bool = False
    stage: JobStage = JobStage.QUEUED
    cancel_requested: bool = False
    error_code: str | None = None
    error: str | None = None
    review_status: str | None = None
    cache_hit: bool = False
    ai_requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    stage_timings: list[StageTiming] = field(default_factory=list)
    peak_memory_mb: float | None = None
    artifact_dir: Path | None = None


class PipelineManager:
    """Manages private paper storage, public cache, and sequential generation jobs."""

    def __init__(
        self,
        storage_dir: Path | None = None,
        provider_factory: object | None = None,
    ) -> None:
        self._storage_dir = (storage_dir or settings.storage_dir).resolve()
        self._papers_dir = self._storage_dir / "papers"
        self._jobs_dir = self._storage_dir / "jobs"
        self._cache = PublicReelCache(self._storage_dir / "public_cache")
        self._quota_guard = CloudQuotaGuard(self._storage_dir / "quota_ledger.json")
        self._deferred_queue = PersistentDeferredQueue(self._storage_dir / "deferred_queue.json")
        self._papers_dir.mkdir(parents=True, exist_ok=True)
        self._jobs_dir.mkdir(parents=True, exist_ok=True)
        self._provider_factory = provider_factory
        self._lock = threading.Lock()
        self._generation_lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}
        self._extractions: dict[str, PaperExtraction] = {}

    @property
    def cache(self) -> PublicReelCache:
        return self._cache

    @property
    def quota_guard(self) -> CloudQuotaGuard:
        return self._quota_guard

    @property
    def deferred_queue(self) -> PersistentDeferredQueue:
        return self._deferred_queue

    def save_uploaded_pdf(self, data: bytes, filename: str) -> PaperExtraction:
        extraction = extract_pdf_bytes(data, filename=filename)
        paper_dir = self._papers_dir / extraction.paper_id
        paper_dir.mkdir(parents=True, exist_ok=True)
        (paper_dir / "source.pdf").write_bytes(data)
        (paper_dir / "extraction.json").write_text(
            extraction.model_dump_json(indent=2),
            encoding="utf-8",
        )
        with self._lock:
            self._extractions[extraction.paper_id] = extraction
        return extraction

    def get_extraction(self, paper_id: str) -> PaperExtraction | None:
        with self._lock:
            cached = self._extractions.get(paper_id)
        if cached is not None:
            return cached
        path = self._papers_dir / paper_id / "extraction.json"
        if path.is_file():
            loaded = PaperExtraction.model_validate_json(path.read_text(encoding="utf-8"))
            with self._lock:
                self._extractions[paper_id] = loaded
            return loaded
        return None

    def delete_paper(self, paper_id: str) -> bool:
        with self._lock:
            for job in self._jobs.values():
                if job.paper_id == paper_id and job.stage not in TERMINAL_STAGES:
                    job.cancel_requested = True
            self._extractions.pop(paper_id, None)
        paper_dir = self._papers_dir / paper_id
        if paper_dir.exists():
            shutil.rmtree(paper_dir, ignore_errors=True)
            return True
        return False

    def create_job(
        self,
        *,
        paper_id: str,
        duration_s: Literal[30, 60],
        provider: ModelProvider | None = None,
        provider_name: Literal["ollama", "gemini", "mock"] = "ollama",
        document_visibility: Literal["private", "approved_public"] = "private",
        use_cache: bool = True,
        client_id: str = "local-default",
        defer_on_quota_exhaustion: bool = False,
        run_async: bool = True,
    ) -> JobRecord:
        if self.get_extraction(paper_id) is None:
            raise FileNotFoundError(f"Paper '{paper_id}' not found.")

        resolved_provider = provider or self._build_provider(provider_name)
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        job_dir = self._jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        record = JobRecord(
            job_id=job_id,
            paper_id=paper_id,
            duration_s=duration_s,
            provider_name=resolved_provider.metadata.name,
            document_visibility=document_visibility,
            use_cache=use_cache,
            client_id=client_id,
            defer_on_quota_exhaustion=defer_on_quota_exhaustion,
            stage=JobStage.QUEUED,
            artifact_dir=job_dir,
        )
        with self._lock:
            self._jobs[job_id] = record

        if run_async:
            thread = threading.Thread(
                target=self._run_job_serially,
                args=(record, resolved_provider),
                daemon=True,
            )
            thread.start()
        else:
            self._run_job_serially(record, resolved_provider)
        return record

    def _run_job_serially(self, record: JobRecord, provider: ModelProvider) -> None:
        """Limit local and hosted inference to one job at a time.

        This keeps Ollama within the laptop's memory budget and prevents concurrent
        jobs from unexpectedly consuming a hosted provider's free quota.
        """

        with self._generation_lock:
            self._run_job(record, provider)

    def _build_provider(self, provider_name: str) -> ModelProvider:
        if callable(self._provider_factory):
            return self._provider_factory()
        if provider_name == "gemini":
            return GeminiProvider()
        return OllamaProvider()

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)

    def get_job_status(self, job_id: str) -> JobStatusResponse | None:
        record = self.get_job(job_id)
        if record is None:
            return None
        available: list[str] = []
        if record.artifact_dir and record.artifact_dir.exists():
            available = [
                name for name in ARTIFACT_FILENAMES if (record.artifact_dir / name).is_file()
            ]
        return JobStatusResponse(
            job_id=record.job_id,
            paper_id=record.paper_id,
            duration_s=record.duration_s,
            provider_name=record.provider_name,
            stage=record.stage,
            error_code=record.error_code,
            error=record.error,
            review_status=record.review_status,
            cache_hit=record.cache_hit,
            ai_requests=record.ai_requests,
            input_tokens=record.input_tokens,
            output_tokens=record.output_tokens,
            artifacts_available=available,
            stage_timings=list(record.stage_timings),
            peak_memory_mb=record.peak_memory_mb,
        )

    def cancel_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is None:
                return None
            record.cancel_requested = True
            if record.stage == JobStage.QUEUED:
                record.stage = JobStage.CANCELLED
                record.error = "Cancelled before processing started."
            return record

    def delete_job(self, job_id: str) -> bool:
        with self._lock:
            record = self._jobs.get(job_id)
            if record is not None:
                record.cancel_requested = True
                if record.stage not in TERMINAL_STAGES:
                    record.stage = JobStage.CANCELLED
                self._jobs.pop(job_id, None)
        job_dir = self._jobs_dir / job_id
        if job_dir.exists():
            shutil.rmtree(job_dir, ignore_errors=True)
            return True
        return record is not None

    def read_artifact(self, job_id: str, name: str) -> str | None:
        if name not in ARTIFACT_FILENAMES:
            return None
        record = self.get_job(job_id)
        job_dir = record.artifact_dir if record else (self._jobs_dir / job_id)
        if job_dir is None:
            return None
        target = job_dir / name
        if not target.is_file():
            return None
        return target.read_text(encoding="utf-8")

    def _run_job(self, record: JobRecord, provider: ModelProvider) -> None:
        tracemalloc.start()
        total_start = time.monotonic()
        start_requests = provider.usage.request_count
        start_in_tokens = provider.usage.input_tokens
        start_out_tokens = provider.usage.output_tokens
        warnings: list[str] = []
        extraction: PaperExtraction | None = None
        verified_evidence = None
        review_status: Literal[
            "ai_generated", "machine_validated", "human_reviewed", "verification_failed"
        ] = "ai_generated"

        def is_cancelled() -> bool:
            with self._lock:
                return record.cancel_requested

        def set_stage(stage: JobStage) -> None:
            with self._lock:
                record.stage = stage

        def record_timing(stage: JobStage, started: float) -> None:
            elapsed_ms = int(round((time.monotonic() - started) * 1000))
            with self._lock:
                record.stage_timings.append(StageTiming(stage=stage, duration_ms=elapsed_ms))

        try:
            job_dir = record.artifact_dir
            assert job_dir is not None

            # Stage: Extracting
            t0 = time.monotonic()
            set_stage(JobStage.EXTRACTING)
            if is_cancelled():
                raise ProviderError("cancelled", "Cancelled by user.")
            extraction = self.get_extraction(record.paper_id)
            if extraction is None:
                raise RuntimeError("Uploaded paper extraction missing.")
            warnings.extend(extraction.warnings)
            record_timing(JobStage.EXTRACTING, t0)

            # Check shared public cache (strictly for approved_public only)
            cache_key = build_cache_key(
                extraction,
                duration_s=record.duration_s,
                pipeline_version=settings.pipeline_version,
                model_name=provider.metadata.model,
                storyboard_schema_version=settings.storyboard_schema_version,
                animation_schema_version=settings.animation_schema_version,
                verification_policy_version=settings.verification_policy_version,
            )
            if record.use_cache:
                cached_artifacts = self._cache.get(
                    cache_key, visibility=record.document_visibility
                )
                if cached_artifacts is not None:
                    for fname, content in cached_artifacts.items():
                        if fname in ARTIFACT_FILENAMES and isinstance(content, str):
                            (job_dir / fname).write_text(content, encoding="utf-8")
                    _, peak_bytes = tracemalloc.get_traced_memory()
                    peak_mb = round(peak_bytes / (1024 * 1024), 3)
                    with self._lock:
                        record.cache_hit = True
                        record.peak_memory_mb = peak_mb
                        record.review_status = str(
                            cached_artifacts.get("review_status", "machine_validated")
                        )
                        record.stage = JobStage.COMPLETED
                    return

            if record.provider_name == "gemini" or provider.metadata.is_cloud:
                allowed, quota_code, quota_msg = self._quota_guard.check_admission(
                    record.client_id, estimated_requests=2
                )
                if not allowed:
                    raise ProviderError(
                        quota_code or "quota_exhausted",
                        quota_msg or "Free-tier cloud quota exhausted.",
                    )

            use_combined = provider.supports_native_schema

            if use_combined:
                # Combined Call 1: Analysis + Evidence
                t0 = time.monotonic()
                set_stage(JobStage.ANALYZING)
                analysis, raw_evidence = run_analysis_and_evidence(
                    provider, extraction, cancel_check=is_cancelled
                )
                (job_dir / "research_analysis.json").write_text(
                    analysis.model_dump_json(indent=2), encoding="utf-8"
                )
                record_timing(JobStage.ANALYZING, t0)

                t0 = time.monotonic()
                set_stage(JobStage.VERIFYING_EVIDENCE)
                verified_evidence = verify_evidence_bundle(raw_evidence, extraction)
                (job_dir / "evidence.json").write_text(
                    verified_evidence.model_dump_json(indent=2), encoding="utf-8"
                )
                record_timing(JobStage.VERIFYING_EVIDENCE, t0)

                # Combined Call 2: Script + Storyboard
                t0 = time.monotonic()
                set_stage(JobStage.COMPOSING_STORYBOARD)
                script, storyboard = run_script_and_storyboard(
                    provider,
                    extraction,
                    analysis,
                    verified_evidence,
                    duration_s=record.duration_s,
                    cancel_check=is_cancelled,
                )
                script_text = "\n\n".join(
                    f"[{seg.role.upper()}] ({seg.duration_share:.0%})\n{seg.narration}"
                    for seg in script.segments
                )
                (job_dir / "narration_script.txt").write_text(script_text, encoding="utf-8")
                (job_dir / "storyboard.json").write_text(
                    storyboard.model_dump_json(indent=2), encoding="utf-8"
                )
                record_timing(JobStage.COMPOSING_STORYBOARD, t0)
            else:
                t0 = time.monotonic()
                set_stage(JobStage.ANALYZING)
                analysis = run_research_analyzer(
                    provider, extraction, cancel_check=is_cancelled
                )
                (job_dir / "research_analysis.json").write_text(
                    analysis.model_dump_json(indent=2), encoding="utf-8"
                )
                record_timing(JobStage.ANALYZING, t0)

                t0 = time.monotonic()
                set_stage(JobStage.VERIFYING_EVIDENCE)
                raw_evidence = run_evidence_extractor(
                    provider, extraction, analysis, cancel_check=is_cancelled
                )
                verified_evidence = verify_evidence_bundle(raw_evidence, extraction)
                (job_dir / "evidence.json").write_text(
                    verified_evidence.model_dump_json(indent=2), encoding="utf-8"
                )
                record_timing(JobStage.VERIFYING_EVIDENCE, t0)

                t0 = time.monotonic()
                set_stage(JobStage.WRITING_SCRIPT)
                script = run_script_writer(
                    provider,
                    analysis,
                    verified_evidence,
                    duration_s=record.duration_s,
                    cancel_check=is_cancelled,
                )
                script_text = "\n\n".join(
                    f"[{seg.role.upper()}] ({seg.duration_share:.0%})\n{seg.narration}"
                    for seg in script.segments
                )
                (job_dir / "narration_script.txt").write_text(script_text, encoding="utf-8")
                record_timing(JobStage.WRITING_SCRIPT, t0)

                t0 = time.monotonic()
                set_stage(JobStage.COMPOSING_STORYBOARD)
                storyboard = run_storyboard_director(
                    provider,
                    extraction,
                    analysis,
                    verified_evidence,
                    script,
                    cancel_check=is_cancelled,
                )
                (job_dir / "storyboard.json").write_text(
                    storyboard.model_dump_json(indent=2), encoding="utf-8"
                )
                record_timing(JobStage.COMPOSING_STORYBOARD, t0)

            # Stage: Compiling Animation
            t0 = time.monotonic()
            set_stage(JobStage.COMPILING_ANIMATION)
            if is_cancelled():
                raise ProviderError("cancelled", "Cancelled by user.")
            compiled_reel = compile_storyboard_to_reel(
                storyboard,
                verified_evidence,
                fixture_label="AI Generated Draft",
            )
            record_timing(JobStage.COMPILING_ANIMATION, t0)

            # Stage: Validating / Reviewing
            t0 = time.monotonic()
            set_stage(JobStage.VALIDATING)
            if is_cancelled():
                raise ProviderError("cancelled", "Cancelled by user.")
            verdict = run_reviewer(extraction, verified_evidence, storyboard, compiled_reel)
            if verdict.issues:
                warnings.extend(verdict.issues)
            record_timing(JobStage.VALIDATING, t0)
            if not verdict.approved:
                issue_summary = "; ".join(verdict.issues[:3]) or "No verified evidence remained."
                raise ProviderError(
                    "scientific_verification_failed",
                    f"Generated explanation failed scientific verification: {issue_summary}",
                )
            review_status = "machine_validated"
            compiled_reel["fixture_label"] = "AI Generated · Machine Validated"
            reel_str = json.dumps(compiled_reel, indent=2)
            (job_dir / "reel.json").write_text(reel_str, encoding="utf-8")

            _, peak_bytes = tracemalloc.get_traced_memory()
            peak_mb = round(peak_bytes / (1024 * 1024), 3)
            with self._lock:
                record.peak_memory_mb = peak_mb
                record.review_status = review_status
                record.ai_requests = provider.usage.request_count - start_requests
                record.input_tokens = provider.usage.input_tokens - start_in_tokens
                record.output_tokens = provider.usage.output_tokens - start_out_tokens
                record.stage = JobStage.COMPLETED

            report = GenerationReport(
                job_id=record.job_id,
                paper_id=record.paper_id,
                title=extraction.title,
                duration_s=record.duration_s,
                provider_name=provider.metadata.name,
                model_name=provider.metadata.model,
                status=JobStage.COMPLETED,
                review_status=review_status,
                page_count=extraction.page_count,
                supported_claims_count=len(verdict.supported_claim_ids),
                rejected_claims_count=verified_evidence.rejected_count,
                stage_timings=list(record.stage_timings),
                total_duration_ms=int(round((time.monotonic() - total_start) * 1000)),
                peak_memory_mb=peak_mb,
                ai_requests=record.ai_requests,
                input_tokens=record.input_tokens,
                output_tokens=record.output_tokens,
                cache_hit=False,
                warnings=warnings,
            )
            report_str = report.model_dump_json(indent=2)
            (job_dir / "generation_report.json").write_text(report_str, encoding="utf-8")

            if verdict.approved and record.document_visibility == "approved_public":
                self._cache.put(
                    cache_key,
                    visibility=record.document_visibility,
                    artifacts={
                        "review_status": review_status,
                        "research_analysis.json": (job_dir / "research_analysis.json").read_text(encoding="utf-8"),
                        "evidence.json": (job_dir / "evidence.json").read_text(encoding="utf-8"),
                        "narration_script.txt": script_text,
                        "storyboard.json": (job_dir / "storyboard.json").read_text(encoding="utf-8"),
                        "reel.json": reel_str,
                        "generation_report.json": report_str,
                    },
                )
            if provider.metadata.is_cloud and record.ai_requests > 0:
                self._quota_guard.record_requests(record.client_id, record.ai_requests)

        except ProviderError as exc:
            _, peak_bytes = tracemalloc.get_traced_memory()
            peak_mb = round(peak_bytes / (1024 * 1024), 3)
            used_reqs = provider.usage.request_count - start_requests
            if provider.metadata.is_cloud and used_reqs > 0:
                self._quota_guard.record_requests(record.client_id, used_reqs)
            if exc.code == "quota_exhausted" and used_reqs > 0:
                self._quota_guard.record_429_cooldown()
            cancelled = exc.code == "cancelled" or is_cancelled()
            deferred = (
                not cancelled
                and exc.code in {"quota_exhausted", "client_quota_exceeded"}
                and record.defer_on_quota_exhaustion
            )
            if deferred:
                self._deferred_queue.enqueue(
                    job_id=record.job_id,
                    paper_id=record.paper_id,
                    duration_s=record.duration_s,
                    provider_name=record.provider_name
                    if record.provider_name in {"ollama", "gemini", "mock"}
                    else "gemini",
                    document_visibility=record.document_visibility,
                    cloud_consent=True,
                    reason=exc.message,
                )
            final_stage = (
                JobStage.CANCELLED
                if cancelled
                else (JobStage.WAITING_FOR_QUOTA if deferred else JobStage.FAILED)
            )
            with self._lock:
                record.peak_memory_mb = peak_mb
                record.ai_requests = used_reqs
                record.input_tokens = provider.usage.input_tokens - start_in_tokens
                record.output_tokens = provider.usage.output_tokens - start_out_tokens
                record.stage = final_stage
                record.error_code = exc.code
                record.error = exc.message
            if not deferred:
                self._write_failure_report(
                    record,
                    provider,
                    extraction,
                    verified_evidence,
                    total_start,
                    peak_mb,
                    warnings,
                    exc.code,
                    exc.message,
                )
        except (ReelCompilationError, Exception) as exc:
            _, peak_bytes = tracemalloc.get_traced_memory()
            peak_mb = round(peak_bytes / (1024 * 1024), 3)
            final_stage = JobStage.CANCELLED if is_cancelled() else JobStage.FAILED
            with self._lock:
                record.peak_memory_mb = peak_mb
                record.ai_requests = provider.usage.request_count - start_requests
                record.input_tokens = provider.usage.input_tokens - start_in_tokens
                record.output_tokens = provider.usage.output_tokens - start_out_tokens
                record.stage = final_stage
                record.error_code = "pipeline_error"
                record.error = str(exc)
            self._write_failure_report(
                record,
                provider,
                extraction,
                verified_evidence,
                total_start,
                peak_mb,
                warnings,
                "pipeline_error",
                str(exc),
            )
        finally:
            tracemalloc.stop()

    def _write_failure_report(
        self,
        record: JobRecord,
        provider: ModelProvider,
        extraction: PaperExtraction | None,
        verified_evidence: object | None,
        total_start: float,
        peak_mb: float,
        warnings: list[str],
        error_code: str,
        error: str,
    ) -> None:
        if record.artifact_dir is None or not record.artifact_dir.exists():
            return
        rejected = getattr(verified_evidence, "rejected_count", 0)
        report = GenerationReport(
            job_id=record.job_id,
            paper_id=record.paper_id,
            title=extraction.title if extraction else record.paper_id,
            duration_s=record.duration_s,
            provider_name=provider.metadata.name,
            model_name=provider.metadata.model,
            status=record.stage,
            review_status="verification_failed",
            page_count=extraction.page_count if extraction else 0,
            supported_claims_count=0,
            rejected_claims_count=rejected,
            stage_timings=list(record.stage_timings),
            total_duration_ms=int(round((time.monotonic() - total_start) * 1000)),
            peak_memory_mb=peak_mb,
            ai_requests=record.ai_requests,
            input_tokens=record.input_tokens,
            output_tokens=record.output_tokens,
            cache_hit=False,
            warnings=warnings,
            error_code=error_code,
            error=error[:400],
        )
        (record.artifact_dir / "generation_report.json").write_text(
            report.model_dump_json(indent=2),
            encoding="utf-8",
        )
