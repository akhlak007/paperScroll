# PaperScroll Reference Backend (Phase 3B)

Zero-payment, localhost-only FastAPI backend that extracts research PDFs, retrieves page-tagged evidence, explicitly selects local Ollama or consented Gemini for approved public papers, verifies claims deterministically, and compiles validated `reel.v1` JSON for Flutter. It never automatically switches providers or uses paid fallback.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run tests

```powershell
pytest -v
```

## Run local server (localhost only)

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8787
```

Gemini is optional and disabled until `PAPERSCROLL_GEMINI_API_KEY` is placed in the ignored `backend/.env`. Copy `.env.example`; never store a real key in source. Only consented `approved_public` documents may use the free-tier adapter.

## Endpoints

- `GET /health` — backend, Ollama, Gemini configuration and cache readiness (never returns a key).
- `POST /v1/papers/upload` — safe PDF upload and section/page extraction.
- `DELETE /v1/papers/{paper_id}` — delete uploaded PDF and extracted data.
- `POST /v1/jobs` — start a sequential generation job (`30` or `60` seconds).
- `GET /v1/jobs/{job_id}` — inspect genuine processing stage and timings.
- `POST /v1/jobs/{job_id}/cancel` — cancel an active job.
- `GET /v1/jobs/{job_id}/reel` — fetch compiled `reel.v1` JSON.
- `GET /v1/jobs/{job_id}/artifacts/{name}` — fetch `research_analysis.json`, `evidence.json`, `narration_script.txt`, `storyboard.json`, `reel.json`, or `generation_report.json`.
- `DELETE /v1/jobs/{job_id}` — delete temporary generation artifacts.
