"""PaperScroll local FastAPI application (bound to localhost by default)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.jobs import router as jobs_router
from .api.papers import router as papers_router
from .config import settings
from .providers.ollama_provider import OllamaProvider
from .services.generation_pipeline import PipelineManager


def create_app(pipeline: PipelineManager | None = None) -> FastAPI:
    app = FastAPI(
        title="PaperScroll Local Backend",
        version="0.3.0",
        description="Zero-cost local PDF-to-reel.v1 research pipeline.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
    app.state.pipeline = pipeline or PipelineManager()
    app.include_router(papers_router)
    app.include_router(jobs_router)

    @app.get("/health")
    def health() -> dict[str, object]:
        ollama = OllamaProvider()
        reachable, models = ollama.health_check()
        return {
            "status": "ok",
            "local_only": not bool(settings.gemini_api_key),
            "default_provider": settings.default_provider,
            "configured_model": settings.ollama_model,
            "ollama_reachable": reachable,
            "installed_models": models,
            "gemini_configured": bool(settings.gemini_api_key),
            "gemini_model": settings.gemini_model,
            "cache_entries_count": app.state.pipeline.cache.count_entries(),
            "quota_status": app.state.pipeline.quota_guard.status(),
            "deferred_queue_count": len(app.state.pipeline.deferred_queue.list_items(only_waiting=True)),
            "max_pdf_mb": settings.max_pdf_bytes // (1024 * 1024),
            "max_pdf_pages": settings.max_pdf_pages,
        }

    return app


app = create_app()
