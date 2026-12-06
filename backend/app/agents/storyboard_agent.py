"""Agents 4 & 5: Storyboard Director + Scientific Animation Composer."""

from __future__ import annotations

from collections.abc import Callable

from ..providers.base import ModelProvider
from ..schemas.pipeline import (
    EvidenceBundle,
    NarrationScript,
    PaperExtraction,
    ResearchAnalysis,
)
from ..schemas.storyboard import ALLOWED_COMPONENTS, Storyboard

_SYSTEM_PROMPT = (
    "You are a scientific storyboard director and animation composer. "
    "Map each script segment to a visual scene using ONLY these components: "
    f"{', '.join(ALLOWED_COMPONENTS)}. "
    "Avoid text-only slides; cite at least one verified claim per scene and never emit empty "
    "component_params. Use paper-specific parameters: neuralNetwork({layers:[3,5,2],labels:[...]}), "
    "transformerAttention({tokens:[...],labels:['Q','K','V']}), "
    "roboticArm({reach:0.7,lift:0.6,labels:[...]}), algorithmSteps({labels:[...]}), "
    "functionGraph({function:'sigmoid'|'sin'|'quadratic',labels:[...]}), "
    "barChart({values:[0.4,0.8],labels:[...],value_labels:[...]}), "
    "flowchart({labels:[...]}), visionPipeline({stages:[...]}), "
    "matrixTransform({rotation_degrees:25,scale:1.2,labels:[...]}), dataFlow({nodes:[...]}). "
    "Set is_illustrative=true whenever a diagram or chart is conceptual rather than exact paper data. "
    "Return ONLY JSON matching Storyboard: {paper_id, title, subtitle, duration_ms, scenes:[{id, purpose, "
    "title, narration, caption, component, component_params, accent_color, transition, motion_focus, "
    "claim_ids, is_illustrative, duration_share}]}."
)


def run_storyboard_director(
    provider: ModelProvider,
    extraction: PaperExtraction,
    analysis: ResearchAnalysis,
    evidence: EvidenceBundle,
    script: NarrationScript,
    *,
    cancel_check: Callable[[], bool] | None = None,
) -> Storyboard:
    duration_ms = script.target_duration_s * 1000
    segments_text = "\n".join(
        f"- {idx + 1}. role={s.role}, share={s.duration_share:.2f}, claims={s.claim_ids}: {s.narration}"
        for idx, s in enumerate(script.segments)
    )
    user_prompt = (
        f"paper_id: {extraction.paper_id}\n"
        f"title: {analysis.title[:100]}\n"
        f"subtitle: {analysis.domain_category.replace('_', ' ').title()} · {extraction.page_count} pages\n"
        f"duration_ms: {duration_ms}\n"
        f"domain_category: {analysis.domain_category}\n"
        f"valid_claim_ids: {[c.id for c in evidence.claims if c.status != 'rejected']}\n\n"
        f"Script segments:\n{segments_text}\n\n"
        "Create 3 to 6 scenes with distinct, meaningful scientific components and concise captions."
    )
    return provider.generate_structured(
        system_prompt=_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_model=Storyboard,
        max_tokens=1100,
        max_retries=1,
        cancel_check=cancel_check,
    )
