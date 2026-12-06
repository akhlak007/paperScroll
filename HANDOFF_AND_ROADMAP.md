# PaperScroll — Project Handoff, Completed Work & Remaining Roadmap

> **Purpose:** Give this file to any coding agent alongside `BUILD_PROMPT.md` and `PROJECT_STARTER.md` so it knows **exactly what is already built and verified**, **what rules/constraints apply**, and **what remains to be implemented (Phases 4–8)**.

---

## 1. Non-Negotiable Rules & Constraints

1. **Zero-Cost Policy:**
   - NO paid AI APIs, NO credit cards/payment methods, NO cloud billing activation, NO paid subscriptions, NO paid video generation services, NO automatic paid fallback.
   - NO account/key rotation to evade provider quotas.
2. **Privacy & Security:**
   - Private PDFs stay local by default. Free-tier cloud AI (e.g., Gemini Free Tier) is permitted **only** with explicit user consent AND only for `approved_public` papers.
   - Never embed API keys in Flutter, JS, APKs, or public files; never print keys in logs/docs/responses (`backend/.env` is gitignored).
   - Treat all extracted PDF text as untrusted data (`<UNTRUSTED_PAPER_DATA>`); never execute AI-generated code (Dart/Python/JS/shell) or fetch arbitrary URLs.
3. **Preserve Existing Work:**
   - Keep `reel.v1` backward-compatible (`schemas/reel.v1.schema.json`).
   - Keep all existing tests passing (currently **18 backend pytest tests** and **31 Flutter tests**).
   - Do **not** commit or push to GitHub without explicit owner authorization.
   - Do **not** download large models or install major runtimes without reporting exact size/RAM requirements and obtaining approval.
4. **Hardware & Environment:**
   - Laptop: AMD Ryzen 5 5625U (6C/12T), 8 GB RAM (~1.0–1.2 GB free), integrated Radeon, `C:` ~6 GB free, `E:` ~95 GB free.
   - Android SDK 36 is at `C:\Users\HP\AppData\Local\Android\sdk`, but command-line tools / licenses / `adb` are unresolved (Android builds deferred until resolved). Do not run an Android emulator on this 8 GB laptop.
   - Flutter 3.47.0 / Dart 3.13.0, Python 3.12.10 (`backend/.venv`), Ollama 0.40.18 (`qwen3:8b` in default store, `qwen3:0.6b` in `E:\PaperScroll\ollama_models`).

---

## 2. What Has Already Been Completed (Phases 1–3B)

### Phase 1 — Offline Seed Feed & Validated Renderer (Complete)
- **Flutter app** at `app/`:
  - Pure Dart domain model & strict validator: `app/lib/domain/reel/reel.dart`, `app/lib/domain/reel/reel_validator.dart`.
  - Canonical schema: `schemas/reel.v1.schema.json`.
  - Reusable `CustomPainter` engine & deterministic timeline: `app/lib/renderer/reel_painter.dart`, `app/lib/renderer/reel_timeline.dart`.
  - Vertical `PageView` feed & player with pause/seek/replay, captions, reduced-motion support, and single-active-controller lifecycle: `app/lib/features/feed/reel_feed_screen.dart`, `app/lib/features/feed/reel_player.dart`, `app/lib/data/seed_reel_repository.dart`.

### Phase 2 — Advanced Motion Components & Hardening (Complete)
- Additive `reel.v1` extensions: hierarchical `group` (max depth 4, cycle/self-ref checks, clipping), `relative_to` (same-space, animated/chained, cycle-safe), `anchor`, `layer` (`-20..20` with deterministic JSON-order tiebreaker), `polygon`, `curve` (4-point cubic Bézier), `symbol`, `numericText`, `particleFlow`, `dash`, `arrow_head`, `draw_progress`, `@camera` tracks (`camera_x`, `camera_y`, `camera_zoom`), and `fade`/`slideUp`/`zoom` transitions.
- **10 parameter-driven scientific components** in `app/lib/renderer/scientific_component_painter.dart`:
  `neuralNetwork`, `transformerAttention`, `roboticArm`, `algorithmSteps`, `functionGraph`, `barChart`, `flowchart`, `visionPipeline`, `matrixTransform`, `dataFlow`.
- `AnimatedReelCanvas` repaints directly from `AnimationController` without rebuilding the full widget.
- 5 bundled synthetic seed reels in `app/assets/seed/`.
- Docs: `docs/ANIMATION_ENGINE.md`.

### Phase 3 & 3B — Research Paper Understanding, Hybrid AI & Automatic Reel Generation (Complete for Desktop Reference Pipeline)
- **Local Python FastAPI Backend** (`backend/`, localhost `127.0.0.1:8787`):
  - **Safe PDF Extraction** (`backend/app/services/pdf_parser.py`): `pypdf` extraction with 20 MB / 40 page / 180k char / 30s limits; rejects empty, corrupt, encrypted, scanned-image, and oversized PDFs; detects sections & licenses; escapes `<UNTRUSTED_PAPER_DATA>`.
  - **Evidence-Aware Retrieval** (`backend/app/services/context_retriever.py`): selects bounded high-signal passages across Abstract, Intro, Method, Experiments, Limitations, Conclusion with `[PAGE N]` tags.
  - **Provider Abstraction** (`backend/app/providers/`):
    - `base.py`: `ModelProvider`, `ProviderUsage`, native schema support, max 1 repair retry.
    - `ollama_provider.py`: loopback-only local Ollama (`qwen3:0.6b` benchmarked; failed accuracy/schema gate on 8 GB RAM at `num_ctx=1024`).
    - `gemini_provider.py`: free-tier REST adapter (`gemini-3.5-flash` with `thinkingBudget: 0` & native `responseSchema`, `x-goog-api-key` header, HTTP `429` `quota_exhausted` with zero paid fallback).
    - `groq_provider.py` & `workers_ai_provider.py`: documented disabled stubs for future phases.
  - **2-Call Combined Structured Pipeline** (`backend/app/agents/combined_agents.py`) + **Deterministic Verification & Compiler**:
    - `evidence_service.py`: verbatim quote, page-range, and unsupported-number rejection.
    - `reviewer_agent.py`: deterministic scientific verification (failures are terminal `scientific_verification_failed`, not playable drafts).
    - `reel_compiler.py`: compiles `Storyboard` → `reel.v1` JSON with normalized `0..1` bounds and validates against `schemas/reel.v1.schema.json`.
  - **Shared Public Cache & Abuse Protection**:
    - `reel_cache.py`: `approved_public`-only cache with DOI/arXiv/version/hash duplicate detection; strict `private` isolation.
    - `quota_guard.py`: persistent daily global (`40`) & per-client (`16`) request limits + `429` cooldown (`300s`).
    - `persistent_queue.py`: optional disk-backed deferred queue (`waiting_for_quota`, `GET /v1/jobs/queue`).
  - **API & Artifacts** (`backend/app/api/papers.py`, `jobs.py`, `main.py`, `generation_pipeline.py`):
    - Produces all 6 artifacts (`research_analysis.json`, `evidence.json`, `narration_script.txt`, `storyboard.json`, `reel.json`, `generation_report.json`).
    - Supports cancellation and temporary data deletion (`DELETE /v1/papers/{id}`, `DELETE /v1/jobs/{id}`).
- **Flutter Create Reel UI** (`app/lib/features/create/create_reel_screen.dart`, `app/lib/data/generation_repository.dart`, `/create` route in `app.dart`):
  - PDF picker (`file_picker`), 30s/60s selector, explicit `Local Ollama` vs `Gemini Free Tier` selector, public-paper & consent checkboxes, genuine stage display, cancel/retry, `ReelValidator` gate before `ReelPlayer`, supporting evidence view, and temporary deletion.
- **Verified Real-Paper Benchmark (`gemini-3.5-flash`, `thinkingBudget: 0`):**
  - `Attention Is All You Need` (`1706.03762` v7): 22.9s, 2 AI calls, 5 verified / 0 rejected claims, `completed`.
  - `LoRA` (`2106.09685` v2): 17.1s, 2 AI calls, 3 verified / 1 rejected claim, `completed`.
  - `FlashAttention` (`2205.14135` v2): 15.0s, 2 AI calls, 5 verified / 0 rejected claims, `completed`.
  - Public cache hit verified (`0` AI calls). Real Chrome playback verified (`docs/screenshots/phase3b_attention_generated_playback.png`).
- **Existing Test Commands:**
  - Backend: `.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v` → **18 passed**.
  - Flutter: `Set-Location app; flutter analyze --no-pub; flutter test --no-pub --reporter compact --timeout 60s` → **No issues found!**, **31 passed**.

---

## 3. Minor Optional Polish Left from Phase 3B

- **Component Parameter Population:** In the 3-paper Gemini benchmark, Gemini sometimes returned `component_params: {}` (causing `reel_compiler.py` to fill safe defaults). Improving the `ScriptAndStoryboard` schema/prompt with explicit optional typed parameter hints (e.g., `tokens`, `layers`, `labels`, `values`) will make each paper's diagrams even more paper-specific.
- **Persistent Queue Auto-Resume Worker:** `PersistentDeferredQueue` currently stores and lists `waiting_for_quota` jobs (`GET /v1/jobs/queue`) and supports cancellation; adding a background/manual resume endpoint (`POST /v1/jobs/queue/resume`) when quota resets is straightforward.

---

## 4. Remaining Phases to Implement (Phases 4–8)

> Follow `BUILD_PROMPT.md` and `PROJECT_STARTER.md` strictly: implement one phase at a time, run tests + static analysis, update `PROGRESS.md` and `PROJECT_STARTER.md`, and await owner approval between phases.

### Phase 4 — Android Local LLM, Local SQLite Persistence, Library, Explore & Settings
1. **Local SQLite Persistence (`sqflite` + `path_provider`):**
   - Implement the exact schema from `BUILD_PROMPT.md §1`: `papers`, `jobs`, `reels`, `saved`, `settings` with foreign keys enabled, indexes (`jobs(state,updated_at)`, `reels(paper_id)`, `papers(sha256)`), and app-private file storage (no DB blobs).
   - Delete private files & dependent records cleanly on user request (cancelling active jobs first).
2. **Missing Core Screens (`BUILD_PROMPT.md §5` & `PROJECT_STARTER.md §3`):**
   - **Explore:** local category/search of approved catalog, offline/empty states, no fake counts.
   - **Reel Detail:** player, pause/seek, key takeaway, evidence list, limitations, Read paper link, Save privately, Delete.
   - **Library:** saved & generated filters, search, delete confirmation, offline badges (private by default).
   - **Settings:** local model download/removal (opt-in with size/license/checksum/Wi-Fi notice), voice & captions toggles, offline/cloud preference, clear storage, licenses.
3. **Android Native Bridges (`app/android/app/src/main/kotlin/`):**
   - Native PDF extraction (open-source PDFBox-Android or verified permissive alternative; no paid SDK, no OCR).
   - On-device LLM inference via **LiteRT-LM** (`https://developers.google.com/edge/litert-lm/android`) using a compatible quantized open-weight model (e.g., Gemma / Qwen quantized).
   - Device capability check (ABI, available RAM/storage, small measured smoke inference) — disable unsupported offline generation cleanly instead of crashing.
   - **Blocker to resolve with owner before Android execution:** Android SDK command-line tools, `adb`, and Android SDK licenses are currently missing; requires physical Android device or approved environment.

### Phase 5 — Offline Narration, Measured Captions & Native MP4 Export
1. **Narrator (`flutter_tts` / offline Android TTS + Kokoro desktop reference):**
   - Synthesize per-scene narration to local audio file, measure actual audio duration, and synchronize `ReelTimeline` + captions to the audio clock (`just_audio`).
   - If offline voice is unavailable, fall back to caption-only mode visibly and never claim voice was produced.
2. **MediaExporter (Optional Native MP4 Export):**
   - Android `MediaCodec` + `MediaMuxer` prototype (H.264/AAC, `720x1280` @ 24 fps target), asynchronous & cancellable, verified A/V sync.
   - If encoder is unsupported on a device, keep live reel playback working and explain clearly (never substitute screen recordings or label JSON as MP4).
   - Desktop optional FFmpeg/Manim reference export (`tools/local_engine/`) if needed for founder seed reels.

### Phase 6 — Optional Secured Free Cloud Adapter (`worker/`)
1. **Strict Pre-Conditions (do NOT deploy until verified):**
   - Verify no-card signup & free-tier terms (e.g., Cloudflare Workers Free + Workers AI Free 10,000 Neurons/day, or Groq free tier) in Bangladesh.
   - Never embed admin/provider secrets in the Flutter APK; keep credentials in Worker secrets only.
2. **Endpoints & Abuse Control:**
   - `POST /v1/storyboard` accepting bounded public excerpts, duration, language, and explicit per-paper consent.
   - Enforce short-lived tokens, per-user & global daily quotas (stop at 80% measured quota), replay protection, and `429` handling with zero paid fallback.
   - Keep cloud disabled by default; test `429` quota exhaustion in automated tests.

### Phase 7 — Approved Static Public Catalog, Beta Polish & Optional Learning Checks
1. Expand founder-reviewed, rights-cleared seed catalog from 5 to **30 reviewed AI/ML reels** (`GET /catalog.json` static manifest on optional Cloudflare Pages free subdomain + bundled fallback).
2. Test on weak/low-RAM Android hardware; verify offline mode, reduced motion, font scaling, and 48dp tap targets.
3. Optional **Glossary & Quiz** on Reel Detail screen (only after core gates pass).
4. Prepare signed Android APK with SHA-256 checksum and installation instructions for owner-approved free distribution.

### Phase 8 — Learner Pilot & Optional Moderated Creator Submissions
1. Pilot with 10–20 learners; measure concept comprehension, generation latency, and failure modes.
2. Optional Creator Submission / Review (`Creator Review` screen) only after verified free auth (e.g., Supabase Free with no card), RLS ownership checks, source license verification, human reviewer approval gate, and report/takedown flow.

---

## 5. Quick-Start Commands for Next Agent

```powershell
# 1. Verify Backend (from repo root: E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll)
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v

# 2. Verify Flutter (from app/)
Set-Location E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\app
flutter analyze --no-pub
flutter test --no-pub --reporter compact --timeout 60s

# 3. Run Local Backend (localhost only)
Set-Location E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll
.\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8787
```
