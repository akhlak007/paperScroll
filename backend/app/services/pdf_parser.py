"""Safe, bounded local PDF extraction using pypdf."""

from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from io import BytesIO
from pathlib import PurePath

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from ..config import settings
from ..schemas.pipeline import PageText, PaperExtraction, SectionSpan

_SECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Abstract", re.compile(r"^\s*abstract\b", re.IGNORECASE)),
    (
        "Introduction",
        re.compile(r"^\s*(?:1[\.\s]+)?introduction\b", re.IGNORECASE),
    ),
    (
        "Related Work",
        re.compile(r"^\s*(?:\d+[\.\s]+)?(?:related work|background|prior work)\b", re.IGNORECASE),
    ),
    (
        "Method",
        re.compile(
            r"^\s*(?:\d+[\.\s]+)?(?:method|methodology|approach|proposed|architecture|model|framework)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "Experiments",
        re.compile(
            r"^\s*(?:\d+[\.\s]+)?(?:experiments?|evaluation|results?|empirical)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "Limitations",
        re.compile(r"^\s*(?:\d+[\.\s]+)?(?:limitations?|discussion|ethical|broader impact)\b", re.IGNORECASE),
    ),
    (
        "Conclusion",
        re.compile(r"^\s*(?:\d+[\.\s]+)?(?:conclusions?|summary)\b", re.IGNORECASE),
    ),
)

_LICENSE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("CC BY 4.0", re.compile(r"CC[\s\-]?BY[\s\-]?4\.0|Creative Commons Attribution 4\.0", re.IGNORECASE)),
    ("CC BY-NC 4.0", re.compile(r"CC[\s\-]?BY[\s\-]?NC", re.IGNORECASE)),
    ("CC0", re.compile(r"CC0|Public Domain", re.IGNORECASE)),
    ("arXiv non-exclusive license", re.compile(r"arXiv:\d{4}\.\d{4,5}", re.IGNORECASE)),
)


class PdfExtractionError(ValueError):
    """Typed error for invalid, encrypted, scanned, or oversized PDFs."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def sanitize_untrusted_text(text: str) -> str:
    """Normalize whitespace and strip control chars from untrusted PDF text."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", text)
    # Fix hyphenated line-breaks from two-column PDF layouts
    cleaned = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def wrap_untrusted_paper_text(label: str, text: str) -> str:
    """Wrap untrusted paper text so the LLM treats it strictly as data."""
    safe = text.replace("</UNTRUSTED_PAPER_DATA>", "[/UNTRUSTED_PAPER_DATA]")
    return (
        f"<UNTRUSTED_PAPER_DATA source=\"{label}\">\n"
        f"{safe}\n"
        "</UNTRUSTED_PAPER_DATA>"
    )


def extract_pdf_bytes(
    data: bytes,
    *,
    filename: str,
    max_bytes: int = settings.max_pdf_bytes,
    max_pages: int = settings.max_pdf_pages,
    max_chars: int = settings.max_extracted_chars,
    min_chars: int = settings.min_extracted_chars,
    timeout_s: float = settings.extraction_timeout_s,
) -> PaperExtraction:
    """Safely extract page-tagged text and sections from an uploaded PDF."""
    if not data:
        raise PdfExtractionError("empty_file", "Uploaded PDF file is empty.")
    if len(data) > max_bytes:
        raise PdfExtractionError(
            "pdf_too_large",
            f"PDF exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB.",
        )
    if not data[:1024].lstrip().startswith(b"%PDF-"):
        raise PdfExtractionError("invalid_pdf", "File does not have a valid PDF header.")

    safe_name = PurePath(filename).name[:180] or "uploaded.pdf"
    sha256 = hashlib.sha256(data).hexdigest()
    paper_id = f"paper-{sha256[:12]}"

    try:
        reader = PdfReader(BytesIO(data), strict=False)
    except PdfReadError as exc:
        raise PdfExtractionError("corrupt_pdf", f"Could not parse PDF: {exc}") from exc
    except Exception as exc:
        raise PdfExtractionError("invalid_pdf", f"Unreadable PDF: {exc}") from exc

    if reader.is_encrypted:
        raise PdfExtractionError(
            "encrypted_pdf",
            "Password-protected or encrypted PDFs are not supported.",
        )

    page_count = len(reader.pages)
    if page_count == 0:
        raise PdfExtractionError("empty_pdf", "PDF contains zero pages.")
    if page_count > max_pages:
        raise PdfExtractionError(
            "too_many_pages",
            f"PDF has {page_count} pages, exceeding the limit of {max_pages} pages.",
        )

    started = time.monotonic()
    pages: list[PageText] = []
    total_chars = 0
    warnings: list[str] = []

    for idx, page in enumerate(reader.pages, start=1):
        if time.monotonic() - started > timeout_s:
            raise PdfExtractionError(
                "extraction_timeout",
                f"PDF extraction exceeded {timeout_s:.0f}s time limit.",
            )
        try:
            raw_text = page.extract_text() or ""
        except Exception:
            raw_text = ""
            warnings.append(f"Page {idx} failed text extraction.")
        cleaned = sanitize_untrusted_text(raw_text)
        remaining = max_chars - total_chars
        if remaining <= 0:
            warnings.append(f"Extracted text capped at {max_chars} characters.")
            break
        if len(cleaned) > remaining:
            cleaned = cleaned[:remaining]
            warnings.append(f"Text truncated at page {idx} due to {max_chars}-char limit.")
        total_chars += len(cleaned)
        pages.append(PageText(page=idx, text=cleaned, char_count=len(cleaned)))

    if total_chars < min_chars:
        raise PdfExtractionError(
            "scanned_or_empty_pdf",
            "No extractable text found (likely a scanned image PDF; OCR is not supported).",
        )

    metadata = reader.metadata or {}
    raw_title = str(getattr(metadata, "title", "") or "").strip()
    title = _infer_title(raw_title, pages[0].text, safe_name)
    authors = _infer_authors(
        str(getattr(metadata, "author", "") or ""), pages[0].text, title
    )
    sections = _detect_sections(pages)
    section_map = {s.name: s.excerpt for s in sections}

    if len(sections) < 2:
        warnings.append("Few standard research sections were detected; reading order may be fragmented.")

    full_head = "\n".join(p.text for p in pages[:2])
    license_info = _detect_license(full_head)

    abstract = section_map.get("Abstract") or _fallback_abstract(pages[0].text)
    research_problem = section_map.get("Introduction", "")[:4000]
    existing_approaches = section_map.get("Related Work", "")[:4000]
    proposed_method = section_map.get("Method", "")[:6000]
    experimental_findings = section_map.get("Experiments", "")[:6000]
    limitations = section_map.get("Limitations", "")[:4000]
    conclusion = section_map.get("Conclusion", "")[:4000]

    return PaperExtraction(
        paper_id=paper_id,
        filename=safe_name,
        sha256=sha256,
        page_count=page_count,
        title=title[:200],
        authors=authors,
        abstract=abstract[:4000],
        research_problem=research_problem,
        existing_approaches=existing_approaches,
        proposed_method=proposed_method,
        experimental_findings=experimental_findings,
        limitations=limitations,
        conclusion=conclusion,
        sections=sections,
        pages=pages,
        warnings=warnings,
        license_info=license_info,
    )


def _infer_title(meta_title: str, first_page: str, filename: str) -> str:
    if meta_title and len(meta_title) >= 6 and not meta_title.lower().endswith(".pdf"):
        return meta_title
    lines = [line.strip() for line in first_page.splitlines() if line.strip()]
    notice_phrases = (
        "provided proper attribution",
        "reproduce the tables and figures",
        "solely for use in journalistic",
        "scholarly works",
    )
    start = 0
    while start < len(lines) and any(
        phrase in lines[start].lower() for phrase in notice_phrases
    ):
        start += 1
    title_lines: list[str] = []
    for line in lines[start : start + 4]:
        lower = line.lower()
        if (
            lower.startswith("arxiv:")
            or lower == "abstract"
            or "@" in line
            or re.search(r"[∗†‡]", line)
            or ("," in line and re.search(r"\band\b", line, re.IGNORECASE))
        ):
            break
        if not title_lines and not 8 <= len(line) <= 160:
            continue
        if title_lines and not (
            title_lines[-1].endswith("-")
            or line[:1].islower()
            or line.isupper()
        ):
            break
        title_lines.append(line)
        if len(" ".join(title_lines)) >= 160:
            break
    if title_lines:
        candidate = " ".join(title_lines)
        candidate = re.sub(r"-\s+([A-Za-z])", r"\1", candidate)
        candidate = unicodedata.normalize("NFKC", candidate)
        for _ in range(2):
            candidate = re.sub(r"\b([A-Z])\s+([A-Z]{2,})\b", r"\1\2", candidate)
        return re.sub(r"\s+", " ", candidate).strip()
    return filename.rsplit(".", 1)[0]


def _infer_authors(meta_author: str, first_page: str, inferred_title: str) -> list[str]:
    if meta_author.strip():
        parts = [p.strip() for p in re.split(r"[,;]", meta_author) if p.strip()]
        return parts[:20]
    lines = [ln.strip() for ln in first_page.splitlines() if ln.strip()]
    candidates: list[str] = []
    for line in lines[:40]:
        lower = line.lower()
        if lower == "abstract":
            break
        if (
            "@" in line
            or any(
                marker in lower
                for marker in (
                    "university",
                    "corporation",
                    "research",
                    "google brain",
                    "department",
                    "version",
                    "permission",
                    "journalistic",
                    "scholarly works",
                )
            )
            or re.search(r"\b(?:19|20)\d{2}\b", line)
        ):
            continue
        cleaned = re.sub(r"[∗†‡{}]", "", line).strip(" ,")
        if unicodedata.normalize("NFKC", cleaned).casefold() == inferred_title.casefold():
            continue
        words = cleaned.replace(",", " ").split()
        capitalized = sum(word[:1].isupper() for word in words)
        if 2 <= len(words) <= 20 and capitalized >= 2 and len(cleaned) <= 180:
            if not cleaned.isupper() and ":" not in cleaned:
                candidates.append(unicodedata.normalize("NFKC", cleaned))
    return candidates[:10]


def _detect_sections(pages: list[PageText]) -> list[SectionSpan]:
    current_name = "Header"
    current_start = 1
    buffer: list[str] = []
    spans: list[SectionSpan] = []

    def flush(end_page: int) -> None:
        text = "\n".join(buffer).strip()
        if text and current_name != "Header":
            spans.append(
                SectionSpan(
                    name=current_name,
                    start_page=current_start,
                    end_page=end_page,
                    excerpt=text[:12000],
                )
            )

    for page in pages:
        for line in page.text.splitlines():
            matched_name: str | None = None
            for name, pattern in _SECTION_PATTERNS:
                if pattern.match(line):
                    matched_name = name
                    break
            if matched_name and matched_name != current_name:
                flush(page.page)
                current_name = matched_name
                current_start = page.page
                buffer = [line]
            else:
                buffer.append(line)

    if pages:
        flush(pages[-1].page)
    return spans


def _fallback_abstract(first_page: str) -> str:
    match = re.search(r"abstract[:\s]*(.{80,1500})", first_page, flags=re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    return first_page[:1200].strip()


def _detect_license(text: str) -> str:
    for label, pattern in _LICENSE_PATTERNS:
        if pattern.search(text):
            return label
    return "unknown"
