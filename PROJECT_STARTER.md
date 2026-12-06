# PaperScroll — Project Starter
> Understand the core idea of a research paper through an original animated reel. Pair with BUILD_PROMPT.md; that file is authoritative for exact contracts and acceptance gates.

## 1. PRD
**Pitch:** Scroll scientific animated explainers, or turn a research PDF into a private 30–60 second 2D reel automatically. Research Reels + Paper-to-Reel AI + source-backed learning. Not a paper republisher, not a general text-to-video generator.

**Users:** university students, curious beginners, developers and researchers who want a quick introduction before reading. Android-first. English first; Bangla captions/narration are a later tested extension. Three use cases: a student scrolls AI papers between classes; a learner uploads an open paper to understand the method; a researcher requests an explainer and chooses whether to submit it for review.

**Problem:** papers are difficult for newcomers; existing explainers do not cover every paper. AlphaXiv Scroll is a user-supplied inspiration, not a verified competitor feature inventory. Differentiation hypothesis: user-initiated generation, local privacy, reusable animation, evidence and learning checks. Validate with users, not novelty claims.

**Core flow:** 1. Open feed without login. 2. Choose Create and PDF/link. 3. Choose length and compatible free processing mode. 4. Wait for genuine stages and watch original motion with captions/voice. 5. Check evidence, save privately or export when supported. 6. Optionally submit a public rights-cleared paper for human approval later.

**Must-have**
- [ ] Vertical Feed, Explore, Create, Generation, Reel Detail, Library, Settings.
- [ ] PDF-to-validated original scene graph, local AI and clear failure states.
- [ ] 30/60s core explanation, problem/method/result/limitation, source links and evidence.
- [ ] Audio where offline supported, timed captions, save/delete and optional actual MP4 export.
- [ ] Free-only local-first defaults, opt-in models, cache and no mandatory account/card.
- [ ] Founder-reviewed content and no automatic public upload.
**Should-have**
- [ ] Free cloud fallback if no-card and secured; optional glossary/quiz; Bangla after voice/model evaluation.
- [ ] Optional creator submission/review and public sharing after pilot.
**Out of scope:** open video uploads, paid AI APIs, unlimited cloud, social DMs, payments, ads, all science fields, OCR, unrestricted AI code, iOS release initially, full paper comprehension in 30s, automatic publication.

**Pilot goals (ASSUMPTION):** 5 reviewed seed reels before demo, 30 before beta, 10–20 student testers, at least 80% can identify problem and method in short quiz (target, not measured), collect failures and median/p95 processing time per device. Prioritize accurate concept comprehension over speed. No 30s generation promise; video duration and generation latency are separate.

## 2. Architecture
`Flutter UI → Riverpod → repository → PDF extractor → local model OR consented free cloud → evidence + storyboard → validated scene graph → CustomPainter + audio clock → private library / optional MP4`.

### Engineering decisions
| Decision | Why / fallback |
|---|---|
| Local-first Android | avoids recurring API fees; low-end devices can still watch seed content |
| Declarative scene graph | safe, reusable scientific motion; no LLM code execution |
| One model with multiple logical roles | reduces memory/latency; agents need not run separately |
| Static approved catalog | no mandatory database/account or server video bills |
| Optional cloud only | unsupported phones may use capped free quota with consent; if unavailable disable generation, not feed |
| Native export separate | real-time animation is not MP4; export only on tested devices |
| Desktop Python reference | founder content/testing; phone not dependent on laptop running |

### Agent responsibilities and prompts
Every agent receives untrusted paper text delimited as data, schema, budget, and task only. No tool calls or network access from model. Return JSON only; validate and retry once, otherwise fail. Keep prompts versioned in app assets or shared schemas; evidence text not in logs.
| Logical agent | Input → output | Prompt contract / guard |
|---|---|---|
| Analyzer | selected page text → problem, method, results, limitations | Extract only explicit information. If absent return unknown. Distinguish author claims from established facts. |
| Evidence | analysis + pages → claim IDs, exact quotes, page/section | Every claim must have supporting excerpt. Do not fabricate a page number. |
| Script | verified claims + duration → short narration | Plain English, explain one mechanism, qualify results and limitation. No new claims. |
| Director | script → ordered scenes | For each narration segment choose what moves and why; show mechanism rather than decorative motion. |
| Visual/Motion | scenes + allowed primitives → reel JSON | Compose only allowlisted objects/tracks. Respect safe zones and scene time. No executable code, external assets or invented charts. |
| Reviewer | claims, page text, scene graph → pass/flags | Flag contradictory values, unsupported conclusions, misleading diagrams. Never assert absolute accuracy. |
| Narrator (deterministic) | approved script → measured audio/captions | Use installed offline TTS or caption-only. No voice cloning. |
| Composer (deterministic) | validated graph + audio → playback/export | Shared clock, validate media, fail on missing files. |

On mobile combine analyzer/evidence and script/director where measured beneficial; avoid multiple full-paper prompts. Start with AI/ML text-based papers. Chunk by section, preserve page index and model context; no unsupported equations guessed from missing figures.

### Data, API and layout
Tables: `papers`, `jobs`, `reels`, `saved`, `settings`; private file storage. Contract `schemas/reel.v1.schema.json`; fields, state machine and limits in BUILD_PROMPT.md §1/3. Public `GET /catalog.json`, local `GET /health`, optional `POST /v1/storyboard`; service interfaces named in BUILD_PROMPT.md. No public upload endpoint initially. Folder tree follows BUILD_PROMPT.md §8. Never diverge without updating both docs.

### Stack and free plan
| Component | Tool | Default status |
|---|---|---|
| UI / rendering | Flutter, Dart, CustomPainter, Riverpod, GoRouter | free local |
| PDF | verified Android PDFBox candidate; pypdf desktop | open source; check license/maintenance |
| AI | LiteRT-LM + compatible quantized Gemma/Qwen; Ollama desktop | no API fee; model terms/hardware vary |
| TTS | installed offline Android TTS; Kokoro desktop | no API fee; voice availability varies |
| Storage | sqflite + app-private files | local |
| Export | MediaCodec/MediaMuxer; FFmpeg desktop | local; verify codec/license |
| Reference renderer | Manim Community | desktop only |
| Public catalog | bundled assets; optional Cloudflare Pages | limited free tier, no custom domain |
| Cloud inference | optional Cloudflare Workers AI Free | disabled until verified |
| Optional accounts | Supabase Free | deferred; no paid SMS or auth service |

**Strict cost policy:** no card even for trial; no paid cloud plan, automatic upgrade or paid fallback. No account required for app local use. Existing device, data/electricity, and owner time are not free resources. Cloudflare Workers AI documentation lists 10,000 neurons/day on free plan; tokens/model determine usage. Set global admission cap (initial proposal 5 public jobs/day and one per user/day, lower if benchmark requires), max context/output, max one repair, stop at 80% measured quota; provider free plan is final guard. Never assume request counts map directly to neurons. Do not deploy if quota measurement or no-card setup is unavailable. Public cloud requires secure tokens and abuse control, not APK API keys. No payment method. If provider asks for one, skip service. Cloud Gemini is not default: some free-tier content can be used for product improvement; never send confidential papers. Free plan limits/terms can change. Verify actual account signup in Bangladesh before enabling; not tested by this document.

**Distribution:** signed Android APK via owner-approved trusted free hosting/release channel, with checksum, version and installation instructions; user may need to allow installation. Play Store registration is outside the zero-payment plan. iOS distribution deferred. Local development and bundled seed catalog can function with no hosted service. Public availability of free host not guaranteed forever.

### Quality and security gates
- Evidence matching and numeric checks are necessary but not sufficient; label AI drafts. Human approval before feed publication. Avoid copyrighted figures by default, verify licenses and attribution for any reused asset; source link alone is not permission. No rehosting alphaXiv scripts/videos.
- Device benchmarks: cold/warm model load, extraction, inference, validation, narration, export, peak RAM, thermal/battery observations; test on low/mid/high hardware if available. Report median/p95 only when adequate sample count; otherwise individual measurements. Disable unsupported offline generation rather than crash.
- PDF private by default, local processing, no analytics. Cloud explicit consent per paper and public text only. Delete local jobs/files; model download checksum. Cloud credentials server-side. Quotas and rate limits enforced server-side; no open unauthenticated inference endpoint.

## 3. Design
Reference: `docs/assets/ui_reference.png` (concept image, not verified content). It contains illustrative paper IDs, likes, model size and timing; do not copy these as facts. Actual default max PDF 20 MB, not image's 50 MB. Do not copy its percentages or generation time. Use real data only.

**Visual direction:** minimalist research editorial style; dark immersive reel, light utility screens, no excessive gradients/glass effects. Palette ink #101820, surface #F7F8F6, teal #087F78, accent #61E4D2, muted #65717A, warning #A65B14. Use system sans (Roboto Android); headline 26–30sp, body 15–16sp, captions 14–16sp; support text scaling, high contrast and reduced motion. 48dp minimum tap target. Safe area excludes bottom nav and caption bar. Use one dominant illustration per scene; avoid clutter.

| Screen | Layout and states |
|---|---|
| Feed | dark full-screen motion, top topics, side Save/Share, bottom source, captions, navigation Feed/Explore/Create/Library. Loading, empty, offline and error states. |
| Explore | search/category chips, list of approved papers, no fake counts |
| Create | light PDF picker or arXiv link, duration, compatible processing mode, privacy notice, model download size; disabled reason if unavailable |
| Generation | stage list, indeterminate indicator when progress unknown, cancel/retry; genuine state only |
| Reel Detail | player, pause/seek, key takeaway, evidence, limitations, Read paper, Save privately, export if supported |
| Library | saved/generated filters, search, delete confirmation, offline badges |
| Settings | local model, offline voice, captions, mode, storage clear, licenses |
| Creator Review | optional later: submit permission and license, pending/approved/rejected, report/takedown |

Screen flow: Feed → Explore or Create → Generation → Reel Detail → Library. Settings from Library. No forced onboarding/login. Public submission explicit and optional. Persist theme, captions and mute locally. Do not sync private data.

## 4. Rules
Use compatible pinned packages; record versions/licenses. Prefer small testable modules and dependency injection. No dependency with required billing. Use flutter analyze, flutter test, device integration tests, pytest for desktop, and Worker tests only if enabled. Do not claim a test passed without its output. Codex is sole coding agent for repo consistency; GPT/Claude are optional manual reviewers/content helpers. Owner approves installs, deployment, credentials and commits. No destructive cleanup, no fabricated results, no copying competitor media, no arbitrary LLM code, no secret logging. Use typed errors, stage cancellation, bounded queues and validated data. Keep all processing local by default.

### Coding-agent work allocation
| Role | Who / deliverable |
|---|---|
| Product/architecture | Owner + Codex planning: requirements and gates; update docs only after approval |
| Flutter engineer | Codex: renderer, UI, Riverpod and local storage |
| AI/backend engineer | Codex: native bridge, local model adapters, Python reference, optional Worker |
| Scientific animation engineer | Codex: scene schema, primitives, timeline, layout tests |
| Voice/media engineer | Codex: offline TTS and measured timing, native export |
| QA/security | Codex in separate review pass: tests, adversarial PDFs, permissions, quota and privacy |
| Founder content | Owner + manual GPT/Claude within available limits: research, draft scripts, review; publish approved catalog only |

## 5. Phases
1. Environment + runnable offline Flutter seed feed, validated renderer.
2. Motion components, timeline, accessibility, local library/search/settings.
3. Local PDF and desktop reference pipeline, one actual paper-to-reel test.
4. Android local LLM, genuine generation flow and device benchmark.
5. Offline narration, captions and optional native MP4 export.
6. Optional secured free cloud adapter; only after no-card and terms checks.
7. Reviewed catalog, beta distribution, weak-phone checks, optional glossary/quiz.
8. Learner pilot and optional moderated creator submissions after gates.

**Content cold start:** create five tested reels on AI/ML fundamentals and recent open-license papers; expand to 30 reviewed reels before beta. Do not manufacture citations. Export selected founder reels for free organic social posts; direct viewers to trusted APK/catalog. Invite students and research clubs; measure comprehension and retention, not fake engagement. Users can generate privately from day one once phase 4 passes; public submissions later. Cache approved public versions only. No paid promotion.

## 6. Memory
**Confirmed:** Flutter, research reel feed + automatic PDF-to-2D explainer, Codex development, no mandatory money/card for owner or user, local/cloud hybrid desired, private default and original visuals.
**ASSUMPTION:** PaperScroll working name; Android-first, English MVP, 30/60s options, no login, AI/ML scope, initial limits, static catalog, phase gates and visual palette. All are editable after owner approval.
**TBD:** actual laptop/phone specs, compatible model size/license and real speed, Android minimum OS, offline TTS voice availability, native encoder compatibility, exact dependency versions, provider signup without card in Bangladesh, public auth/moderation, Bangla model quality, final brand.
**Log 2026-11-27:** planning documents and UI reference prepared; no repository initialized, app built, benchmark run, cloud account activated or code tested by document author. Current phase: 1 not started. This file is living project memory; append real commands/results/changed files and blockers after each step. Keep BUILD_PROMPT.md consistent.

**Log 2026-11-27 — Phase 1 completed:** Environment measured: Ryzen 5 5625U (6C/12T), 8 GB installed RAM with 1.14 GB free during inspection, integrated Radeon graphics, 96.28 GB free on E:. Flutter 3.47.0/Dart 3.13.0, Java 17 and Python 3.12.10 are available. Android SDK 36 lacks command-line tools and confirmed licenses; Android execution is deferred. Created `app/` with a provider-independent `reel.v1` model/strict validator, deterministic timeline, reusable `CustomPainter` renderer, responsive vertical feed and three explicitly synthetic offline reels. Independent review prompted stricter structured-object and animated-bound validation, observable controller lifecycle tests, exact package pins and corrected reduced-motion behavior. Final `flutter analyze`: no issues in 9.3s. Final `flutter test --reporter expanded`: 14 passed in about 4s. Final release web rebuild: succeeded in 95.0s, returned HTTP 200 and rendered in Chrome; screenshots are in `docs/screenshots/`. No model, cloud service, paid API, billing, emulator, Git commit or push was used. Current phase: 1 complete; awaiting explicit Phase 2 instruction.

**Log 2026-11-28 — Phase 2 completed:** Extended `reel.v1` additively with nested groups/transforms, anchors, relative placement, layers, clipping, advanced paths/particles, animated values, bounded camera tracks and three scene transitions. Added ten reusable scientific components and five synthetic multi-scene reels, including one 30-second combined story. Existing Phase 1 schema remains valid with no migration. Canvas ticks now repaint through `CustomPainter` without rebuilding the full player. Independent review identified malformed parameter/type paths, resource amplification bounds, offset parity and relative-reference semantics; these were corrected with component-specific contracts, finite flat arrays, bounded paths/dashes, schema/runtime-aligned negative offsets, cycle/same-space checks, animated/chained following and deterministic equal-layer ordering. Final `flutter analyze`: no issues in 8.5s. Final tests: 28 passed in about 7s. Final web build: succeeded in 106.8s; release executed at HTTP 200 and five screenshots were captured. Final complex CPU picture building averaged 1.267ms across 240 samples; the release Chrome rAF probe averaged 16.666ms across 180 intervals with 16.8ms max. Desktop observations only; no physical Android claim. No dependency, model, paid API, cloud, billing, emulator, system setting, commit or push was added. Current phase: 2 complete; awaiting explicit Phase 3 instruction.

**Log 2026-11-28 — Phase 3 partially complete:** Added the local FastAPI PDF/reference pipeline, strict sequential model-provider boundary, deterministic evidence and `reel.v1` compilation stages, and Flutter Create/upload/status/failure UI. Downloaded only approved `qwen3:0.6b` (Q4_K_M, 522,662,075 bytes) to `E:\PaperScroll\ollama_models`; preserved the existing 8B model. A bounded smoke run lowered free physical memory from about 634 MB to 256 MB and produced a scientifically unsupported explanation, so `qwen3:1.7b` was not downloaded. Downloaded and parsed official arXiv Attention v7 (15 pages/39,553 bounded chars), LoRA v2 (26/82,355) and FlashAttention v2 (34/107,809). All three real runs failed the `ResearchAnalysis` schema/accuracy gate in 14.9–19.3 seconds; no evidence bundle, narration, storyboard, generated reel or paper-derived playback was produced. Actual Chrome upload verified the real UI and sanitized failure state. Final backend tests: 11 passed in 3.28s. Flutter analysis: no issues in 105.8s. Flutter tests: 29 passed in about 9s. Release web build: succeeded in 135.9s. Phase 3 remains partial because the approved model/hardware combination cannot yet produce reliable grounded explainers. No paid API, cloud fallback, 1.7B download, system modification, Phase 4 work, commit or push occurred.

**Log 2026-11-28 — Phase 3B foundation verified (benchmark pending key):** Investigated the Phase 3 0.6B failure and documented official free-tier providers in `docs/FREE_AI_PROVIDER_EVALUATION.md`, selecting `gemini-3.8-flash` (no card, billing disabled, native `responseSchema`, Bangladesh supported, unpaid-tier data-use disclosure). Hardened strict Pydantic schemas (`extra="forbid"`), single-worker inference serialization, `429` quota-exhaustion handling with zero paid fallback, terminal scientific-verification failure, evidence-aware passage retrieval, 2-call structured stages, and `approved_public`-only caching. Backend tests: 17 passed; Flutter analysis: clean; Flutter tests: 31 passed; release web build completed; Chrome verified the cloud-consent + missing-key path (`docs/screenshots/phase3b_cloud_consent_missing_key.png`). Real 3-paper cloud benchmark remains pending owner `PAPERSCROLL_GEMINI_API_KEY` setup in `backend/.env` and benchmark consent. No Phase 4 work, commit, or push occurred.

**Log 2026-11-28 — Phase 3B real-paper benchmark completed:** Configured the owner-supplied unbilled Gemini API key in gitignored `backend/.env`. `gemini-3.8-flash` returned transient `503` high-demand errors and timeouts, while `gemini-2.5-flash` returned `404` for new keys; switching to `gemini-3.5-flash` with `thinkingBudget: 0` succeeded on all three approved public arXiv papers (`Attention` 22.9s / 5 verified claims, `LoRA` 17.1s / 3 verified + 1 rejected claim, `FlashAttention` 15.0s / 5 verified claims, 2 AI calls each) and verified `0`-call public cache reuse. Chrome end-to-end playback caught and fixed a `0..1` normalization bug on `corner_radius`/`font_size` in `reel_compiler.py`; all 18 backend tests and 31 Flutter tests pass, and real generated reel playback + evidence display is verified in Chrome (`docs/screenshots/phase3b_attention_generated_playback.png`). Phase 3 / 3B is complete; Phase 4 remains unstarted.

**Log 2026-11-28 — Phase 4A hardening implemented, acceptance blocked:** Introduced strict component-specific storyboard parameters and removed invented compiler defaults; synchronized canonical JSON Schema, Python compilation, Flutter validation, and rendering; strengthened quote-local number checks, linked-claim scene/chart checks, rejected-claim leak detection, and required evidence-backed limitations. Review statuses are now `ai_generated`, `machine_validated`, `human_reviewed`, or `verification_failed`; historical `ai_generated_reviewed` never means human review and is cache-ineligible under `4a.1/storyboard.2/scientific.2`. Cache identity now versions paper/model/pipeline/storyboard/animation/verification policy. Final checks: backend 32 passed in 8.26s (one dependency deprecation warning), Flutter analysis clean in 11.7s, Flutter 32 passed in about 12s, painter sample 2,422.8 µs/frame, and web release built in 165.5s. Actual PDF re-audit found Phase 3B claims that were true in-source but attached to the wrong/no evidence and all storyboards used empty parameters. A new Attention run failed storyboard validation after one repair (3 requests), and the safe evidence-reuse retry returned Gemini HTTP 503 (1 request). Guard ledger is 13/16 per-client for the day; no reset or paid fallback. No hardened reel or new playback screenshot exists, so Phase 4A and all mobile work remain blocked.

### Official research references (reviewed for planning, 2026-11-27)
- Flutter animations: https://docs.flutter.dev/ui/animations
- LiteRT-LM: https://developers.google.com/edge/litert-lm and Android guide https://developers.google.com/edge/litert-lm/android
- Cloudflare Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- Gemini API pricing and data use: https://ai.google.dev/gemini-api/docs/pricing
- Supabase plans: https://supabase.com/pricing
- Kokoro model card: https://huggingface.co/hexgrad/Kokoro-82M (Apache-2.0 model weights; check assets)
- Additional implementation references to verify during phase: https://info.arxiv.org/help/license/index.html ; https://developer.android.com/reference/android/media/MediaCodec ; https://www.manim.community/ ; https://ffmpeg.org/legal.html

## 7. Next Steps
1. Treat Phase 3 as partial; do not publish or silently substitute synthetic reels for failed paper generations.
2. Before any further model evaluation, free sufficient RAM by user-directed means or use separately approved hardware. Re-measure memory; do not download the 1.7B model on the current margin.
3. Re-evaluate scientific understanding and schema compliance before narration/storyboard work. A model that returns valid JSON but incorrect science still fails.
4. When a model passes analysis, run evidence/semantic review, script, storyboard, compiler, Flutter validation and real playback for all three papers; preserve genuine artifacts and stage timings.
5. Do not begin Phase 4, voice, export, cloud integration, deployment, commit or push without explicit owner direction.
