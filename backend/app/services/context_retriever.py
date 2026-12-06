"""Evidence-aware deterministic passage retrieval from extracted PDF pages."""

from __future__ import annotations

import re

from ..schemas.pipeline import PaperExtraction

_HIGH_SIGNAL_RE = re.compile(
    r"\b(?:propose|method|architecture|algorithm|experiment|result|baseline|"
    r"accuracy|speedup|memory|complexity|limitation|conclusion|outperform|"
    r"table|figure|bleu|perplexity|flops|sram|hbm|rank|attention)\b",
    re.IGNORECASE,
)
_NUMERIC_METRIC_RE = re.compile(
    r"\b\d+(?:\.\d+)?(?:\s*(?:%|x|ms|s|gb|mb|k|m|b))\b",
    re.IGNORECASE,
)


def _page_passages(text: str, *, size: int = 1200, overlap: int = 160) -> list[str]:
    """Create bounded, overlapping source substrings without rewriting evidence."""
    clean = text.strip()
    if not clean:
        return []
    passages: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + size)
        passages.append(clean[start:end])
        if end == len(clean):
            break
        start = max(start + 1, end - overlap)
    return passages


def build_evidence_context(
    extraction: PaperExtraction,
    *,
    max_chars: int = 14_000,
) -> str:
    """Select high-value, page-tagged passages across abstract, method, results, and limitations.

    Avoids passing only a truncated abstract or dumping an unbounded full PDF.
    """
    selected_blocks: list[str] = []
    used_chars = 0

    def _append(block: str) -> None:
        nonlocal used_chars
        if used_chars + len(block) > max_chars:
            remaining = max_chars - used_chars
            if remaining > 200:
                selected_blocks.append(block[:remaining])
                used_chars += remaining
            return
        selected_blocks.append(block)
        used_chars += len(block)

    _append(f"PAPER TITLE: {extraction.title}\nTOTAL PAGES: {extraction.page_count}\n")

    # 1. Include structured sections first (bounded per section)
    _append("=== ORIENTATION ONLY; CITE CLAIMS ONLY FROM [PAGE N] PASSAGES ===\n")
    section_budgets = (
        ("Abstract", extraction.abstract, 1000),
        ("Introduction / Problem", extraction.research_problem, 900),
        ("Proposed Method", extraction.proposed_method, 1300),
        ("Experimental Findings", extraction.experimental_findings, 1300),
        ("Limitations", extraction.limitations, 800),
        ("Conclusion", extraction.conclusion, 700),
    )
    for label, text, cap in section_budgets:
        if text.strip():
            _append(f"=== SECTION: {label} ===\n{text.strip()[:cap]}\n")

    # 2. Score passages across every page, rather than taking only each page's prefix.
    scored_passages: list[tuple[int, int, int, str]] = []
    for page in extraction.pages:
        for passage_index, passage in enumerate(_page_passages(page.text)):
            signal_hits = len(_HIGH_SIGNAL_RE.findall(passage))
            metric_hits = len(_NUMERIC_METRIC_RE.findall(passage))
            bonus = 5 if page.page == 1 and passage_index == 0 else 0
            score = signal_hits + metric_hits * 2 + bonus
            scored_passages.append((score, page.page, passage_index, passage))

    scored_passages.sort(key=lambda item: (-item[0], item[1], item[2]))
    for _, page_num, _, passage in scored_passages:
        if used_chars >= max_chars - 250:
            break
        _append(f"[PAGE {page_num}]\n{passage}\n")

    return "\n".join(selected_blocks).strip()
