"""Generation job lifecycle, cancellation, reel retrieval, and deletion endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request, Response

from ..config import settings
from ..schemas.pipeline import CreateJobRequest, JobStatusResponse
from ..services.generation_pipeline import ARTIFACT_FILENAMES

router = APIRouter(prefix="/v1/jobs", tags=["jobs"])


@router.post("", response_model=JobStatusResponse, status_code=201)
def create_job(payload: CreateJobRequest, request: Request) -> JobStatusResponse:
    """Create a sequential research-to-reel generation job."""
    manager = request.app.state.pipeline
    if manager.get_extraction(payload.paper_id) is None:
        raise HTTPException(status_code=404, detail=f"Paper '{payload.paper_id}' not found.")

    provider = None
    if payload.use_mock_provider or payload.provider == "mock":
        mock_factory = getattr(request.app.state, "mock_provider_factory", None)
        if callable(mock_factory):
            provider = mock_factory(manager.get_extraction(payload.paper_id))
    elif payload.provider == "gemini":
        if not payload.cloud_consent:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "consent_required",
                    "message": "Explicit cloud processing consent is required before using Gemini.",
                },
            )
        if payload.document_visibility != "approved_public":
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "private_document_blocked",
                    "message": "Private or confidential PDFs cannot be sent to free-tier cloud AI.",
                },
            )
        if not settings.gemini_api_key:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "missing_api_key",
                    "message": "Gemini is not configured. Add a free-tier key only to backend/.env.",
                },
            )

    client_id = (
        request.headers.get("X-PaperScroll-Client")
        or (request.client.host if request.client else None)
        or "local-default"
    )
    record = manager.create_job(
        paper_id=payload.paper_id,
        duration_s=payload.duration_s,
        provider=provider,
        provider_name=payload.provider,
        document_visibility=payload.document_visibility,
        use_cache=payload.use_cache,
        client_id=client_id,
        defer_on_quota_exhaustion=payload.defer_on_quota_exhaustion,
        run_async=True,
    )
    status = manager.get_job_status(record.job_id)
    assert status is not None
    return status


@router.get("/queue")
def list_deferred_queue(request: Request) -> dict[str, object]:
    """List jobs waiting in the optional persistent deferred queue."""
    items = request.app.state.pipeline.deferred_queue.list_items(only_waiting=True)
    return {
        "waiting_count": len(items),
        "items": [item.model_dump() for item in items],
    }


@router.get("/{job_id}", response_model=JobStatusResponse)
def get_job_status(job_id: str, request: Request) -> JobStatusResponse:
    status = request.app.state.pipeline.get_job_status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return status


@router.post("/{job_id}/cancel", response_model=JobStatusResponse)
def cancel_job(job_id: str, request: Request) -> JobStatusResponse:
    manager = request.app.state.pipeline
    if manager.cancel_job(job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    status = manager.get_job_status(job_id)
    assert status is not None
    return status


@router.get("/{job_id}/reel")
def get_generated_reel(job_id: str, request: Request) -> dict[str, object]:
    raw = request.app.state.pipeline.read_artifact(job_id, "reel.json")
    if raw is None:
        raise HTTPException(status_code=404, detail="Generated reel not available.")
    return json.loads(raw)


@router.get("/{job_id}/artifacts/{artifact_name}")
def get_artifact(job_id: str, artifact_name: str, request: Request) -> Response:
    if artifact_name not in ARTIFACT_FILENAMES:
        raise HTTPException(status_code=400, detail="Unsupported artifact name.")
    raw = request.app.state.pipeline.read_artifact(job_id, artifact_name)
    if raw is None:
        raise HTTPException(status_code=404, detail="Artifact not found.")
    media = "application/json" if artifact_name.endswith(".json") else "text/plain; charset=utf-8"
    return Response(content=raw, media_type=media)


@router.delete("/{job_id}")
def delete_job(job_id: str, request: Request) -> dict[str, object]:
    deleted = request.app.state.pipeline.delete_job(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {"deleted": True, "job_id": job_id}
