"""Tests for FastAPI endpoints, job lifecycle, cancellation, artifacts, and deletion."""

from __future__ import annotations

import json
import time

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.providers.base import MockModelProvider
from app.providers.ollama_provider import OllamaProvider
from app.services.generation_pipeline import PipelineManager
from tests.pdf_helpers import build_minimal_pdf


def _build_mock_provider(extraction) -> MockModelProvider:
    pid = extraction.paper_id
    return MockModelProvider(
        {
            "scientific research analyzer": json.dumps(
                {
                    "title": "TinyAttn",
                    "main_question": "How can attention scale to long contexts?",
                    "motivation": "Dense attention uses quadratic memory.",
                    "existing_limitation": "Full attention overflows memory.",
                    "proposed_method": "Block-local attention over 64-token blocks.",
                    "core_mechanism": "Partition tokens into blocks and compute local weights.",
                    "key_contribution": "42% memory reduction.",
                    "main_result": "42% less memory on 2048 tokens.",
                    "limitations": "Evaluated only up to 2048 tokens.",
                    "domain_category": "transformer_attention",
                }
            ),
            "scientific evidence extractor": json.dumps(
                {
                    "claims": [
                        {
                            "id": "c1",
                            "text": "TinyAttn reduces memory by 42% on 2048-token sequences.",
                            "page": 1,
                            "section": "Abstract",
                            "quote": "reducing memory by 42% on 2048-token sequences",
                            "status": "verified",
                            "confidence": 0.95,
                    },
                    {
                        "id": "c2",
                        "text": "TinyAttn splits tokens into 64-token blocks.",
                        "page": 2,
                        "section": "Method",
                        "quote": "TinyAttn splits tokens into 64-token blocks",
                        "status": "verified",
                        "confidence": 0.95,
                    },
                    ],
                    "rejected_count": 0,
                }
            ),
            "scientific script writer": json.dumps(
                {
                    "target_duration_s": 30,
                    "total_words": 52,
                    "segments": [
                        {
                            "role": "hook",
                            "narration": "Long context models often hit memory walls.",
                            "claim_ids": ["c1"],
                            "duration_share": 0.25,
                        },
                        {
                            "role": "solution",
                            "narration": "TinyAttn splits tokens into 64-token blocks.",
                            "claim_ids": ["c2"],
                            "duration_share": 0.25,
                        },
                        {
                            "role": "result",
                            "narration": "This cuts memory by 42% on 2048 tokens.",
                            "claim_ids": ["c2"],
                            "duration_share": 0.25,
                        },
                        {
                            "role": "limitation",
                            "narration": "Tests remain limited to 2048-token runs.",
                            "claim_ids": ["c1"],
                            "duration_share": 0.25,
                        },
                    ],
                }
            ),
            "storyboard director": json.dumps(
                {
                    "paper_id": pid,
                    "title": "TinyAttn",
                    "subtitle": "Transformer Attention · 2 pages",
                    "duration_ms": 30000,
                    "scenes": [
                        {
                            "id": "s1",
                            "purpose": "hook",
                            "title": "Memory Wall",
                            "narration": "Long context models often hit memory walls.",
                            "caption": "Long contexts hit memory walls.",
                            "component": "transformerAttention",
                            "component_params": {
                                "tokens": ["T1", "T2", "T3", "T4"],
                                "labels": ["Query", "Key", "Value"],
                            },
                            "accent_color": "#16A89E",
                            "transition": "fade",
                            "motion_focus": "zoom_in",
                            "claim_ids": ["c1"],
                            "is_illustrative": False,
                            "duration_share": 0.25,
                        },
                        {
                            "id": "s2",
                            "purpose": "mechanism",
                            "title": "64-Token Blocks",
                            "narration": "TinyAttn splits tokens into 64-token blocks.",
                            "caption": "Tokens split into 64-token blocks.",
                            "component": "algorithmSteps",
                            "component_params": {"labels": ["Split", "64-Block", "Attend", "Merge"]},
                            "accent_color": "#087F78",
                            "transition": "slideUp",
                            "motion_focus": "pan_right",
                            "claim_ids": ["c2"],
                            "is_illustrative": False,
                            "duration_share": 0.25,
                        },
                        {
                            "id": "s3",
                            "purpose": "result",
                            "title": "42% Less Memory",
                            "narration": "This cuts memory by 42% on 2048 tokens.",
                            "caption": "42% lower memory on 2048 tokens.",
                            "component": "barChart",
                            "component_params": {
                                "values": [1.0, 0.58],
                                "labels": ["Dense", "TinyAttn"],
                                "value_labels": ["baseline", "42% less"],
                            },
                            "accent_color": "#16A89E",
                            "transition": "fade",
                            "motion_focus": "highlight",
                            "claim_ids": ["c1"],
                            "is_illustrative": True,
                            "duration_share": 0.25,
                        },
                        {
                            "id": "s4",
                            "purpose": "limitation",
                            "title": "Tested Context",
                            "narration": "Tests remain limited to 2048-token runs.",
                            "caption": "Evidence covers 2048-token sequences.",
                            "component": "algorithmSteps",
                            "component_params": {
                                "labels": ["Test", "Measure", "Bound scope"],
                            },
                            "accent_color": "#F59E0B",
                            "transition": "fade",
                            "motion_focus": "highlight",
                            "claim_ids": ["c1"],
                            "is_illustrative": True,
                            "duration_share": 0.25,
                        },
                    ],
                }
            ),
        }
    )


def test_full_api_upload_generate_artifacts_and_delete(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("PAPERSCROLL_GEMINI_API_KEY", raising=False)
    manager = PipelineManager(storage_dir=tmp_path)
    app = create_app(pipeline=manager)
    app.state.mock_provider_factory = _build_mock_provider
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["local_only"] is True

    pdf_bytes = build_minimal_pdf(
        [
            "TinyAttn: Block Attention\nAbstract\nWe introduce TinyAttn, reducing memory by 42% on 2048-token sequences.",
            "Method\nTinyAttn splits tokens into 64-token blocks.",
        ]
    )
    upload = client.post(
        "/v1/papers/upload",
        files={"file": ("tinyattn.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 200
    paper_id = upload.json()["paper_id"]

    job_resp = client.post(
        "/v1/jobs",
        json={"paper_id": paper_id, "duration_s": 30, "use_mock_provider": True},
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["job_id"]

    status_data = None
    for _ in range(40):
        poll = client.get(f"/v1/jobs/{job_id}")
        assert poll.status_code == 200
        status_data = poll.json()
        if status_data["stage"] in {"completed", "failed", "cancelled"}:
            break
        time.sleep(0.05)

    assert status_data is not None
    assert status_data["stage"] == "completed"
    assert status_data["review_status"] == "machine_validated"
    assert set(status_data["artifacts_available"]) == {
        "research_analysis.json",
        "evidence.json",
        "narration_script.txt",
        "storyboard.json",
        "reel.json",
        "generation_report.json",
    }

    reel = client.get(f"/v1/jobs/{job_id}/reel")
    assert reel.status_code == 200
    assert reel.json()["paper_id"] == paper_id

    # Delete temporary job and paper
    assert client.delete(f"/v1/jobs/{job_id}").status_code == 200
    assert client.get(f"/v1/jobs/{job_id}").status_code == 404
    assert client.delete(f"/v1/papers/{paper_id}").status_code == 200


def test_job_cancellation(tmp_path) -> None:
    manager = PipelineManager(storage_dir=tmp_path)
    pdf_bytes = build_minimal_pdf(["Abstract\nSimple paper text for cancellation testing " * 6])
    ext = manager.save_uploaded_pdf(pdf_bytes, "cancel.pdf")

    class SlowCancelProvider(MockModelProvider):
        def generate_raw(self, *, system_prompt, user_prompt, max_tokens=900, cancel_check=None):
            for _ in range(20):
                if cancel_check and cancel_check():
                    raise RuntimeError("cancelled")
                time.sleep(0.02)
            return "{}"

    record = manager.create_job(
        paper_id=ext.paper_id,
        duration_s=30,
        provider=SlowCancelProvider(),
        run_async=True,
    )
    manager.cancel_job(record.job_id)
    for _ in range(40):
        status = manager.get_job_status(record.job_id)
        if status and status.stage.value == "cancelled":
            break
        time.sleep(0.03)
    assert manager.get_job_status(record.job_id).stage.value == "cancelled"


def test_ollama_provider_rejects_nonlocal_endpoints() -> None:
    with pytest.raises(ValueError, match="local HTTP endpoint"):
        OllamaProvider(base_url="https://example.com", model="qwen3:0.6b")
