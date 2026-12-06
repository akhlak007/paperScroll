# PaperScroll progress

## Phase 1 — completed 2026-11-27

### Environment inspected

- Windows 11 Home 64-bit, version 10.0.26300.
- AMD Ryzen 5 5625U: 6 cores / 12 logical processors.
- 8 GB installed RAM (7.34 GB visible); 1.14 GB free at inspection time.
- Integrated AMD Radeon graphics; Windows reported 0.5 GB adapter RAM.
- Free storage: C: 14.74 GB, D: 130.45 GB, E: 96.28 GB.
- Flutter 3.47.0 stable, Dart 3.13.0, Java 17.0.20.1 and Python 3.12.10.
- Android SDK 36 is present at `C:\Users\HP\AppData\Local\Android\sdk`, but Android command-line tools are missing, license status is unknown and `adb` is not on `PATH`.
- Windows, Chrome and Edge targets were available. No Android emulator was run.
- The supplied folder was not a Git repository. No commit or push was attempted.

### Implemented

- Flutter project at `app/` for Android, web and Windows.
- Pure Dart `reel.v1` domain model and bounded validator.
- Validator checks schema version, exact allowed keys and object shapes, field types, continuous scene coverage, unique IDs, known claim/track references, object and keyframe limits, finite values, structured point/graph arrays, property-specific track bounds, normalized coordinates, allowed object/property/easing sets, caption bounds, unsafe keys, remote/data/javascript URLs and executable data.
- Reusable `CustomPainter` engine for circle, rectangle, line, arrow, normalized path, text, graph and group boundary objects.
- Shared deterministic timeline with position, opacity, scale, rotation and highlight tracks; linear and eased interpolation; fade transitions and synchronized captions.
- Stateful playback with pause, seek and replay. Controllers stop when inactive and are disposed with their page.
- Responsive vertical feed with three visibly labelled synthetic demonstrations:
  1. Neural signal flow.
  2. Sense/plan/action flow and moving object.
  3. Illustrative evidence curves and fixture warning.
- Desktop editorial layout inspired by the supplied reference without copying its fake counts, timings, sources or functionality.
- Canonical schema at `schemas/reel.v1.schema.json`.

### Verification results

Commands were run from `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\app`.

| Command/check | Actual result |
|---|---|
| `dart format lib test` | Completed; final sources formatted. |
| `flutter analyze` | `No issues found!` in 9.3 seconds on the final post-review run. |
| `flutter test --reporter expanded` | 14 tests passed in about 4 seconds on the final post-review run. |
| `flutter build web --release` | Final rebuild succeeded in 95.0 seconds; output `app/build/web`. Wasm dry run succeeded. |
| Local HTTP execution | `python -m http.server 8765 --directory build/web`; request returned HTTP 200. |
| Chrome release execution | Installed Chrome rendered the local release build and wrote screenshots. |

Test coverage includes all three fixture files, malformed/rejected data, remote URL rejection, type-confused objects, malformed point/graph arrays, unknown fields, non-finite and out-of-range object/track values, interpolation and clamping, caption/scene seeking, deterministic easing, rasterized `CustomPainter` output, pause/seek/replay, observed controller lifecycle, reduced-motion behavior and 390×844 plus 1200×800 responsive layouts.

The initial test run found an 800px desktop breakpoint overflow and a missing `Material` ancestor for the slider. Root causes were reproduced and corrected. A lifecycle assertion also assumed an off-screen PageView stayed mounted; Flutter actually disposes it, so the final test verifies the single active page and disposal of the previous page. The complete suite passed after those changes.

An independent read-only review then identified validator type-confusion/structured-array gaps, missing property-specific track bounds, an invisible reduced-motion start frame, and lifecycle tests that did not observe controller state. The validator and JSON schema were hardened, reduced motion now selects a meaningful static frame and disables Play, controller state is observed in tests, and dependency constraints are exact. Targeted tests and the full 14-test suite passed after these corrections.

The independent post-fix re-review found no remaining Critical or Important issues. Its fresh commands also passed: `flutter analyze` reported no issues in 7.4s, all 14 tests passed in about 4s, and a separate release web build succeeded in 107.4s with the Wasm dry run successful.

### Outputs

- Web release: `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\app\build\web`
- Desktop screenshot: `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\docs\screenshots\phase1_desktop.png`
- Compact responsive screenshot (500×900): `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\docs\screenshots\phase1_compact.png`
- Compact headless-Chrome capture: `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\docs\screenshots\phase1_mobile.png`

The 390px Chrome-on-Windows headless capture is horizontally cropped because Chrome enforces a larger minimum content viewport than the requested screenshot width. It is retained as an honest execution artifact, not used as proof of perfect mobile framing. Flutter's native widget test at 390×844 passed without overflow. Physical mobile/browser visual QA remains pending.

### Known limitations and blockers

- Phase 1 fixtures are engine demonstrations, not paper-derived reels. There is no PDF extraction, AI, narration, persistence, export, feed backend or library yet.
- The renderer supports the v1 primitive set, but advanced reusable scientific components and richer group transforms belong to Phase 2.
- Reduced-motion holds a reel at a meaningful static mid-scene frame and disables Play; a user-facing preference remains Phase 2 work.
- No audio clock exists yet; the deterministic animation clock is the single source of truth until narration work.
- Android build/device verification is blocked by missing SDK command-line tools and unresolved Android licenses. Per owner direction this is deferred.
- No physical phone, touchscreen or assistive-technology test was available.
- Windows desktop was compiled indirectly through analysis/tests but the actual execution target used for this phase was the release web build in Chrome.

### Phase 2 readiness

Ready for Phase 2 after explicit owner instruction. The domain model and renderer are independent of feed UI and model providers, and the validated repository boundary can later accept generated scene graphs. Phase 2 should extend motion components, accessibility, persistence, local library/search/settings and three richer fixture animations without introducing PDF or AI processing early.

## Phase 2 — completed 2026-11-28

### Implemented

- Preserved the Phase 1 feed, controls, captions, reduced-motion behavior, validation boundary and backwards-compatible `reel.v1` loading.
- Added hierarchical groups with inherited transforms, maximum depth four, cycle rejection, object-relative placement, anchors, layers and group clipping.
- Added polygons, cubic curves, dashed paths, optional arrowheads, progressive drawing, moving path particles, mathematical symbols and animated numeric labels.
- Added bounded camera pan/zoom tracks and `fade`, `slideUp` and `zoom` scene transitions.
- Added ten parameter-driven components: neural network, transformer attention, robotic arm, algorithm steps, function graph, bar chart, flowchart, vision pipeline, matrix transform and interconnected data flow.
- Reworked canvas animation to use the controller as the `CustomPainter` repaint listener. The full player widget no longer rebuilds for each canvas tick; controls listen separately.
- Limited `saveLayer` to partial scene fades, bounded recursive traversal and paired every canvas `save` / `restore`.
- Added five multi-scene synthetic demonstrations. `algorithm_lens.reel.json` is a coherent 30-second composition combining vision, matrix, algorithm and data-flow components with an explicit limitation scene.
- Extended the canonical JSON schema additively. Existing Phase 1 reel files need no migration.
- Added valid and intentionally invalid example JSON plus `docs/ANIMATION_ENGINE.md`.
- Added a local Chrome DevTools frame probe; no dependency or hosted service was added.

### Final verification results

Commands ran from `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\app` unless noted.

| Command/check | Actual result |
|---|---|
| `dart format lib test` | Completed; final sources formatted. |
| `flutter analyze` | `No issues found!` in 8.5 seconds on the final post-review run. |
| `flutter test --reporter expanded --timeout 60s` | 28 tests passed in about 7 seconds on the final post-review run. |
| CPU painter benchmark | 240 complex-reel frames in 304 ms; average 1267.1 µs (1.267 ms) per picture-command frame on the final run. |
| `flutter build web --release` | Final post-review build succeeded in 106.8 seconds; Wasm dry run succeeded. |
| Local release execution | HTTP 200; Chrome loaded all five fixture assets and produced distinct screenshots. |
| Chrome frame probe | 180 `requestAnimationFrame` intervals: 16.666 ms average, 16.7 ms p50/p95, 16.8 ms max, 0 above 20 ms. |

The CPU number measures Dart/Flutter picture-command construction, not raster/GPU cost. The Chrome sample is a desktop release-browser observation on this laptop. Neither is a physical Android performance claim.

Tests cover Phase 1 compatibility, all five fixtures, all ten component types, cyclic/deep hierarchy rejection, typed and bounded component parameters, primitive type confusion, path/dash amplification limits, negative offsets, relative-reference cycles and coordinate spaces, exact cubic curves, camera bounds, nested group rendering, clipping, path progress, sequential/parallel tracks, scene transitions, caption-safe layout, responsive layouts, reduced motion, repeated feed scrolling and observed controller lifecycle.

An independent review initially found that some malformed component/primitive parameters and unbounded path data could pass validation, runtime/schema offsets differed, and `relative_to` was not chain-aware. The final validator now enforces component-specific parameter contracts, finite flat arrays, primitive types, exact curve shape and path/dash caps. Relative references must share a coordinate space, are cycle-checked, and follow animated/chained positions. Equal-layer objects use JSON order as a deterministic tiebreaker. The focused regression tests and complete 28-test suite passed after these corrections.

### Phase 2 outputs

- Engine guide: `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\docs\ANIMATION_ENGINE.md`
- Valid example: `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\fixtures\reel.v1.valid.example.json`
- Invalid example: `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\fixtures\reel.v1.invalid.example.json`
- Web release: `E:\PaperScroll\PaperScroll_Starter_Kit\PaperScroll\app\build\web`
- Screenshots: `docs\screenshots\phase2_reel_1.png` through `phase2_reel_5.png`

### Known limitations and blockers

- No TeX layout engine; mathematical symbols use bounded text.
- Curves support one cubic segment per object; complex paths use multiple objects.
- Camera is bounded 2D pan/zoom, not a 3D camera.
- Browser and CPU observations do not replace physical Android GPU, thermal, battery, memory or accessibility measurements.
- Android toolchain command-line tools/licenses remain unresolved by owner direction.
- PDF extraction, AI/LLM integration, voice, persistence, cloud, authentication and media export remain intentionally unimplemented.
- The existing non-fatal transitive Cupertino font warning remains during web tree-shaking; Material icons render in the release captures.

### Phase 3 readiness

The validated engine is ready to accept deterministic storyboards from a future local reference pipeline. Phase 3 can add local PDF extraction and the desktop reference pipeline without changing renderer APIs. It should first choose a rights-cleared test PDF and keep generated claims/evidence separate from scene composition.

## Phase 3 — partially complete 2026-11-28

### Implemented

- Added a localhost-only FastAPI reference backend for bounded PDF upload/extraction, sequential model stages, deterministic evidence verification, storyboard compilation, canonical JSON Schema validation, cancellation, deletion and artifact reporting.
- Added a provider boundary with deterministic mock tests and an Ollama implementation restricted to loopback HTTP. Requests use one model at a time, `think: false`, bounded output/context/timeouts, one repair attempt and `keep_alive: 0`.
- Added a responsive Flutter Create flow with real file selection, upload metadata, generation stages, cancellation, deletion, terminal errors and generated-reel validation before player entry.
- Corrected PDF title inference for wrapped titles and arXiv attribution banners; added a regression test.
- Sanitized final structured-output validation errors so subsequent API/UI responses do not echo raw model output.
- Corrected storyboard prompt examples to use validator-compatible `visionPipeline` and `dataFlow` parameters.
- Added a reproducible real-paper runner and a Chrome DevTools upload/failure probe.

### Approved model and hardware observations

- `qwen3:0.6b` was downloaded to `E:\PaperScroll\ollama_models`; on-disk bytes: 522,662,075. Ollama reported Qwen3, 751.63M parameters, GGUF Q4_K_M, Apache-2.0.
- The existing `qwen3:8b` under `C:\Users\HP\.ollama\models` was preserved.
- Before the benchmark, available physical memory was 1,163.34 MB. A bounded smoke request (`num_ctx=1024`, output 128, reasoning off) reduced observed free memory to approximately 255.7 MB; it took 6.265 seconds and generated at 35.64 tokens/s. Its JSON was syntactically valid but invented an unsupported concept about “uncertainty in attention weights,” so the scientific-accuracy gate failed.
- `qwen3:1.7b` was not downloaded or run: the smaller model already left too little safety margin on this 8 GB machine. No system settings or pagefile were changed.

### Real-paper evaluation

All papers came from official arXiv PDF endpoints and use the arXiv non-exclusive distribution license. The PDFs are private evaluation fixtures; no original figure is reused by the generated application.

| Paper | Version | Pages / bounded extracted characters | `qwen3:0.6b` result | Wall time | Downstream artifacts |
|---|---:|---:|---|---:|---|
| Attention Is All You Need (`1706.03762`) | v7 | 15 / 39,553 | Failed `ResearchAnalysis` schema/accuracy gate (8 missing or invalid fields) | 19,281 ms | No evidence, script, storyboard or reel |
| LoRA (`2106.09685`) | v2 | 26 / 82,355 | Failed `ResearchAnalysis` schema/accuracy gate (7 missing or invalid fields) | 15,641 ms | No evidence, script, storyboard or reel |
| FlashAttention (`2205.14135`) | v2 | 34 / 107,809 | Failed `ResearchAnalysis` schema/accuracy gate (6 missing or invalid fields) | 14,890 ms | No evidence, script, storyboard or reel |

The 1024-token context was intentionally conservative. For Attention, Ollama reported that the 1,848-token prompt was truncated to 514 input tokens to reserve output capacity. Raising context enough to process the paper safely was not justified with the measured memory margin. The reports' `peak_memory_mb` values (about 2.2 MB) are Python `tracemalloc` allocations only and are not total Ollama/system RAM. The smoke-test free-memory low-water mark is the meaningful safety observation.

### Final verification results

| Command/check | Actual result |
|---|---|
| `backend\.venv\Scripts\python.exe -m pytest backend/tests` | Final rerun: 11 tests passed in 3.17 seconds; one Starlette `TestClient` deprecation warning. Plain system Python is intentionally not provisioned with backend packages and fails collection until dependencies are installed or the project venv is used. |
| `flutter analyze --no-pub` | `No issues found!` in 105.8 seconds. |
| `flutter test --no-pub --reporter expanded --timeout 60s` | 29 tests passed in about 9 seconds. The rendering benchmark sampled 240 frames in 495 ms (2,065.6 µs average picture-command time). |
| `flutter build web --release` | Succeeded in 135.9 seconds; Wasm dry run succeeded. The existing non-fatal Cupertino font warning remained. |
| Actual Chrome execution | Release build loaded; the real Attention PDF was selected and uploaded through Flutter; extraction metadata appeared; generation reached a genuine terminal failure with a sanitized schema error. Screenshot captured. |
| Real-paper playback | Not performed because no model output passed the analysis gate and therefore no generated reel existed. Synthetic fixtures were not counted as paper-generation success. |

Tests cover API upload/jobs/cancellation/deletion, local-only provider security, PDF limits/errors/title inference, prompt-injection escaping, evidence verification, compiler validation, Flutter upload UI, schema/timeline/rendering/playback controls, responsive layouts and visible-reel lifecycle.

### Outputs and blockers

- Evaluation PDFs: `fixtures/papers/`
- Real reports/extracted inputs: `artifacts/phase3_real/qwen3_0_6b/`
- Browser screenshot: `docs/screenshots/phase3_attention_failed.png`
- Web release: `app/build/web`

Phase 3 is not complete. The pipeline and truthful failure path work, but the approved 0.6B model is not reliable enough for scientific education at the safe context size, and this laptop did not have enough free memory to justify the approved 1.7B model. Evidence quality, narration, storyboard quality, dynamic paper-specific animation, Flutter playback of a generated reel and human scientific review remain unmeasured because the analysis gate correctly stopped processing. Phase 4, voice, export and cloud work were not started. No Git commit or push was made.

## Phase 3B — Free Hybrid AI Recovery (foundation verified; benchmark pending key) 2026-11-28

### Implemented

- Root-cause investigation and official free-tier provider evaluation documented in `docs/FREE_AI_PROVIDER_EVALUATION.md`.
- Updated `GeminiProvider` to `gemini-3.8-flash` (native `responseSchema`, `x-goog-api-key` header, `429` quota-exhausted handling with zero paid fallback, token/request accounting including failed HTTP calls).
- Enforced strict schemas (`extra="forbid"`), single-worker inference serialization, corrupt-cache hardening, and terminal failure on reviewer rejection (`failed_scientific_verification`).
- Added evidence-aware passage retrieval (`context_retriever.py`), 2-call combined structured stages (`combined_agents.py`), and `approved_public`-only caching (`reel_cache.py`) with canonical DOI/arXiv duplicate-paper detection and private-upload isolation.
- Added persistent daily/per-client cloud quota budgeting and `429` cooldown (`quota_guard.py`) plus optional disk-backed deferred generation queue (`persistent_queue.py`, `GET /v1/jobs/queue`) for free-quota exhaustion.
- Documented the long-term migration path from temporary cloud inference to on-device LiteRT-LM and research-specific local models in `docs/AI_PIPELINE.md`.
- Updated Flutter Create Reel UI with explicit provider selection, public-paper & cloud-consent checkboxes, and genuine error/cache/verification states.

### Verification results

- Backend `pytest backend/tests -v`: 18 tests passed.
- Flutter `flutter analyze --no-pub`: `No issues found!`.
- Flutter `flutter test --no-pub`: 31 tests passed (including consent/missing-key/quota/cache UI tests).
- Release web build (`app/build/web`): completed cleanly.
- Actual Chrome verification (`tools/phase3b_browser_probe.mjs`): uploaded `attention_is_all_you_need_1706.03762.pdf`, selected `Gemini Free Tier`, checked both public-paper and cloud-consent boxes, and verified the sanitized missing-key error (`FormatException: Gemini is not configured. Add a free-tier key only to backend/.env.`). Screenshot: `docs/screenshots/phase3b_cloud_consent_missing_key.png`.

### Real-paper Phase 3B benchmark (`gemini-3.5-flash`, `thinkingBudget: 0`)

- Initial attempts with `gemini-3.8-flash` hit transient `503` high-demand errors and 60s timeouts; `gemini-2.5-flash` returned `404` for new keys. Switching to `gemini-3.5-flash` with `thinkingBudget: 0` succeeded across all three approved public arXiv papers (`artifacts/phase3b_real/BENCHMARK_SUMMARY.json`):

| Paper | Version | Pages / chars | AI calls | Tokens (in / out) | Claims (verified / rejected) | Total time | Result |
|---|---|---:|---:|---:|---:|---:|---|
| Attention Is All You Need (`1706.03762`) | v7 | 15 / 39,553 | 2 | 4,774 / 2,135 | 5 / 0 | 22,875 ms | `completed` (`ai_generated_reviewed`) |
| LoRA (`2106.09685`) | v2 | 26 / 82,355 | 2 | 7,407 / 2,531 | 3 / 1 | 17,141 ms | `completed` (`ai_generated_reviewed`) |
| FlashAttention (`2205.14135`) | v2 | 34 / 107,809 | 2 | 5,035 / 2,428 | 5 / 0 | 14,984 ms | `completed` (`ai_generated_reviewed`) |

- **Cache hit verification**: Re-running *Attention Is All You Need* with `approved_public` returned `cache_hit: true` with `0` AI requests.
- **End-to-end Chrome playback**: Real Chrome upload of `attention_is_all_you_need_1706.03762.pdf` through the Flutter release web UI initially caught a compiler normalization bug (`corner_radius`/`font_size` > 1). Fixed in `reel_compiler.py` (`0.035`, `0.024–0.042`), recompiled all 3 reels, re-verified `18/18` backend tests, and confirmed real `ReelPlayer` playback + 5 verified claims in Chrome (`docs/screenshots/phase3b_attention_generated_playback.png`).
- **Phase 3 / 3B status**: **Complete** for the desktop hybrid reference pipeline. Phase 4 (Android on-device LiteRT-LM), voice synthesis, MP4 export, and cloud deployment remain unstarted.

## Phase 4A — scientific quality hardening (implemented; acceptance blocked) 2026-11-28

### Implemented

- Replaced free-form storyboard component dictionaries with strict component-specific Pydantic parameters. All ten scientific components require meaningful fields; empty parameters fail validation.
- Removed compiler-generated scientific defaults. Added evidence-value labels for charts and paper-specific labels for neural, attention, robotic, function, vision, matrix, and data-flow components.
- Updated the canonical JSON Schema and Flutter validator to enforce the same parameter contract. Fixed the former compiler/Flutter mismatch where `dataFlow.nodes` was emitted as labels but Flutter expected an integer.
- Improved the scientific renderer with layer/stage/node labels, attention Q/K/V labels, chart value labels, matrix comparison labels, and actual progressive draw tracks for `motion_focus=draw`.
- Strengthened evidence verification: claim numbers must occur in the cited quote; exact/strong page match and claim/quote alignment are required; rejected claims remain auditable.
- Strengthened final review: every scene needs verified linked evidence; scene/chart numbers are checked against those linked claims; rejected-claim leakage and missing limitation/scope scenes fail the job.
- Replaced misleading `ai_generated_reviewed` with `ai_generated`, `machine_validated`, `human_reviewed`, and `verification_failed`. No current generated reel is labelled human-reviewed.
- Versioned cache identity by paper/version/hash, duration/language, pipeline, model, storyboard schema, animation schema, and verification policy. Stale files are preserved but ignored.
- Improved one-repair feedback to include exact validation messages. Preserved serial inference, consent, free quota guard, private-paper block, no paid fallback, and backend-only key storage.

### Actual verification

| Check | Result |
|---|---|
| Backend suite | 32 passed, one Starlette/AnyIO deprecation warning, 8.26s on the final run. All previous 18 tests remain covered. |
| Flutter analysis | No issues found, 11.7s on the final run. |
| Flutter suite | 32 passed in about 12s on the final run. Painter sample: 240 frames / 581 ms / 2,422.8 µs average picture-command time. |
| Flutter web release | Built `app/build/web` in 165.5s. Wasm dry run succeeded; the pre-existing non-fatal Cupertino icon-font warning remains. |
| Source-PDF audit | Re-extracted all three PDFs and checked Attention BLEU/head conditions, LoRA reductions/throughput/language caveat, and FlashAttention speedup/recompute/CUDA/hardware conditions. Detailed findings: `docs/SCIENTIFIC_QUALITY_CHECKLIST.md`. |

### Genuine benchmark failures and blocker

- Fresh Attention `4a.1/storyboard.2/scientific.2` run: analysis/evidence succeeded, but storyboard scenes 4 and 5 remained invalid after the one repair. Error: `malformed_model_output`; 3 AI requests; no reel/cache entry.
- After improving repair detail, a safe run reused Phase 3B analysis/evidence and re-verified it against the PDF. Gemini returned HTTP 503; 1 AI request; no reel.
- Existing Phase 3B reels fail the new policy because their generated `component_params` were empty and multiple final statements were not linked to the evidence that actually supports them. They remain historical, playable artifacts only.
- The existing per-client guard records 13/16 requests used for 2026-11-28. No ledger reset, key rotation, billing, or repeated retry was used. Three-paper Phase 4A playback/screenshots therefore remain blocked until quota/provider capacity permits a truthful rerun.
- Phase 4B Android inspection and Phase 4C mobile inference have not started because Phase 4A has not passed.
