"""Agent 3: Script Writer — generates a beginner-friendly 30s or 60s narration script."""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from ..providers.base import ModelProvider
from ..schemas.pipeline import EvidenceBundle, NarrationScript, ResearchAnalysis

_SYSTEM_PROMPT = (
    "You are a scientific script writer for beginners. Write clear, accurate narration "
    "using ONLY the provided analysis and verified claims. Do not invent new metrics or results. "
    "Include segments for: hook, problem, solution, mechanism, result, limitation. "
    "Return ONLY JSON: {\"target_duration_s\": 30, \"total_words\": 65, \"segments\": ["
    "{\"role\": \"hook\", \"narration\": \"...\", \"claim_ids\": [\"c1\"], \"duration_share\": 0.16}]}. "
    "The duration_share values must sum to 1.0."
)


def run_script_writer(
    provider: ModelProvider,
    analysis: ResearchAnalysis,
    evidence: EvidenceBundle,
    *,
    duration_s: Literal[30, 60],
    cancel_check: Callable[[], bool] | None = None,
) -> NarrationScript:
    word_budget = "55 to 75 words" if duration_s == 30 else "110 to 145 words"
    claims_summary = "\n".join(
        f"- {c.id} (p.{c.page}, {c.status}): {c.text}"
        for c in evidence.claims
        if c.status != "rejected"
    ) or "- No verified numeric claims; qualify all statements."

    user_prompt = (
        f"Target duration: {duration_s} seconds ({word_budget} total across all segments).\n"
        f"Title: {analysis.title}\n"
        f"Question: {analysis.main_question}\n"
        f"Existing limitation: {analysis.existing_limitation}\n"
        f"Proposed method: {analysis.proposed_method}\n"
        f"Core mechanism: {analysis.core_mechanism}\n"
        f"Main result: {analysis.main_result}\n"
        f"Limitations: {analysis.limitations}\n\n"
        f"Verified claims:\n{claims_summary}\n\n"
        "Return JSON with 4 to 6 segments covering hook, problem, solution, mechanism, result, limitation."
    )
    return provider.generate_structured(
        system_prompt=_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema_model=NarrationScript,
        max_tokens=800,
        max_retries=1,
        cancel_check=cancel_check,
    )
