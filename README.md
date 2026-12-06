# PaperScroll

PaperScroll is a local-first research-learning application with a real JSON-driven Flutter scientific-animation engine. Phase 3B established a working desktop hybrid reference pipeline for three public arXiv papers. Phase 4A has now hardened component parameters, evidence linking, status labels, cache identity, and cross-runtime validation. The old reels remain historical artifacts, but they are not accepted by the new scientific policy. Phase 4A is not complete until all three papers regenerate as `machine_validated` reels and play in Flutter.

No paid API, credit card, billing activation, subscription, automatic provider switching or cloud video service is used.

## Current capabilities

- Strict `reel.v1` schema/runtime validation and reusable `CustomPainter` playback.
- Scientific components, interpolated tracks, transitions, captions, seeking, pause/replay and visible-page-only playback.
- Bounded local PDF extraction with page/section metadata and prompt-injection escaping.
- Evidence-aware deterministic passage retrieval across the paper, with exact page tags.
- Explicit `ModelProvider` selection: offline Ollama or consented Gemini for approved public papers only.
- Two-call native-schema cloud flow: analysis + evidence, then narration + storyboard.
- Deterministic quote/page/number verification, storyboard compilation and scientific review.
- Reviewer failures are terminal and are not played as drafts.
- Approved-public cache keyed by paper/version/hash/language/duration/pipeline/model/schema; private uploads are isolated.
- Genuine UI states for local/cloud processing, consent, cache hits, quota exhaustion and failed scientific verification.

The three original Ollama runs produced no accepted evidence, scripts, storyboards or reels. `qwen3:1.7b` was not downloaded because the smaller model reduced observed free RAM to approximately 256 MB.

## Requirements

- Flutter 3.47.0 / Dart 3.13.0 or compatible newer stable releases.
- Python 3.12 and `backend/requirements.txt`.
- Chrome for the verified web target.
- Ollama for local generation, or an eligible unbilled Gemini Developer API free-tier key for approved-public cloud evaluation.

Android remains deferred because SDK command-line tools/licenses are unresolved. Do not run an emulator on this 8 GB laptop during Phase 3B.

## Phase 4A quality status

- Scientific components now require paper-specific typed parameters; empty parameter maps are rejected.
- The compiler no longer invents component defaults. Conceptual scenes must be marked illustrative, and data charts carry separate normalized heights and displayed evidence values.
- Final scene numbers are checked only against linked verified claims. A number elsewhere in a PDF is not sufficient.
- Review labels are now `ai_generated`, `machine_validated`, `human_reviewed`, or `verification_failed`. `machine_validated` explicitly does not mean human-reviewed.
- Cache identity includes paper/version, pipeline, model, storyboard schema, animation schema, and verification policy. Existing files are preserved; incompatible entries are ignored.
- See `docs/SCIENTIFIC_QUALITY_CHECKLIST.md` for the source-PDF audit and genuine benchmark blockers.

The current guarded cloud ledger has only three per-client requests left for 2026-11-28. The latest safe hardening request returned HTTP 503 after an earlier bounded storyboard-validation failure. Do not reset the ledger or retry repeatedly. Existing reels and the offline synthetic feed remain usable.

## Run locally

Create the backend environment if needed:

```powershell
Set-Location 'E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll'
if (-not (Test-Path 'backend\.venv\Scripts\python.exe')) {
  python -m venv backend\.venv
  & 'backend\.venv\Scripts\python.exe' -m pip install -r backend\requirements.txt
}
```

For offline Ollama, start a process-scoped server:

```powershell
$env:OLLAMA_MODELS = 'E:\PaperScroll\ollama_models'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
ollama serve
```

Then start the backend:

```powershell
Set-Location 'E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll'
$env:PAPERSCROLL_MODEL = 'qwen3:0.6b'
$env:PAPERSCROLL_NUM_CTX = '1024'
$env:PAPERSCROLL_MAX_OUTPUT_TOKENS = '1400'
& 'backend\.venv\Scripts\python.exe' -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8787
```

Run Flutter:

```powershell
Set-Location 'E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\app'
flutter run -d chrome --dart-define=PAPERSCROLL_API_BASE=http://127.0.0.1:8787
```

The bundled synthetic feed does not need a model. Local real-paper generation is expected to fail with the evaluated 0.6B configuration and must not be presented as complete.

## Optional free Gemini setup — owner action required

The selected current model is `gemini-3.8-flash`. Official documentation lists free-tier input/output, native structured outputs, Bangladesh availability and unpaid-tier data use for product improvement/human review.

1. Open https://aistudio.google.com/apikey and accept the current terms.
2. Use an eligible project whose billing tier is **Free** and which has no active Cloud Billing account. Do not click **Set up billing**, add a payment method or buy prepaid credit. Imported projects may require free-tier verification.
3. Confirm the model and the project's actual RPM/TPM/RPD in https://aistudio.google.com/rate-limit because limits are account-specific and can change.
4. Copy `backend/.env.example` to `backend/.env` and set only:

   ```text
   PAPERSCROLL_GEMINI_API_KEY=your_key_here
   PAPERSCROLL_GEMINI_MODEL=gemini-3.8-flash
   ```

5. Never paste the key into chat. `backend/.env` is ignored by `.gitignore`; the key is never embedded in Flutter or sent in a URL.
6. Before the benchmark, explicitly confirm consent to send selected passages—not entire PDFs—from the three approved public arXiv papers. Never select Gemini for confidential, unpublished, personal or restricted papers.

If the free quota is unavailable or returns HTTP 429/402, PaperScroll stops generation and keeps existing/cached reels available. It never enables paid fallback.

## Verify

```powershell
Set-Location 'E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll'
& 'backend\.venv\Scripts\python.exe' -m pytest backend/tests -v

Set-Location 'E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\app'
flutter analyze --no-pub
flutter test --no-pub --reporter expanded --timeout 60s
flutter build web --release
```

## Project map

- `backend/app/providers/`: provider-neutral interface plus Ollama/Gemini and disabled secondary stubs.
- `backend/app/services/context_retriever.py`: deterministic evidence-aware retrieval.
- `backend/app/services/reel_cache.py`: isolated approved-public cache.
- `backend/app/services/generation_pipeline.py`: sequential job orchestration.
- `app/lib/features/create/`: upload, consent, job-state and generated-player UI.
- `schemas/reel.v1.schema.json`: canonical scene-graph contract.
- `fixtures/papers/`: three approved arXiv benchmark PDFs.
- `docs/FREE_AI_PROVIDER_EVALUATION.md`: current official-provider evaluation and restrictions.
- `artifacts/phase3_real/`: genuine failed local-model reports.

No Git commit or push has been performed.
