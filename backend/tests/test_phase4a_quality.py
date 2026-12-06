"""Phase 4A scientific parameter, evidence, status, and cache policy tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.agents.reviewer_agent import run_reviewer
from app.schemas.pipeline import (
    EvidenceBundle,
    EvidenceClaim,
    GenerationReport,
    JobStage,
    PageText,
    PaperExtraction,
)
from app.schemas.storyboard import Storyboard, StoryboardScene
from app.services.evidence_service import verify_evidence_bundle
from app.services.reel_cache import build_cache_key


def _extraction() -> PaperExtraction:
    return PaperExtraction(
        paper_id="paper-quality",
        filename="quality_2401.00001v2.pdf",
        sha256="a" * 64,
        page_count=2,
        title="Quality Paper",
        pages=[
            PageText(
                page=1,
                text="The method reduces memory by 42% on 2048-token sequences.",
                char_count=63,
            ),
            PageText(
                page=2,
                text="An unrelated experiment reports 99.9% accuracy.",
                char_count=48,
            ),
        ],
    )


@pytest.mark.parametrize(
    "component",
    [
        "neuralNetwork",
        "transformerAttention",
        "roboticArm",
        "algorithmSteps",
        "functionGraph",
        "barChart",
        "flowchart",
        "visionPipeline",
        "matrixTransform",
        "dataFlow",
    ],
)
def test_every_scientific_component_rejects_empty_parameters(component: str) -> None:
    with pytest.raises(ValidationError, match="requires fields"):
        StoryboardScene(
            id="s1",
            purpose="mechanism",
            title="Mechanism",
            narration="A grounded explanation.",
            caption="Grounded explanation.",
            component=component,
            component_params={},
            claim_ids=["c1"],
            is_illustrative=True,
            duration_share=1.0,
        )


def test_number_elsewhere_in_pdf_does_not_validate_claim() -> None:
    evidence = verify_evidence_bundle(
        EvidenceBundle(
            claims=[
                EvidenceClaim(
                    id="bad",
                    text="The method achieves 99.9% accuracy.",
                    page=1,
                    section="Method",
                    quote="The method reduces memory by 42% on 2048-token sequences.",
                )
            ]
        ),
        _extraction(),
    )
    assert evidence.claims[0].status == "rejected"
    assert "99.9" in evidence.claims[0].verification_note


def test_rejected_claim_text_cannot_survive_in_final_scene() -> None:
    accepted = EvidenceClaim(
        id="ok",
        text="The method reduces memory by 42% on 2048-token sequences.",
        page=1,
        section="Method",
        quote="The method reduces memory by 42% on 2048-token sequences.",
        status="verified",
    )
    rejected = EvidenceClaim(
        id="bad",
        text="The method achieves 99.9% accuracy.",
        page=1,
        section="Method",
        quote="The method reduces memory by 42% on 2048-token sequences.",
        status="rejected",
    )
    storyboard = Storyboard(
        paper_id="paper-quality",
        title="Quality Paper",
        subtitle="Machine test",
        duration_ms=30000,
        scenes=[
            StoryboardScene(
                id="s1",
                purpose="hook",
                title="Claim",
                narration="The method achieves 99.9% accuracy.",
                caption="99.9% accuracy.",
                component="barChart",
                component_params={
                    "values": [0.5, 0.999],
                    "labels": ["Base", "Method"],
                    "value_labels": ["baseline", "99.9%"],
                },
                claim_ids=["ok"],
                is_illustrative=False,
                duration_share=0.34,
            ),
            StoryboardScene(
                id="s2",
                purpose="mechanism",
                title="Measured memory",
                narration="The method reduces memory by 42%.",
                caption="42% lower memory.",
                component="dataFlow",
                component_params={"nodes": ["Input", "Method", "Memory"]},
                claim_ids=["ok"],
                is_illustrative=True,
                duration_share=0.33,
            ),
            StoryboardScene(
                id="s3",
                purpose="limitation",
                title="Scope",
                narration="The evidence covers 2048-token sequences.",
                caption="Measured on 2048-token sequences.",
                component="algorithmSteps",
                component_params={"labels": ["Measure", "Report"]},
                claim_ids=["ok"],
                is_illustrative=True,
                duration_share=0.33,
            ),
        ],
    )
    verdict = run_reviewer(
        _extraction(),
        EvidenceBundle(claims=[accepted, rejected], rejected_count=1),
        storyboard,
        {"scenes": [{"id": "s1"}, {"id": "s2"}, {"id": "s3"}]},
    )
    assert verdict.approved is False
    assert any("retain rejected claim bad" in issue for issue in verdict.issues)


def test_review_statuses_do_not_accept_legacy_human_implication() -> None:
    base = dict(
        job_id="job-quality",
        paper_id="paper-quality",
        title="Quality",
        duration_s=30,
        model_name="test",
        status=JobStage.COMPLETED,
        page_count=2,
        supported_claims_count=1,
        rejected_claims_count=0,
        total_duration_ms=1,
        peak_memory_mb=1.0,
    )
    assert GenerationReport(**base, review_status="machine_validated").review_status == "machine_validated"
    with pytest.raises(ValidationError):
        GenerationReport(**base, review_status="ai_generated_reviewed")


def test_cache_identity_changes_with_each_scientific_policy_version() -> None:
    extraction = _extraction()
    base = build_cache_key(
        extraction,
        duration_s=30,
        pipeline_version="4a.1",
        model_name="model-a",
    )
    variants = [
        build_cache_key(extraction, duration_s=30, pipeline_version="4a.2", model_name="model-a"),
        build_cache_key(
            extraction,
            duration_s=30,
            pipeline_version="4a.1",
            model_name="model-a",
            storyboard_schema_version="storyboard.3",
        ),
        build_cache_key(
            extraction,
            duration_s=30,
            pipeline_version="4a.1",
            model_name="model-a",
            animation_schema_version="reel.v2",
        ),
        build_cache_key(
            extraction,
            duration_s=30,
            pipeline_version="4a.1",
            model_name="model-a",
            verification_policy_version="scientific.3",
        ),
    ]
    assert all(item.digest() != base.digest() for item in variants)
