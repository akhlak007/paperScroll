"""Run the hardened Phase 4A benchmark without resetting the Phase 3B quota ledger."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.providers.gemini_provider import GeminiProvider  # noqa: E402
from app.services.generation_pipeline import PipelineManager  # noqa: E402

PAPERS = (
    ("attention", "attention_is_all_you_need_1706.03762.pdf"),
    ("lora", "lora_2106.09685.pdf"),
    ("flashattention", "flashattention_2205.14135.pdf"),
)


def main() -> int:
    if not settings.gemini_api_key:
        print("ERROR: backend Gemini key is not configured")
        return 1

    # Reuse the existing ledger and cache directory. Cache identity 4a.1/storyboard.2/
    # scientific.2 makes stale Phase 3B entries ineligible without deleting them.
    storage = ROOT / "artifacts" / "phase3b_real" / "gemini"
    output = ROOT / "artifacts" / "phase4a_quality"
    output.mkdir(parents=True, exist_ok=True)
    manager = PipelineManager(storage_dir=storage)

    results: list[dict[str, object]] = []
    for slug, filename in PAPERS:
        pdf_path = ROOT / "fixtures" / "papers" / filename
        extraction = manager.save_uploaded_pdf(pdf_path.read_bytes(), filename)
        provider = GeminiProvider()
        record = manager.create_job(
            paper_id=extraction.paper_id,
            duration_s=30,
            provider=provider,
            provider_name="gemini",
            document_visibility="approved_public",
            use_cache=True,
            run_async=False,
        )
        status = manager.get_job_status(record.job_id)
        result = {
            "paper": slug,
            "filename": filename,
            "paper_id": extraction.paper_id,
            "job_id": record.job_id,
            "stage": status.stage.value if status else record.stage.value,
            "review_status": record.review_status,
            "error_code": record.error_code,
            "error": record.error,
            "cache_hit": record.cache_hit,
            "ai_requests": record.ai_requests,
            "input_tokens": record.input_tokens,
            "output_tokens": record.output_tokens,
            "artifacts_available": status.artifacts_available if status else [],
        }
        results.append(result)
        print(json.dumps(result, indent=2), flush=True)
        if record.error_code in {"quota_exhausted", "client_quota_exceeded"}:
            break
        time.sleep(4)

    summary = {
        "model": settings.gemini_model,
        "pipeline_version": settings.pipeline_version,
        "storyboard_schema_version": settings.storyboard_schema_version,
        "animation_schema_version": settings.animation_schema_version,
        "verification_policy_version": settings.verification_policy_version,
        "results": results,
    }
    (output / "BENCHMARK_SUMMARY.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return 0 if len(results) == 3 and all(r["stage"] == "completed" for r in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
