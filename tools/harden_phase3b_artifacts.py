"""Reuse safe Phase 3B analysis/evidence and regenerate only hardened storyboards.

This tool deliberately shares the existing cloud quota ledger. It sends only the
same approved-public structured analysis and verified evidence used by Phase 3B.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.agents.combined_agents import run_script_and_storyboard  # noqa: E402
from app.agents.reviewer_agent import run_reviewer  # noqa: E402
from app.config import settings  # noqa: E402
from app.providers.base import ProviderError  # noqa: E402
from app.providers.gemini_provider import GeminiProvider  # noqa: E402
from app.schemas.pipeline import EvidenceBundle, ResearchAnalysis  # noqa: E402
from app.services.evidence_service import verify_evidence_bundle  # noqa: E402
from app.services.pdf_parser import extract_pdf_bytes  # noqa: E402
from app.services.quota_guard import CloudQuotaGuard  # noqa: E402
from app.services.reel_cache import PublicReelCache, build_cache_key  # noqa: E402
from app.services.reel_compiler import compile_storyboard_to_reel  # noqa: E402

SOURCES = (
    ("attention", "attention_is_all_you_need_1706.03762.pdf", "job-d040b17110a0"),
    ("lora", "lora_2106.09685.pdf", "job-a24a6583b1ae"),
    ("flashattention", "flashattention_2205.14135.pdf", "job-3fb33f339c3e"),
)


def main() -> int:
    storage = ROOT / "artifacts" / "phase3b_real" / "gemini"
    output = ROOT / "artifacts" / "phase4a_quality"
    output.mkdir(parents=True, exist_ok=True)
    guard = CloudQuotaGuard(storage / "quota_ledger.json")
    cache = PublicReelCache(storage / "public_cache")
    results: list[dict[str, object]] = []

    for slug, filename, source_job in SOURCES:
        started = time.monotonic()
        source_dir = storage / "jobs" / source_job
        target_dir = output / slug
        target_dir.mkdir(parents=True, exist_ok=True)
        extraction = extract_pdf_bytes(
            (ROOT / "fixtures" / "papers" / filename).read_bytes(), filename=filename
        )
        analysis = ResearchAnalysis.model_validate_json(
            (source_dir / "research_analysis.json").read_text(encoding="utf-8")
        )
        prior_evidence = EvidenceBundle.model_validate_json(
            (source_dir / "evidence.json").read_text(encoding="utf-8")
        )
        evidence = verify_evidence_bundle(prior_evidence, extraction)
        (target_dir / "research_analysis.json").write_text(
            analysis.model_dump_json(indent=2), encoding="utf-8"
        )
        (target_dir / "evidence.json").write_text(
            evidence.model_dump_json(indent=2), encoding="utf-8"
        )

        allowed, code, message = guard.check_admission(
            "local-default", estimated_requests=2
        )
        if not allowed:
            results.append(
                {
                    "paper": slug,
                    "status": "verification_failed",
                    "error_code": code,
                    "error": message,
                    "ai_requests": 0,
                }
            )
            break

        provider = GeminiProvider()
        result: dict[str, object] = {"paper": slug}
        try:
            script, storyboard = run_script_and_storyboard(
                provider,
                extraction,
                analysis,
                evidence,
                duration_s=30,
            )
            script_text = "\n\n".join(
                f"[{segment.role.upper()}] ({segment.duration_share:.0%})\n{segment.narration}"
                for segment in script.segments
            )
            (target_dir / "narration_script.txt").write_text(
                script_text, encoding="utf-8"
            )
            (target_dir / "storyboard.json").write_text(
                storyboard.model_dump_json(indent=2), encoding="utf-8"
            )
            reel = compile_storyboard_to_reel(
                storyboard, evidence, fixture_label="AI Generated · Machine Validated"
            )
            verdict = run_reviewer(extraction, evidence, storyboard, reel)
            if not verdict.approved:
                raise ProviderError(
                    "scientific_verification_failed",
                    "; ".join(verdict.issues[:6]) or "Scientific verification failed.",
                )
            reel_text = json.dumps(reel, indent=2)
            (target_dir / "reel.json").write_text(reel_text, encoding="utf-8")
            cache_key = build_cache_key(
                extraction,
                duration_s=30,
                pipeline_version=settings.pipeline_version,
                model_name=provider.metadata.model,
                storyboard_schema_version=settings.storyboard_schema_version,
                animation_schema_version=settings.animation_schema_version,
                verification_policy_version=settings.verification_policy_version,
            )
            cache.put(
                cache_key,
                visibility="approved_public",
                artifacts={
                    "review_status": "machine_validated",
                    "research_analysis.json": analysis.model_dump_json(indent=2),
                    "evidence.json": evidence.model_dump_json(indent=2),
                    "narration_script.txt": script_text,
                    "storyboard.json": storyboard.model_dump_json(indent=2),
                    "reel.json": reel_text,
                    "generation_report.json": json.dumps(
                        {
                            "review_status": "machine_validated",
                            "source": "phase3b_analysis_evidence_reuse",
                        },
                        indent=2,
                    ),
                },
            )
            result.update(
                status="machine_validated",
                supported_claims=len(verdict.supported_claim_ids),
                rejected_claims=evidence.rejected_count,
                scene_count=len(storyboard.scenes),
                cache_key=cache_key.digest(),
            )
        except ProviderError as exc:
            result.update(status="verification_failed", error_code=exc.code, error=exc.message)
            if exc.code == "quota_exhausted":
                guard.record_429_cooldown()
        finally:
            if provider.usage.request_count:
                guard.record_requests("local-default", provider.usage.request_count)
            result.update(
                ai_requests=provider.usage.request_count,
                input_tokens=provider.usage.input_tokens,
                output_tokens=provider.usage.output_tokens,
                duration_ms=int(round((time.monotonic() - started) * 1000)),
            )
        results.append(result)
        print(json.dumps(result, indent=2), flush=True)
        if result.get("status") != "machine_validated":
            break
        time.sleep(4)

    summary = {
        "model": settings.gemini_model,
        "pipeline_version": settings.pipeline_version,
        "storyboard_schema_version": settings.storyboard_schema_version,
        "animation_schema_version": settings.animation_schema_version,
        "verification_policy_version": settings.verification_policy_version,
        "reused_phase3b_analysis_and_evidence": True,
        "results": results,
    }
    (output / "HARDENING_SUMMARY.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return 0 if len(results) == 3 and all(r["status"] == "machine_validated" for r in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
