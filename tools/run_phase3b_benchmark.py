"""Run the Phase 3B real-paper evaluation against the configured Gemini free-tier model."""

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
        print("ERROR: PAPERSCROLL_GEMINI_API_KEY is not set in backend/.env")
        return 1

    out_root = ROOT / "artifacts" / "phase3b_real" / "gemini"
    out_root.mkdir(parents=True, exist_ok=True)
    manager = PipelineManager(storage_dir=out_root)

    results: list[dict[str, object]] = []
    for slug, filename in PAPERS:
        pdf_path = ROOT / "fixtures" / "papers" / filename
        if not pdf_path.is_file():
            results.append({"paper": slug, "error": f"Missing {pdf_path}"})
            continue

        pdf_bytes = pdf_path.read_bytes()
        extraction = manager.save_uploaded_pdf(pdf_bytes, filename)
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
        report_raw = manager.read_artifact(record.job_id, "generation_report.json")
        report = json.loads(report_raw) if report_raw else {}

        entry = {
            "paper": slug,
            "filename": filename,
            "paper_id": extraction.paper_id,
            "job_id": record.job_id,
            "page_count": extraction.page_count,
            "extracted_chars": sum(p.char_count for p in extraction.pages),
            "stage": status.stage.value if status else record.stage.value,
            "review_status": record.review_status,
            "error_code": record.error_code,
            "error": record.error,
            "cache_hit": record.cache_hit,
            "ai_requests": record.ai_requests,
            "input_tokens": record.input_tokens,
            "output_tokens": record.output_tokens,
            "total_duration_ms": report.get("total_duration_ms"),
            "stage_timings": report.get("stage_timings"),
            "supported_claims_count": report.get("supported_claims_count"),
            "rejected_claims_count": report.get("rejected_claims_count"),
            "artifacts_available": status.artifacts_available if status else [],
        }
        results.append(entry)
        print(json.dumps(entry, indent=2), flush=True)
        # Small pause between papers to stay comfortably within free-tier RPM
        time.sleep(4)

    # Test cache hit on first completed paper
    completed = [r for r in results if r.get("stage") == "completed"]
    cache_check = None
    if completed:
        first = completed[0]
        cached_job = manager.create_job(
            paper_id=str(first["paper_id"]),
            duration_s=30,
            provider=GeminiProvider(),
            provider_name="gemini",
            document_visibility="approved_public",
            use_cache=True,
            run_async=False,
        )
        cache_check = {
            "paper": first["paper"],
            "job_id": cached_job.job_id,
            "stage": cached_job.stage.value,
            "cache_hit": cached_job.cache_hit,
            "ai_requests": cached_job.ai_requests,
        }
        print("CACHE_CHECK:", json.dumps(cache_check), flush=True)

    summary_path = ROOT / "artifacts" / "phase3b_real" / "BENCHMARK_SUMMARY.json"
    summary_path.write_text(
        json.dumps(
            {
                "model": settings.gemini_model,
                "results": results,
                "cache_check": cache_check,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
