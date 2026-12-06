# PaperScroll AI Pipeline (Phase 3 / 3B)

The desktop reference pipeline converts a research PDF into a validated `reel.v1` scene graph. Extraction, retrieval, evidence checks, compilation and rendering remain local. In Phase 3B, text understanding may explicitly use local Ollama or consented Gemini Free Tier for approved public papers; provider switching is never automatic.

## Architecture

```text
PDF upload (≤ 20 MB, ≤ 40 pages)
  → pypdf bounded extraction (page-tagged text + sections)
  → deterministic evidence-aware passage retrieval (≤ 14,000 chars)
  → privacy + consent + compatible public-cache checks
  → explicit ModelProvider selection
  → native-schema Call 1: analysis + evidence candidates
  → Deterministic Evidence Verifier (quote/page/number checks; rejects unsupported)
  → native-schema Call 2: narration + scientific storyboard
  → Deterministic Reel Compiler (Storyboard → reel.v1 JSON + canonical JSON Schema)
  → Deterministic Reviewer (grounding, numbers, components, schema; rejection is terminal)
  → Flutter ReelValidator → ReelPlayer
```

## Agent Responsibilities & Prompt Contracts

All logical stages share a single sequential `ModelProvider` instance (`backend/app/providers/base.py`) with environment-configurable bounded context/output, `temperature=0.1`, JSON-only responses, and at most one repair retry. The real low-memory evaluation used `num_ctx=1024`; the provider disables reasoning (`think: false`) and unloads the model after every request (`keep_alive: 0`).

| Stage | Schema | Contract |
|---|---|---|
| Research Analyzer | `ResearchAnalysis` | Extract explicit problem, method, result, limitations, and domain category; return `unknown` if absent. |
| Evidence Extractor | `EvidenceBundle` | Extract 3–6 claims with integer page numbers (`1..page_count`), section name, and verbatim quote. |
| Script Writer | `NarrationScript` | Write 55–75 words (30s) or 110–145 words (60s) across hook, problem, solution, mechanism, result, limitation. |
| Storyboard Director | `Storyboard` | Map segments to allowlisted scientific components, parameters, transitions, camera motion, and `is_illustrative` flags. |
| Reviewer | `ReviewVerdict` | Deterministic checks on verified claims, unknown/unverified references, unsupported numbers, and compiled scenes. |

## Provider Interface

`ModelProvider` (`backend/app/providers/base.py`) exposes `generate_raw(...)` and `generate_structured(..., schema_model, max_retries=1, cancel_check=...)` and records attempted requests plus provider-reported token usage.
- `OllamaProvider` (`backend/app/providers/ollama_provider.py`) communicates sequentially with `http://127.0.0.1:11434/api/chat`.
- `GeminiProvider` (`backend/app/providers/gemini_provider.py`) uses backend-only REST authentication and native response schemas with `gemini-3.8-flash`. It can be selected only after API consent and approved-public visibility checks.
- `GroqProvider` and `WorkersAIProvider` are disabled documentation stubs, not fallback routes.
- `MockModelProvider` supports deterministic unit and API tests and is never presented as real AI generation.

## Evidence & Storyboard Schemas

- **Evidence (`backend/app/schemas/pipeline.py`):** `EvidenceClaim(id, text, page, section, quote, status, confidence, verification_note)` inside `EvidenceBundle`. `verify_evidence_bundle()` rejects claims with out-of-range pages, short/missing quotes, or numbers absent from the source PDF.
- **Storyboard (`backend/app/schemas/storyboard.py`):** `Storyboard(paper_id, title, subtitle, duration_ms, scenes)` where each `StoryboardScene` selects one of the 10 allowlisted scientific components (`neuralNetwork`, `transformerAttention`, `roboticArm`, `algorithmSteps`, `functionGraph`, `barChart`, `flowchart`, `visionPipeline`, `matrixTransform`, `dataFlow`).

## Deterministic Compiler

`compile_storyboard_to_reel()` (`backend/app/services/reel_compiler.py`) allocates continuous millisecond windows across `0..duration_ms`, reserves header (`y < 0.22`) and caption safe zones, sanitizes component parameters to match Flutter `ReelValidator`, attaches bounded `@camera` tracks, and validates the output against `schemas/reel.v1.schema.json`. The Flutter client (`app/lib/data/generation_repository.dart`) runs `ReelValidator.validate()` again before displaying any generated reel.

## Security & Failure Handling

- **Untrusted PDF isolation:** PDF text is stripped of control characters and wrapped in `<UNTRUSTED_PAPER_DATA>` with inner closing tags escaped.
- **Hard limits:** 20 MB max PDF, 40 pages max, 180,000 extracted chars max, 30s extraction timeout, `90s` LLM stage timeout.
- **Typed failures:** Empty, corrupt, encrypted, scanned-image (no text), and oversized PDFs fail cleanly with typed error codes.
- **No arbitrary code execution:** LLMs emit bounded JSON only; never Python, Dart, JavaScript, shell commands, or remote URLs.
- **Cloud gate:** Gemini requires explicit consent, `approved_public` visibility and a backend-only key. Private documents are rejected before any external request.
- **Zero-payment failures:** HTTP 429 becomes `quota_exhausted`; HTTP 402 becomes `billing_required`. Neither can activate billing or another provider.
- **Reviewer gate:** unsupported claims or missing verified evidence become `scientific_verification_failed`; no playable `reel.json` is published.
- **Privacy & deletion:** Backend binds to `127.0.0.1` only; `DELETE /v1/papers/{id}` and `DELETE /v1/jobs/{id}` remove temporary files and artifacts.

## Model Requirements & Measured Performance

- Target hardware: AMD Ryzen 5 5625U, 8 GB RAM, Python 3.12.10 and Ollama 0.40.18.
- Downloaded model: `qwen3:0.6b`, Qwen3 751.63M parameters, GGUF Q4_K_M, 522,662,075 bytes, Apache-2.0. The process-scoped Ollama server used `E:\PaperScroll\ollama_models`; the existing 8B model store was preserved.
- A smoke request at `num_ctx=1024`, output 128, reasoning off and `keep_alive: 0` took 6.265 seconds at 35.64 tokens/s. Observed free physical memory fell to about 255.7 MB. Although the response was JSON, it invented an unsupported scientific concept, so the accuracy benchmark failed.
- `qwen3:1.7b` was not downloaded: the smaller model already exhausted the safe memory margin.

## Real-paper Evaluation (2026-11-28)

| Paper | Source/version/license | Pages / extracted characters | Result | Total time |
|---|---|---:|---|---:|
| Attention Is All You Need | official arXiv `1706.03762` v7, arXiv non-exclusive license | 15 / 39,553 | ResearchAnalysis rejected: 8 missing/invalid fields | 19,281 ms |
| LoRA | official arXiv `2106.09685` v2, arXiv non-exclusive license | 26 / 82,355 | ResearchAnalysis rejected: 7 missing/invalid fields | 15,641 ms |
| FlashAttention | official arXiv `2205.14135` v2, arXiv non-exclusive license | 34 / 107,809 | ResearchAnalysis rejected: 6 missing/invalid fields | 14,890 ms |

All runs stopped at the first semantic/structured gate. Consequently, supported/rejected evidence counts are both zero because no evidence bundle was accepted; narration, storyboard, compiled reel, Flutter runtime validation and paper-derived playback were not reached. For Attention, the 1,848-token prompt was truncated to 514 input tokens at a 1024 context after reserving output capacity. Increasing context was unsafe under the measured RAM pressure.

`generation_report.json` records about 2.2 MB peak memory because it measures Python allocations with `tracemalloc`; it is not a total Ollama/system-memory measurement. The system free-memory low-water mark above is the relevant safety result. Reports and extracted inputs are under `artifacts/phase3_real/qwen3_0_6b/`.

Actual release-Chrome verification selected and uploaded the Attention PDF through Flutter, displayed its real 15-page metadata, started the backend job and reached a sanitized terminal failure. No generated animation was available to play, and no synthetic fixture was counted as a successful paper result.

## Phase 3 Status

Phase 3 is **partially complete**. The extraction, safety, deterministic validation, API, Flutter upload and honest failure paths are implemented and tested. The approved model/hardware combination is not scientifically reliable enough to cross the analysis gate. Evidence quality, narration quality, storyboard quality and dynamic animation quality therefore remain unassessed rather than fabricated.

## Phase 3B Recovery Status

Implemented locally:

- evidence-aware page-passage retrieval instead of a single truncated prompt;
- two combined native-schema calls for compatible providers;
- explicit Ollama/Gemini selection, consent and private-document blocking;
- backend-only key loading from ignored `backend/.env`;
- attempted-request/token measurement and typed quota/billing failures;
- approved-public cache identity including identifier, version, content hash, language, duration, pipeline, model and schema;
- corruption-resistant cache reads and strict private isolation;
- genuine Flutter processing, cache, quota and scientific-failure states.

The current selected cloud candidate is `gemini-3.8-flash`, based on official documentation reviewed 2026-11-28. See `docs/FREE_AI_PROVIDER_EVALUATION.md` for limits, data use, region and deployment terms.

### Phase 3B Real-Paper Benchmark (`gemini-3.5-flash`, `thinkingBudget: 0`, 2026-11-28)

`gemini-3.8-flash` experienced transient `503` high-demand errors and timeouts during evaluation; `gemini-3.5-flash` with `thinkingBudget: 0` completed all three approved public arXiv papers in 2 AI calls each (`artifacts/phase3b_real/BENCHMARK_SUMMARY.json`):

| Paper | Pages / chars | AI calls | Tokens (in / out) | Verified / rejected claims | Total time | Status |
|---|---:|---:|---:|---:|---:|---|
| Attention Is All You Need (`1706.03762` v7) | 15 / 39,553 | 2 | 4,774 / 2,135 | 5 / 0 | 22,875 ms | `ai_generated_reviewed` |
| LoRA (`2106.09685` v2) | 26 / 82,355 | 2 | 7,407 / 2,531 | 3 / 1 | 17,141 ms | `ai_generated_reviewed` |
| FlashAttention (`2205.14135` v2) | 34 / 107,809 | 2 | 5,035 / 2,428 | 5 / 0 | 14,984 ms | `ai_generated_reviewed` |

Re-running *Attention Is All You Need* hit the `approved_public` cache (`cache_hit: true`, `0` AI requests). Real Chrome playback verified `ReelPlayer` and all 5 claims (`docs/screenshots/phase3b_attention_generated_playback.png`). Note: Gemini emitted empty `component_params: {}` on scenes, so `reel_compiler.py` supplied safe component defaults; component-specific parameter population is a straightforward future prompt refinement.

## Long-Term Migration Path (Cloud Prototype → On-Device & Research-Specific Models)

PaperScroll is intentionally designed so the temporary free-tier Gemini adapter can be replaced without changing the renderer, schemas, or user-facing reel player:

1. **Phase 3B (Current Prototype):** Provider-independent `ModelProvider` interface with `GeminiProvider` (`gemini-3.8-flash`) for explicitly consented `approved_public` papers only, `PublicReelCache` with DOI/arXiv/version/hash duplicate detection and strict private isolation, `CloudQuotaGuard` daily/per-client request budgets, and `PersistentDeferredQueue` for quota exhaustion.
2. **Phase 4 (On-Device Mobile Inference):** Implement an Android Kotlin `LiteRT-LM` provider adapter using compatible quantized open-weight models (e.g., Gemma / Qwen quantized) so private user PDFs are processed 100% on-device with zero external transmission.
3. **Phase 5–6 (Offline Voice/Export & Optional Secured Free Cloud):** Add offline TTS + MediaCodec MP4 export, and optionally enable Cloudflare Workers AI Free / Groq behind server-side quotas and explicit consent.
4. **Long-Term (Research-Specific Local Models):** Replace general-purpose LLMs with compact, domain-tuned scientific extraction and storyboard models producing the exact same `AnalysisAndEvidence` and `ScriptAndStoryboard` schemas, while keeping deterministic `reel.v1` compilation and `CustomPainter` rendering on-device.

Phase 4, voice, export and cloud integration were not started in this evaluation.

## Phase 4A scientific gate

The active contract is `pipeline 4a.1`, `storyboard.2`, `reel.v1`, `scientific.2`.

- `ComponentParams` is a strict flat schema. Each component has required fields; the compiler copies validated values and does not synthesize research values.
- Evidence rejection is preserved in the artifact. Claim numbers must occur in their own quote and the quote must match the cited page.
- The reviewer operates on linked claims: every scene needs verified evidence, final numbers/charts must be supported by those claims, rejected text may not survive, and a limitation/scope scene is mandatory.
- Successful deterministic review produces `machine_validated`, never `human_reviewed`.
- Cache lookup compares all scientific policy/schema versions and ignores historical entries without deleting them.

The three Phase 3B reels do not pass this new gate. The first external Phase 4A run failed strict storyboard parameters after one repair; the next safe evidence-reuse request returned HTTP 503. No hardened reel is currently accepted.
