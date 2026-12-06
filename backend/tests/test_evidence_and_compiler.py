"""Tests for evidence verification, unsupported numbers, malformed outputs, and reel.v1 compiler."""

from __future__ import annotations

import json

import pytest

from app.providers.base import MockModelProvider, ProviderError
from app.schemas.pipeline import EvidenceBundle, EvidenceClaim, ResearchAnalysis
from app.schemas.storyboard import Storyboard, StoryboardScene
from app.services.evidence_service import (
    find_unsupported_numbers_in_text,
    verify_evidence_bundle,
)
from app.services.pdf_parser import extract_pdf_bytes
from app.services.reel_compiler import compile_storyboard_to_reel
from tests.pdf_helpers import build_minimal_pdf


def _sample_extraction():
    pdf = build_minimal_pdf(
        [
            "Abstract\nWe introduce TinyAttn, reducing memory by 42% on 2048-token sequences.",
            "Method\nTinyAttn groups tokens into 64-token blocks and applies local attention.",
        ]
    )
    return extract_pdf_bytes(pdf, filename="tinyattn.pdf")


def test_evidence_verifier_accepts_exact_quote_and_rejects_bad_page_and_numbers() -> None:
    ext = _sample_extraction()
    bundle = EvidenceBundle(
        claims=[
            EvidenceClaim(
                id="c1",
                text="TinyAttn reduces memory by 42% on 2048-token sequences.",
                page=1,
                section="Abstract",
                quote="reducing memory by 42% on 2048-token sequences",
            ),
            EvidenceClaim(
                id="c2",
                text="TinyAttn achieves 99.9% accuracy on ImageNet.",
                page=1,
                section="Abstract",
                quote="reducing memory by 42% on 2048-token sequences",
            ),
            EvidenceClaim(
                id="c3",
                text="Out of range page claim.",
                page=9,
                section="Method",
                quote="TinyAttn groups tokens into 64-token blocks",
            ),
        ]
    )
    verified = verify_evidence_bundle(bundle, ext)
    assert [c.id for c in verified.claims] == ["c1", "c2", "c3"]
    assert verified.claims[0].status == "verified"
    assert [c.status for c in verified.claims[1:]] == ["rejected", "rejected"]
    assert verified.rejected_count == 2
    assert find_unsupported_numbers_in_text("Accuracy jumped to 99.9%", ext) == ["99.9%"]


def test_malformed_model_output_retries_once_then_fails_cleanly() -> None:
    provider = MockModelProvider({"analyze": "not valid json at all"})
    with pytest.raises(ProviderError) as exc_info:
        provider.generate_structured(
            system_prompt="Analyze paper",
            user_prompt="data",
            schema_model=ResearchAnalysis,
            max_retries=1,
        )
    assert exc_info.value.code == "malformed_model_output"
    assert "invalid JSON" in exc_info.value.message
    assert "input_value" not in exc_info.value.message
    assert len(provider.calls) == 2


def test_deterministic_reel_compiler_produces_valid_reel_v1_with_diverse_components() -> None:
    ext = _sample_extraction()
    evidence = EvidenceBundle(
        claims=[
            EvidenceClaim(
                id="c1",
                text="Reduces memory by 42%.",
                page=1,
                section="Abstract",
                quote="reducing memory by 42% on 2048-token sequences",
                status="verified",
            )
        ]
    )
    storyboard = Storyboard(
        paper_id=ext.paper_id,
        title="TinyAttn Explained",
        subtitle="Transformer Attention · 2 pages",
        duration_ms=30000,
        scenes=[
            StoryboardScene(
                id="s1",
                purpose="hook",
                title="Attention Bottleneck",
                narration="Long sequences exhaust GPU memory quickly.",
                caption="Long sequences hit memory limits.",
                component="transformerAttention",
                component_params={
                    "tokens": ["Q", "K", "V", "OUT"],
                    "labels": ["Query", "Key", "Value"],
                },
                transition="fade",
                motion_focus="zoom_in",
                claim_ids=["c1"],
                duration_share=0.33,
            ),
            StoryboardScene(
                id="s2",
                purpose="mechanism",
                title="Block-Local Routing",
                narration="TinyAttn groups tokens into 64-token blocks.",
                caption="Tokens grouped into 64-token blocks.",
                component="dataFlow",
                component_params={"nodes": ["Tokens", "64-Block", "LocalAttn", "Out"]},
                transition="slideUp",
                motion_focus="pan_right",
                claim_ids=["c1"],
                duration_share=0.34,
            ),
            StoryboardScene(
                id="s3",
                purpose="result",
                title="Memory Reduction",
                narration="Memory drops by 42% on 2048-token runs.",
                caption="42% lower memory on 2048 tokens.",
                component="barChart",
                component_params={
                    "values": [1.0, 0.58],
                    "labels": ["Dense", "TinyAttn"],
                    "value_labels": ["baseline", "42% less"],
                },
                transition="zoom",
                motion_focus="highlight",
                claim_ids=["c1"],
                is_illustrative=True,
                duration_share=0.33,
            ),
        ],
    )
    reel = compile_storyboard_to_reel(storyboard, evidence)
    assert reel["schema_version"] == 1
    assert reel["duration_ms"] == 30000
    assert len(reel["scenes"]) == 3
    assert reel["scenes"][0]["start_ms"] == 0
    assert reel["scenes"][-1]["end_ms"] == 30000
    for scene in reel["scenes"]:
        for obj in scene["objects"]:
            if "corner_radius" in obj:
                assert 0.0 <= obj["corner_radius"] <= 1.0
            if "font_size" in obj:
                assert 0.0 <= obj["font_size"] <= 1.0
    # Ensure JSON serializable
    json.dumps(reel)
