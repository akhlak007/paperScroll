"""Paper upload and temporary deletion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from ..config import settings
from ..schemas.pipeline import PaperUploadResponse
from ..services.pdf_parser import PdfExtractionError

router = APIRouter(prefix="/v1/papers", tags=["papers"])


@router.post("/upload", response_model=PaperUploadResponse)
async def upload_paper(request: Request, file: UploadFile = File(...)) -> PaperUploadResponse:
    """Upload a local research PDF, extract bounded text, and store privately."""
    data = await file.read(settings.max_pdf_bytes + 1)
    if len(data) > settings.max_pdf_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"PDF exceeds maximum allowed size of {settings.max_pdf_bytes // (1024 * 1024)} MB.",
        )

    manager = request.app.state.pipeline
    try:
        extraction = manager.save_uploaded_pdf(data, filename=file.filename or "uploaded.pdf")
    except PdfExtractionError as exc:
        status = 413 if exc.code in {"pdf_too_large", "too_many_pages"} else 400
        raise HTTPException(status_code=status, detail={"code": exc.code, "message": exc.message}) from exc

    return PaperUploadResponse(
        paper_id=extraction.paper_id,
        title=extraction.title,
        authors=extraction.authors,
        page_count=extraction.page_count,
        license_info=extraction.license_info,
        warnings=extraction.warnings,
        sections_detected=[s.name for s in extraction.sections],
    )


@router.delete("/{paper_id}")
def delete_paper(paper_id: str, request: Request) -> dict[str, object]:
    """Delete an uploaded PDF and its extracted text from private storage."""
    manager = request.app.state.pipeline
    deleted = manager.delete_paper(paper_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Paper not found.")
    return {"deleted": True, "paper_id": paper_id}
