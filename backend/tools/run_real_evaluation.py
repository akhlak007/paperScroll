"""Run one bounded, local-only real-paper evaluation through PaperScroll."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.providers.ollama_provider import OllamaProvider
from app.services.generation_pipeline import PipelineManager


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--storage", type=Path, required=True)
    parser.add_argument("--model", default="qwen3:0.6b")
    parser.add_argument("--num-ctx", type=int, default=1024)
    parser.add_argument("--timeout", type=float, default=90.0)
    args = parser.parse_args()

    manager = PipelineManager(storage_dir=args.storage)
    extraction = manager.save_uploaded_pdf(args.pdf.read_bytes(), args.pdf.name)
    provider = OllamaProvider(
        model=args.model,
        num_ctx=args.num_ctx,
        timeout_s=args.timeout,
    )
    job = manager.create_job(
        paper_id=extraction.paper_id,
        duration_s=30,
        provider=provider,
        run_async=False,
    )
    status = manager.get_job_status(job.job_id)
    assert status is not None
    print(
        json.dumps(
            {
                "paper": args.pdf.name,
                "paper_id": extraction.paper_id,
                "title": extraction.title,
                "pages": extraction.page_count,
                "text_chars": sum(page.char_count for page in extraction.pages),
                "model": args.model,
                "num_ctx": args.num_ctx,
                "job_id": job.job_id,
                "stage": status.stage.value,
                "error": status.error,
                "artifacts": status.artifacts_available,
                "stage_timings": [
                    timing.model_dump() for timing in status.stage_timings
                ],
                "python_peak_memory_mb": status.peak_memory_mb,
                "artifact_dir": str(job.artifact_dir),
            },
            indent=2,
            default=str,
        )
    )
    return 0 if status.stage.value == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
