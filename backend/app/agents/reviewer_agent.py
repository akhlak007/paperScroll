"""Agent 6: Reviewer — deterministic scientific accuracy, evidence, and schema checks."""

from __future__ import annotations

from ..schemas.pipeline import (
    EvidenceBundle,
    PaperExtraction,
    ReviewVerdict,
)
from ..schemas.storyboard import ALLOWED_COMPONENTS, Storyboard
from ..services.evidence_service import (
    claim_support_overlap,
    find_numbers_not_supported_by_claims,
    rejected_claim_overlap,
)


def run_reviewer(
    extraction: PaperExtraction,
    evidence: EvidenceBundle,
    storyboard: Storyboard,
    compiled_reel: dict[str, object],
) -> ReviewVerdict:
    """Run deterministic checks on evidence grounding, numbers, and reel structure."""
    issues: list[str] = []
    supported_ids = [c.id for c in evidence.claims if c.status == "verified"]
    rejected_ids = [c.id for c in evidence.claims if c.status == "rejected"]
    claims_by_id = {c.id: c for c in evidence.claims}

    if not supported_ids:
        issues.append("No verified source-backed claims remained after quote/page checks.")

    valid_ids = {c.id for c in evidence.claims if c.status != "rejected"}
    for scene in storyboard.scenes:
        if scene.component not in ALLOWED_COMPONENTS:
            issues.append(f"Scene {scene.id} uses disallowed component {scene.component}.")
        bad_refs = [cid for cid in scene.claim_ids if cid not in valid_ids]
        if bad_refs:
            issues.append(f"Scene {scene.id} references unverified/unknown claims: {bad_refs}.")
        linked_claims = [
            claims_by_id[cid]
            for cid in scene.claim_ids
            if cid in valid_ids and claims_by_id[cid].status == "verified"
        ]
        if not linked_claims:
            issues.append(f"Scene {scene.id} has no verified supporting claim.")
        scene_text = f"{scene.title} {scene.narration} {scene.caption}"
        if linked_claims and claim_support_overlap(scene_text, linked_claims) < 0.12:
            issues.append(
                f"Scene {scene.id} has weak semantic alignment with its linked evidence."
            )
        unsupported_nums = find_numbers_not_supported_by_claims(scene_text, linked_claims)
        if unsupported_nums:
            issues.append(
                f"Scene {scene.id} contains numbers absent from linked evidence: {unsupported_nums}."
            )
        for rejected in (c for c in evidence.claims if c.status == "rejected"):
            if rejected_claim_overlap(scene_text, rejected) >= 0.55:
                issues.append(
                    f"Scene {scene.id} appears to retain rejected claim {rejected.id}."
                )
        if scene.component == "barChart" and not scene.is_illustrative:
            value_labels = scene.component_params.value_labels or []
            chart_nums = find_numbers_not_supported_by_claims(
                " ".join(value_labels), linked_claims
            )
            if chart_nums:
                issues.append(
                    f"Scene {scene.id} chart values lack linked evidence: {chart_nums}."
                )

    limitation_scenes = [scene for scene in storyboard.scenes if scene.purpose == "limitation"]
    if not limitation_scenes:
        issues.append("Storyboard must preserve an evidence-backed limitation or scope boundary.")

    scenes_json = compiled_reel.get("scenes")
    if not isinstance(scenes_json, list) or not scenes_json:
        issues.append("Compiled reel has no scenes.")

    approved = len(issues) == 0 and len(supported_ids) >= 1
    notes = (
        "Deterministic quote, page, linked-claim, number, component, and reel.v1 checks passed."
        if approved
        else "Flagged issues require human review or draft labeling."
    )
    return ReviewVerdict(
        approved=approved,
        issues=issues,
        supported_claim_ids=supported_ids,
        rejected_claim_ids=rejected_ids,
        notes=notes,
    )
