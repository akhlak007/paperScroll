"""Deterministic verification of claims, quotes, page numbers, and numbers."""

from __future__ import annotations

import re

from ..schemas.pipeline import EvidenceBundle, EvidenceClaim, PaperExtraction

_NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?%?(?!\w)")
_WORD_RE = re.compile(r"[a-z0-9]{3,}")


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _extract_numbers(text: str) -> set[str]:
    return set(_NUMBER_RE.findall(text))


def _token_overlap_ratio(needle: str, haystack: str) -> float:
    n_words = set(_WORD_RE.findall(needle.lower()))
    if not n_words:
        return 0.0
    h_words = set(_WORD_RE.findall(haystack.lower()))
    return len(n_words & h_words) / len(n_words)


def verify_evidence_bundle(
    bundle: EvidenceBundle,
    extraction: PaperExtraction,
) -> EvidenceBundle:
    """Verify every claim against the extracted page text.

    Rejects claims with out-of-range pages, missing quotes, or unsupported numbers.
    """
    page_map = {p.page: p.text for p in extraction.pages}
    checked: list[EvidenceClaim] = []
    rejected_count = bundle.rejected_count

    def reject(claim: EvidenceClaim, note: str) -> None:
        nonlocal rejected_count
        rejected_count += 1
        checked.append(
            claim.model_copy(
                update={
                    "status": "rejected",
                    "confidence": 0.0,
                    "verification_note": note[:240],
                }
            )
        )

    for claim in bundle.claims:
        if claim.page < 1 or claim.page > extraction.page_count:
            reject(claim, "Cited page is outside the extracted paper.")
            continue

        page_text = page_map.get(claim.page, "")
        page_norm = _normalize(page_text)
        quote_norm = _normalize(claim.quote)

        if not quote_norm or len(quote_norm) < 12:
            reject(claim, "Evidence quote is missing or too short.")
            continue

        exact_on_page = quote_norm in page_norm
        overlap_on_page = _token_overlap_ratio(claim.quote, page_text)
        claim_quote_overlap = _token_overlap_ratio(claim.text, claim.quote)

        # A number elsewhere in the PDF does not support this claim. Every generated
        # number must occur in the cited quote itself.
        claim_nums = _extract_numbers(claim.text)
        quote_nums = _extract_numbers(claim.quote)
        missing_nums = claim_nums - quote_nums

        if missing_nums:
            reject(
                claim,
                f"Claim numbers are absent from its cited quote: {sorted(missing_nums)}.",
            )
            continue

        if claim_quote_overlap < 0.35:
            reject(
                claim,
                f"Claim meaning has weak lexical support in its quote ({claim_quote_overlap:.0%}).",
            )
            continue

        if exact_on_page:
            checked.append(
                claim.model_copy(
                    update={
                        "status": "verified",
                        "confidence": max(claim.confidence, 0.9),
                        "verification_note": f"Exact quote matched on page {claim.page}.",
                    }
                )
            )
        elif overlap_on_page >= 0.65:
            checked.append(
                claim.model_copy(
                    update={
                        "status": "verified",
                        "confidence": min(max(overlap_on_page, 0.7), 0.89),
                        "verification_note": f"High lexical match ({overlap_on_page:.0%}) on page {claim.page}.",
                    }
                )
            )
        else:
            reject(claim, f"Evidence quote was not found on cited page {claim.page}.")

    return EvidenceBundle(claims=checked, rejected_count=rejected_count)


def find_unsupported_numbers_in_text(
    text: str,
    extraction: PaperExtraction,
) -> list[str]:
    """Return any numbers in generated narration/captions absent from the source paper."""
    source_text = " ".join(p.text for p in extraction.pages)
    source_nums = _extract_numbers(source_text)
    # Allow benign structural numbers like 30s/60s or 1..5 step indices only when not percentages/metrics
    found = _extract_numbers(text)
    unsupported: list[str] = []
    for num in sorted(found):
        if num in source_nums:
            continue
        if num in {"1", "2", "3", "4", "5", "30", "60"}:
            continue
        unsupported.append(num)
    return unsupported


def find_numbers_not_supported_by_claims(
    text: str,
    claims: list[EvidenceClaim],
) -> list[str]:
    """Check numbers against only the claims attached to the scene."""
    supported = _extract_numbers(
        " ".join(f"{claim.text} {claim.quote}" for claim in claims)
    )
    return sorted(number for number in _extract_numbers(text) if number not in supported)


def rejected_claim_overlap(text: str, claim: EvidenceClaim) -> float:
    """Conservative lexical signal that rejected content survived into final text."""
    return _token_overlap_ratio(claim.text, text)


def claim_support_overlap(text: str, claims: list[EvidenceClaim]) -> float:
    """Return the strongest lexical support from the scene's linked claims."""
    return max((_token_overlap_ratio(claim.text, text) for claim in claims), default=0.0)
