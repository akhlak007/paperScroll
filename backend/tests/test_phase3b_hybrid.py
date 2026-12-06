"""Phase 3B tests: hybrid providers, native schema, 429 quota, consent, privacy, and caching."""

from __future__ import annotations

import json
import time

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import create_app
from app.services import generation_pipeline
from app.providers.base import MockModelProvider, ProviderError
from app.providers.gemini_provider import GeminiProvider, to_gemini_response_schema
from app.providers.groq_provider import GroqProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.workers_ai_provider import WorkersAIProvider
from app.schemas.pipeline import ResearchAnalysis, ReviewVerdict
from app.services.context_retriever import build_evidence_context
from app.services.generation_pipeline import PipelineManager
from app.services.pdf_parser import extract_pdf_bytes
from app.services.reel_cache import PublicReelCache, build_cache_key
from tests.pdf_helpers import build_minimal_pdf


def test_gemini_provider_missing_key_and_429_quota_handling() -> None:
    missing = GeminiProvider(api_key="")
    with pytest.raises(ProviderError) as exc_missing:
        missing.generate_raw(system_prompt="s", user_prompt="u")
    assert exc_missing.value.code == "missing_api_key"

    def _429_handler(request: httpx.Request) -> httpx.Response:
        assert "x-goog-api-key" in request.headers
        assert "secret-test-key" not in str(request.url)
        return httpx.Response(429, json={"error": {"message": "Quota exceeded"}})

    quota_provider = GeminiProvider(
        api_key="secret-test-key",
        transport=httpx.MockTransport(_429_handler),
    )
    with pytest.raises(ProviderError) as exc_429:
        quota_provider.generate_raw(system_prompt="s", user_prompt="u")
    assert exc_429.value.code == "quota_exhausted"
    assert "secret-test-key" not in exc_429.value.message
    assert "No paid fallback" in exc_429.value.message
    assert quota_provider.usage.request_count == 1

    billing_provider = GeminiProvider(
        api_key="secret-test-key",
        transport=httpx.MockTransport(lambda _: httpx.Response(402)),
    )
    with pytest.raises(ProviderError) as exc_402:
        billing_provider.generate_raw(system_prompt="s", user_prompt="u")
    assert exc_402.value.code == "billing_required"
    assert "will not enable billing" in exc_402.value.message


def test_gemini_native_schema_conversion_and_mocked_response() -> None:
    schema = to_gemini_response_schema(ResearchAnalysis.model_json_schema())
    assert schema["type"] == "OBJECT"
    assert "main_question" in schema["properties"]
    assert "domain_category" in schema["properties"]

    payload_json = json.dumps(
        {
            "title": "LoRA",
            "main_question": "How to fine-tune LLMs with fewer trainable parameters?",
            "motivation": "Full fine-tuning is memory-intensive.",
            "existing_limitation": "Adapters add inference latency.",
            "proposed_method": "Low-rank decomposition of weight updates.",
            "core_mechanism": "Freeze W0 and train A*B with rank r.",
            "key_contribution": "Reduces trainable parameters by 10000x.",
            "main_result": "Matches full fine-tuning on GPT-3 175B.",
            "limitations": "Evaluated mainly on language tasks.",
            "domain_category": "matrix_transform" if False else "neural_network",
        }
    )

    def _ok_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        assert "responseSchema" in body["generationConfig"]
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": payload_json}]}}],
                "usageMetadata": {"promptTokenCount": 320, "candidatesTokenCount": 95},
            },
        )

    provider = GeminiProvider(
        api_key="test-key",
        transport=httpx.MockTransport(_ok_handler),
    )
    result = provider.generate_structured(
        system_prompt="Analyze",
        user_prompt="Paper",
        schema_model=ResearchAnalysis,
    )
    assert result.title == "LoRA"
    assert provider.usage.request_count == 1
    assert provider.usage.input_tokens == 320
    assert provider.usage.output_tokens == 95

    with pytest.raises(ValidationError):
        ResearchAnalysis.model_validate({**json.loads(payload_json), "unexpected": "blocked"})


def test_secondary_provider_stubs_disabled_by_default() -> None:
    for provider in (GroqProvider(), WorkersAIProvider()):
        with pytest.raises(ProviderError) as exc:
            provider.generate_raw(system_prompt="s", user_prompt="u")
        assert exc.value.code == "provider_not_enabled"

    local = OllamaProvider()
    assert local.usage.request_count == 0


def test_evidence_aware_context_retriever_preserves_sections_and_pages() -> None:
    pdf = build_minimal_pdf(
        [
            "FlashAttention: IO-Aware Exact Attention\nAbstract\nWe propose FlashAttention, which achieves 3x speedup on GPT-2.\n1. Introduction\nStandard attention is memory-bound on HBM.",
            "2. Method\nTiling keeps attention matrices in fast on-chip SRAM instead of HBM.",
            "3. Experiments\nOn BERT-large FlashAttention is 15% faster.\n4. Limitations\nRequires custom CUDA kernels.",
        ]
    )
    ext = extract_pdf_bytes(pdf, filename="flash.pdf")
    context = build_evidence_context(ext, max_chars=8000)
    assert "Proposed Method" in context
    assert "Experimental Findings" in context
    assert "Limitations" in context
    assert "[PAGE 2]" in context
    assert "SRAM" in context

    late_text = "Background filler. " * 100 + "Limitation: the kernel requires special hardware."
    late_pdf = build_minimal_pdf(["Abstract\nShort abstract.", late_text])
    late_ext = extract_pdf_bytes(late_pdf, filename="late.pdf")
    late_context = build_evidence_context(late_ext, max_chars=8000)
    assert "[PAGE 2]" in late_context
    assert "requires special hardware" in late_context


def test_consent_and_private_document_enforcement_on_api(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("PAPERSCROLL_GEMINI_API_KEY", raising=False)
    manager = PipelineManager(storage_dir=tmp_path)
    app = create_app(pipeline=manager)
    client = TestClient(app)

    pdf = build_minimal_pdf(["Abstract\nPrivate manuscript on novel attention " * 6])
    up = client.post(
        "/v1/papers/upload",
        files={"file": ("private.pdf", pdf, "application/pdf")},
    )
    paper_id = up.json()["paper_id"]

    no_consent = client.post(
        "/v1/jobs",
        json={
            "paper_id": paper_id,
            "duration_s": 30,
            "provider": "gemini",
            "cloud_consent": False,
            "document_visibility": "approved_public",
        },
    )
    assert no_consent.status_code == 400
    assert no_consent.json()["detail"]["code"] == "consent_required"

    private_blocked = client.post(
        "/v1/jobs",
        json={
            "paper_id": paper_id,
            "duration_s": 30,
            "provider": "gemini",
            "cloud_consent": True,
            "document_visibility": "private",
        },
    )
    assert private_blocked.status_code == 400
    assert private_blocked.json()["detail"]["code"] == "private_document_blocked"

    missing_key = client.post(
        "/v1/jobs",
        json={
            "paper_id": paper_id,
            "duration_s": 30,
            "provider": "gemini",
            "cloud_consent": True,
            "document_visibility": "approved_public",
        },
    )
    assert missing_key.status_code == 503
    assert missing_key.json()["detail"]["code"] == "missing_api_key"


def test_public_cache_isolation_and_combined_2_call_pipeline(tmp_path, monkeypatch) -> None:
    pdf = build_minimal_pdf(
        [
            "arXiv:2106.09685v2\nLoRA: Low-Rank Adaptation\nAbstract\nLoRA freezes pretrained weights and injects trainable rank matrices, reducing trainable parameters by 10000x.",
            "Method\nWe represent weight update delta W = B * A with rank r=4. The rank r is fixed before training, so rank selection remains a limitation.",
        ]
    )
    ext = extract_pdf_bytes(pdf, filename="lora.pdf")

    cache = PublicReelCache(tmp_path / "cache")
    key_30 = build_cache_key(
        ext, duration_s=30, pipeline_version="3b.1", model_name="gemini-3.8-flash"
    )
    key_60 = build_cache_key(
        ext, duration_s=60, pipeline_version="3b.1", model_name="gemini-3.8-flash"
    )
    assert key_30.digest() != key_60.digest()
    assert cache.put(key_30, visibility="private", artifacts={"reel.json": "{}"}) is False
    assert cache.get(key_30, visibility="private") is None
    corrupt_path = tmp_path / "cache" / f"{key_30.digest()}.json"
    corrupt_path.write_text("not-json", encoding="utf-8")
    assert cache.get(key_30, visibility="approved_public") is None

    # Test 2-call native-schema combined pipeline + public cache hit
    manager = PipelineManager(storage_dir=tmp_path)
    stored = manager.save_uploaded_pdf(pdf, "lora.pdf")
    pid = stored.paper_id

    combined_provider = MockModelProvider(
        {
            "research analyzer and evidence extractor": json.dumps(
                {
                    "analysis": {
                        "title": "LoRA: Low-Rank Adaptation",
                        "main_question": "How to adapt LLMs efficiently?",
                        "motivation": "Full fine-tuning is costly.",
                        "existing_limitation": "Adapters add latency.",
                        "proposed_method": "Low-rank decomposition delta W = B * A.",
                        "core_mechanism": "Freeze base weights and train rank-r matrices.",
                        "key_contribution": "10000x fewer trainable parameters.",
                        "main_result": "Matches full fine-tuning quality.",
                        "limitations": "Fixed rank hyperparameter.",
                        "domain_category": "neural_network",
                    },
                    "evidence": {
                        "claims": [
                            {
                                "id": "c1",
                                "text": "LoRA reduces trainable parameters by 10000x.",
                                "page": 1,
                                "section": "Abstract",
                                "quote": "reducing trainable parameters by 10000x",
                                "status": "verified",
                                "confidence": 0.95,
                                },
                                {
                                    "id": "c2",
                                    "text": "The rank r is fixed before training, so rank selection remains a limitation.",
                                    "page": 2,
                                    "section": "Method",
                                    "quote": "The rank r is fixed before training, so rank selection remains a limitation.",
                                    "status": "verified",
                                    "confidence": 0.95,
                                },
                        ],
                        "rejected_count": 0,
                    },
                }
            ),
            "script writer and animation storyboard director": json.dumps(
                {
                    "script": {
                        "target_duration_s": 30,
                        "total_words": 48,
                        "segments": [
                            {
                                "role": "hook",
                                "narration": "LoRA reduces the trainable-parameter burden of full fine-tuning.",
                                "claim_ids": ["c1"],
                                    "duration_share": 0.25,
                            },
                            {
                                "role": "mechanism",
                                "narration": "LoRA freezes base weights and trains low-rank matrices.",
                                "claim_ids": ["c1"],
                                    "duration_share": 0.25,
                            },
                            {
                                "role": "result",
                                "narration": "It cuts trainable parameters by 10000x.",
                                "claim_ids": ["c1"],
                                "duration_share": 0.25,
                            },
                            {
                                "role": "limitation",
                                "narration": "The rank is fixed before training, so selecting it remains a limitation.",
                                "claim_ids": ["c2"],
                                "duration_share": 0.25,
                            },
                        ],
                    },
                    "storyboard": {
                        "paper_id": pid,
                        "title": "LoRA Explained",
                        "subtitle": "Low-Rank Adaptation · 2 pages",
                        "duration_ms": 30000,
                        "scenes": [
                            {
                                "id": "s1",
                                "purpose": "hook",
                                "title": "Parameter Bottleneck",
                                "narration": "Fine-tuning huge models costs massive memory.",
                                "caption": "LoRA reduces trainable parameters.",
                                "component": "neuralNetwork",
                                "component_params": {
                                    "layers": [4, 6, 4],
                                    "labels": ["Input", "Frozen", "Output"],
                                },
                                "accent_color": "#16A89E",
                                "transition": "fade",
                                "motion_focus": "zoom_in",
                                "claim_ids": ["c1"],
                                "is_illustrative": True,
                                "duration_share": 0.25,
                            },
                            {
                                "id": "s2",
                                "purpose": "mechanism",
                                "title": "Low-Rank Update",
                                "narration": "LoRA freezes base weights and trains low-rank matrices.",
                                "caption": "Freeze W0, train low-rank A and B.",
                                "component": "matrixTransform",
                                "component_params": {
                                    "rotation_degrees": 24,
                                    "scale": 1.2,
                                    "labels": ["Frozen W", "Low-rank ΔW"],
                                },
                                "accent_color": "#087F78",
                                "transition": "slideUp",
                                "motion_focus": "pan_right",
                                "claim_ids": ["c1"],
                                "is_illustrative": False,
                                "duration_share": 0.25,
                            },
                            {
                                "id": "s3",
                                "purpose": "result",
                                "title": "10000x Fewer Params",
                                "narration": "It cuts trainable parameters by 10000x.",
                                "caption": "10000x fewer trainable parameters.",
                                "component": "barChart",
                                "component_params": {
                                    "values": [1.0, 0.12],
                                    "labels": ["Full", "LoRA"],
                                    "value_labels": ["baseline", "10000x fewer"],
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
                                "title": "Rank Selection",
                                "narration": "The rank is fixed before training, so selecting it remains a limitation.",
                                "caption": "Rank selection remains a limitation.",
                                "component": "algorithmSteps",
                                "component_params": {
                                    "labels": ["Choose rank", "Train adapters", "Evaluate"],
                                },
                                "accent_color": "#F59E0B",
                                "transition": "fade",
                                "motion_focus": "highlight",
                                "claim_ids": ["c2"],
                                "is_illustrative": True,
                                "duration_share": 0.25,
                            },
                        ],
                    },
                }
            ),
        },
        native_schema=True,
    )

    job1 = manager.create_job(
        paper_id=pid,
        duration_s=30,
        provider=combined_provider,
        document_visibility="approved_public",
        run_async=False,
    )
    assert job1.stage.value == "completed"
    assert job1.ai_requests == 2
    assert job1.cache_hit is False

    # Second run on same approved_public paper hits cache with 0 AI calls
    job2 = manager.create_job(
        paper_id=pid,
        duration_s=30,
        provider=combined_provider,
        document_visibility="approved_public",
        run_async=False,
    )
    assert job2.stage.value == "completed"
    assert job2.cache_hit is True
    assert job2.ai_requests == 0
    assert len(combined_provider.calls) == 2

    # Private run must NOT hit the public cache
    job3 = manager.create_job(
        paper_id=pid,
        duration_s=30,
        provider=combined_provider,
        document_visibility="private",
        run_async=False,
    )
    assert job3.cache_hit is False
    assert job3.ai_requests == 2

    # A deterministic reviewer rejection is a terminal scientific failure, not a playable draft.
    monkeypatch.setattr(
        generation_pipeline,
        "run_reviewer",
        lambda *_: ReviewVerdict(
            approved=False,
            issues=["Unsupported scientific claim."],
            supported_claim_ids=[],
            rejected_claim_ids=["c1"],
            notes="Rejected.",
        ),
    )
    job4 = manager.create_job(
        paper_id=pid,
        duration_s=30,
        provider=combined_provider,
        document_visibility="private",
        use_cache=False,
        run_async=False,
    )
    assert job4.stage.value == "failed"
    assert job4.error_code == "scientific_verification_failed"
    assert manager.read_artifact(job4.job_id, "reel.json") is None


def test_quota_guard_per_client_and_deferred_queue_and_duplicate_detection(tmp_path) -> None:
    from app.services.persistent_queue import PersistentDeferredQueue
    from app.services.quota_guard import CloudQuotaGuard

    # 1. Daily and per-client quota guard + 429 cooldown
    guard = CloudQuotaGuard(
        tmp_path / "quota.json",
        daily_request_limit=5,
        per_client_daily_limit=3,
        cooldown_seconds=60,
    )
    assert guard.check_admission("user-a", estimated_requests=2)[0] is True
    guard.record_requests("user-a", 2)
    ok_client, code_client, _ = guard.check_admission("user-a", estimated_requests=2)
    assert ok_client is False
    assert code_client == "client_quota_exceeded"
    assert guard.check_admission("user-b", estimated_requests=2)[0] is True
    guard.record_requests("user-b", 2)
    ok_global, code_global, _ = guard.check_admission("user-c", estimated_requests=2)
    assert ok_global is False
    assert code_global == "quota_exhausted"

    guard.record_429_cooldown()
    assert guard.status()["cooldown_active"] is True

    # 2. Persistent deferred queue survives re-instantiation
    q1 = PersistentDeferredQueue(tmp_path / "queue.json")
    q1.enqueue(
        job_id="job-defer-1",
        paper_id="paper-123",
        duration_s=30,
        provider_name="gemini",
        document_visibility="approved_public",
        cloud_consent=True,
        reason="Free quota exhausted",
    )
    q2 = PersistentDeferredQueue(tmp_path / "queue.json")
    waiting = q2.list_items(only_waiting=True)
    assert len(waiting) == 1
    assert waiting[0].job_id == "job-defer-1"
    assert q2.mark_status("job-defer-1", "cancelled") is True
    assert q2.list_items(only_waiting=True) == []

    # 3. Canonical duplicate-paper detection across different PDF byte hashes
    pdf_a = build_minimal_pdf(["arXiv:2106.09685v2\nLoRA Paper\nAbstract\nFirst upload " * 5])
    pdf_b = build_minimal_pdf(["arXiv:2106.09685v2\nLoRA Paper\nAbstract\nRe-downloaded bytes " * 5])
    ext_a = extract_pdf_bytes(pdf_a, filename="lora_a.pdf")
    ext_b = extract_pdf_bytes(pdf_b, filename="lora_b.pdf")
    assert ext_a.sha256 != ext_b.sha256

    cache = PublicReelCache(tmp_path / "dup_cache")
    key_a = build_cache_key(ext_a, duration_s=30, pipeline_version="3b.1", model_name="gemini-3.8-flash")
    key_b = build_cache_key(ext_b, duration_s=30, pipeline_version="3b.1", model_name="gemini-3.8-flash")
    assert cache.put(
        key_a,
        visibility="approved_public",
        artifacts={
            "review_status": "machine_validated",
            "research_analysis.json": "{}",
            "evidence.json": "{}",
            "storyboard.json": "{}",
            "reel.json": json.dumps({"schema_version": 1}),
        },
    ) is True
    assert cache.get(key_b, visibility="approved_public") is not None
    assert cache.get(key_b, visibility="private") is None
