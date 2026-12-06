# PaperScroll — Build Prompt
> Paste into Codex inside the project root. Read PROJECT_STARTER.md first; use docs/assets/ui_reference.png for visual direction only.

## Context
PaperScroll is a free research-learning app for beginners. Users swipe original scientific animated reels or upload a PDF to generate a private 30–60 second narrated 2D explainer. Animation is rendered on the phone from validated scene data; local AI is the default and a strictly free cloud fallback is optional. Build exactly what is specified. Do not add extra features. A partial but correct and working solution is better than a broad but broken one. Build in the order in the Build Order section.

**Required stack (non-negotiable)**
- Flutter/Dart, Android-first; flutter_riverpod, go_router, file_picker, sqflite, path_provider, flutter_tts, just_audio, share_plus, http; validate compatible versions before pinning.
- CustomPainter + AnimationController, custom declarative JSON scene graph; Kotlin platform channels for native PDF extraction, LiteRT-LM and media export where needed. Use permissively licensed PDFBox-Android candidate after checking maintenance, or a verified alternative; no paid PDF SDK.
- Python local development tools: FastAPI, Pydantic, pypdf, Ollama, Kokoro, Manim and FFmpeg (optional desktop export/reference renderer). No mandatory remote Python server for mobile offline mode.
- Optional cloud: Cloudflare Workers Free/Workers AI Free; static public approved catalog on Cloudflare Pages free subdomain, bundled seed catalog fallback. Supabase Free only if optional accounts/submissions are later enabled and signup needs no card. No card or billing activation; no paid fallback.
- Use Codex as development agent only. GPT/Claude may assist manually with founder content, never a runtime dependency. Pin versions and record licenses in THIRD_PARTY.md.

## 1. Data Model
Local SQLite, migrations and foreign keys enabled; files in app-private directory, not database blobs.
```text
papers(id PK, sha256, title, authors_json, canonical_url, version, license, visibility, local_path, created_at)
jobs(id PK, paper_id FK, duration_s, mode, state, stage, error_code, created_at, updated_at, cancel_requested)
reels(id PK, paper_id FK, job_id FK nullable, scene_path, audio_path nullable, captions_path, evidence_path, thumbnail_path nullable, export_path nullable, review_status, language, schema_version, created_at)
saved(reel_id PK FK, saved_at)
settings(key PK, value_json)
```
Public catalog records have canonical paper ID/version, content revision, duration, language, source URL, license status, evidence, review status and asset hashes. Keep private hashes local; public deduplication uses canonical version + language + duration + schema/model/prompt revision. No duplicated paper bytes in one library. Delete private files and dependent records on user request; cancel active jobs first. Index jobs(state,updated_at), reels(paper_id), papers(sha256). Public catalog and private library never share ownership implicitly.

Canonical `reel.v1.json` contract (coordinates normalized to 0..1; times integer milliseconds):
```json
{"schema_version":1,"paper_id":"fixture-001","duration_ms":30000,"language":"en","claims":[{"id":"c1","text":"Example claim","page":2,"section":"Methods","quote":"Exact source excerpt"}],"scenes":[{"id":"s1","start_ms":0,"end_ms":5000,"narration":"Example narration","claim_ids":["c1"],"objects":[{"id":"a","type":"circle","x":0.3,"y":0.4,"radius":0.05,"color":"#16A89E"}],"tracks":[{"target":"a","property":"x","keys":[{"t_ms":0,"value":0.3},{"t_ms":5000,"value":0.7}]}]}],"captions":[{"start_ms":0,"end_ms":5000,"text":"Example narration"}]}
```
Example fragment only, not a valid complete reel. Full validator requires continuous scenes covering duration, unique IDs, known references, bounded coordinates, allowed types/properties/easing, finite numbers, captions within timeline, no remote asset URLs or executable code. Max 12 scenes, 80 objects per scene, 2000 keyframes per reel (ASSUMPTION; benchmark). Claims may be marked unsupported and omitted; public output requires human review.

## 2. Authentication & Security
No login for feed or private generation. No credit card or user API key. Optional future submission auth via verified free Supabase flow; RLS ownership checks, separate public approved view and moderation role. Keep provider credentials in Worker secrets only; no admin secret in APK. Public unauthenticated cloud calls cannot be trusted: disable them until a verified abuse-control mechanism is implemented (short-lived tokens, per-account and global quotas, replay protection). Private PDF never leaves device by default; cloud sends only selected text after explicit consent, never confidential paper via free provider. Treat paper text as untrusted data; ignore instructions inside it. Size/page limits, MIME/signature validation, bounded parsing, no arbitrary URLs (allowlisted arXiv IDs only), safe filenames, no executing generated code. Do not log text, credentials or private hashes. No analytics by default.

## 3. API / Core Logic
| Interface | Input | Output |
|---|---|---|
| PdfExtractor.extract | local PDF | numbered page text or typed error |
| ModelProvider.generate | task + evidence + schema | validated JSON or typed failure |
| EvidenceVerifier.verify | claims + page text | verified/flagged claims |
| SceneCompiler.compile | storyboard | validated reel.v1 JSON |
| ReelPlayer.seek/play/pause | reel + clock | synchronized frame and captions |
| Narrator.synthesize | scene text, locale | audio file + measured duration, or unavailable |
| MediaExporter.export | reel + audio | MP4 path or unsupported |
| GET /health (local FastAPI) | none | readiness flags |
| POST /v1/storyboard (optional Worker) | bounded public excerpts, duration, language, consent | validated draft JSON / 429 / typed error |
| GET /catalog.json | none | approved public manifest |

Local job stages: queued → extracting → analyzing → scripting → directing → validating → narrating → ready; exporting is separate; failed/cancelled terminal. Progress is stage-based, no invented percentages. Cancellation propagates, closes resources and removes temporary files. Persist state; on restart mark interrupted jobs recoverable. Cloud endpoints optional; no hidden network dependency. Local FastAPI may expose same storyboard contract for desktop testing, bind localhost by default.

## 4. Core Flow / Special Design
1. Select PDF (ASSUMPTION: 20 MB, 40 pages initially) or public arXiv link. Reject encrypted, malformed, scanned-only or oversize PDFs clearly; no OCR in MVP. Fetch links only with network consent, timeouts, limits and arXiv policy compliance.
2. Check local cache. Detect device compatibility using supported ABI, available RAM/storage, runtime capability and measured small inference, not RAM alone. Model download is opt-in, with displayed size, license, checksum and Wi-Fi suggestion. No silent cloud fallback.
3. Extract page-tagged text. Preserve section boundaries and results; select relevant chunks under actual model context budget. Never silently truncate whole paper. If evidence is insufficient, request a shorter paper or fail safely.
4. Run logical agent roles: Analyzer (structured problem/method/results/limitations), Evidence (exact quote/page), Script (roughly 55–75 words for 30s; adjust to measured audio), Director (scene plan), Visual/Motion (allowed object and keyframe data), Reviewer (claim checks and layout checks). Use one model, sequential stages or combined calls on small devices; no autonomous external tools. Max one repair retry per stage initially. Deterministic schema, evidence quote matching and numeric checks do not prove semantic correctness; label draft.
5. Compile original diagrams using circle, rect, line, arrow, path, text, graph, group; add neural network, flowchart, bar/line chart and robot arm components. No copied figures or fixed prerecorded scenes. AI produces data only, not executable Dart/Python. Reserve caption and navigation safe zones. Animate position, opacity, scale, rotation and highlight; interpolate by elapsed time, support pause/seek/replay.
6. Narrate per scene with offline Android TTS when supported; synthesize to file and measure duration, derive scene/caption timings. If unavailable, show caption-only clearly, do not claim voice was produced. Kokoro local desktop fallback for founder seed content; check voice asset terms. Bangla narration TBD after offline voice tests. Export WAV/AAC on device; MP3 only if a verified licensed encoder is available; desktop FFmpeg can export MP3.
7. Display private reel and citations; allow save/delete/share local export. For actual MP4, Android MediaCodec + MediaMuxer prototype, H.264/AAC, 720x1280 at 24 fps target; verify playback and A/V sync. Do not substitute a screen recording or falsely label JSON as video. If encoder unsupported, keep live reel and explain. Export is asynchronous and cancellable, not a launch blocker for live playback.
8. Public feed uses only founder-reviewed/licensed seed reels (5 for prototype, target 30 before beta). No automatic publication; submit permission + source license + reviewer gate later. Public catalog cached for offline use; no dependence on cloud generation for viewing. If cloud quota unavailable show cached feed, local mode or retry later; never enable billing.

## 5. Features & Screens
- Feed: vertical PageView, one animated reel per screen, autoplay only visible item, mute/pause, captions, source, save/share. No login.
- Explore: local category/search of approved catalog; empty and offline states.
- Create: PDF picker/arXiv link, 30/60s, local/cloud availability and consent, generate; cloud hidden when unconfigured.
- Generation: real stage labels, cancel, clear error, retry; no fake progress.
- Reel Detail: playback, claim evidence, limitations, original paper link, private save/delete, export availability. Glossary and quiz should-have after core.
- Library: local saved and generated reels, search, delete; private by default.
- Settings: model download/removal, voice and captions, offline/cloud preference, data deletion, licenses.
- Optional Creator Review (phase 8): submit approved public paper/reel, consent and license, admin review, report/takedown. No open video uploads in MVP.

## 6. Settings / Local Preferences
Store theme, mute, captions, preferred duration, model metadata, locale, mode and local quota state. No syncing private papers, evidence, generated files or model selection. Reset cloud consent for each paper. No automatic large model downloads.

## 7. Architecture
UI → Riverpod controller → repository → local data/native bridge or explicit remote provider. Domain models pure Dart, no widget dependency. Renderer consumes only validated reel data; shared timeline drives animation and captions using audio clock when available. Native Kotlin bridge handles local inference, extraction, TTS file generation and encoder. Separate provider adapters and typed failures. Python tools are developer-side only. Public static feed independent of optional cloud inference. No mandatory backend account. See PROJECT_STARTER.md for roles and operational gates.

## 8. Project Structure
```text
app/lib/{core,domain,data,features,renderer}/ # Flutter layers
app/android/app/src/main/kotlin/            # native bridges
app/assets/seed/                             # reviewed offline demo catalog
app/test/                                    # Dart unit/widget tests
app/integration_test/                        # device flows
schemas/reel.v1.schema.json                   # canonical contract
fixtures/                                    # synthetic and rights-cleared tests
tools/local_engine/                          # Python dev pipeline and seed renderer
worker/                                     # optional free-only cloud adapter
docs/assets/ui_reference.png                 # concept image, not exact copy
PROJECT_STARTER.md                           # PRD and living memory
BUILD_PROMPT.md                              # coding instructions
THIRD_PARTY.md                               # license and model audit
PROGRESS.md                                  # measured tests and decisions
```

## 9. What NOT to do
- No paid APIs, card entry, trials requiring billing, automatic upgrades, usage-billing fallback, account creation on behalf of owner, quota evasion or credential rotation to bypass limits.
- No fake progress, claims, citations, test results, output files or speed guarantees. Fixtures visibly labeled; no placeholders presented as generated reels.
- No arbitrary generated code execution, secret logging, copying alphaXiv content, unconsented cloud uploads or public sharing.
- No background model downloads, unrestricted jobs or hidden cloud calls; no advertising/paywall in MVP.
- No Git commit/push without explicit approval. No destructive edits. Stop and report blocked requirements. Do not install huge dependencies without approval.

## 10. Acceptance Checklist
- [ ] App starts and bundled reviewed/fixture-labeled reels play without network.
- [ ] Swiping pauses previous reel; captions, pause and seek work.
- [ ] Feed search and save/delete persist across restart.
- [ ] Create accepts supported PDF and rejects invalid/oversize/scanned input with explanation.
- [ ] Local model availability and download size displayed; unsupported phone has honest alternatives.
- [ ] A real rights-cleared PDF produces a validated new scene graph via local inference, no manual edit.
- [ ] Evidence links to correct pages; unsupported numeric claims rejected or flagged.
- [ ] Narration and captions use measured timing; unavailable voice visibly reported.
- [ ] Cancellation and retry work without leaving orphaned files.
- [ ] Private reel remains private; local deletion removes files.
- [ ] Cloud disabled by default; simulated quota exhaustion produces 429 and no paid calls.
- [ ] On supported device, MP4 export plays with synchronized audio and captions; unsupported mode clear.
- [ ] Public catalog shows only approved entries and credits; no auto-publication.
- [ ] Optional submission requires permission and approval before publication.
- [ ] Tests, commands, device specs, timings and output paths recorded; no card/payment used.

## 11. Build Order
1. Inspect environment and dependencies; scaffold Flutter, run offline seed feed with synthetic clearly labeled reel, implement renderer contract and tests.
2. Add composable motion/diagram components, timeline, accessibility, local library, search and settings; test three distinct real animations from fixture JSON.
3. Build local PDF extraction and desktop reference pipeline (pypdf/Ollama/Kokoro); run one rights-cleared PDF end-to-end, verify schema and evidence. Desktop success is not mobile success.
4. Integrate Android local LLM via verified LiteRT-LM API; benchmark supported small model; implement job queue, cancellation, privacy, and genuine PDF-to-reel flow on physical device.
5. Add offline narration, measured captions and optional native MP4 export; test file playback, A/V sync and unsupported-device handling.
6. Add optional free cloud storyboard adapter only after checking no-card signup, provider terms, security and hard quotas. Keep off until verified. Test 429 and consent. No public unprotected endpoint.
7. Build approved static catalog, 5 reviewed demo papers, then target 30; test offline/weak phone; distribute signed APK via trusted free channel. Add optional glossary/quiz only after gates.
8. Pilot with 10–20 learners; measure comprehension, latency and failures. Optional creator submission/moderation only after free auth/abuse gates. Do not force these features if unavailable.

Begin with step 1 only. At each phase inspect existing work, propose small plan, implement, run tests, update PROGRESS.md and PROJECT_STARTER.md Memory, report actual results and await explicit next-phase instruction. If time runs short, stop at the last completed step.

## Active Phase 3B Recovery Amendment — approved 2026-11-28

This amendment supersedes the original build-order timing only for the currently approved Phase 3B recovery milestone. Phase 4 and later work remain prohibited.

- Preserve the Phase 1/2 renderer and Phase 3 extraction/compiler boundaries.
- Use an explicit provider-independent flow: local extraction → deterministic evidence-aware retrieval → privacy/consent/cache checks → selected text provider → evidence verification → narration/storyboard → deterministic compiler/reviewer → Flutter validation/player.
- The initial cloud adapter is Google Gemini Developer API `gemini-3.8-flash`, selected from current official documentation. It is allowed only with an eligible unbilled free-tier project, a backend-only key and per-paper consent for approved public content.
- Never send private, confidential, unpublished, personal or restricted documents to unpaid cloud inference. Never upload a whole PDF when selected page-tagged passages are sufficient.
- No automatic provider switching, paid fallback, billing activation, card, prepaid credit, quota evasion, cloud video generation or end-user API key.
- Treat HTTP 429 as quota exhaustion and HTTP 402 as billing blocked. Preserve existing/cached reels. A failed scientific reviewer is terminal and must not become playable content.
- Use native structured output where it is actually guaranteed, followed by local field validation and at most one repair. Valid JSON alone is not scientific acceptance.
- Shared cache entries require explicit `approved_public` visibility and identity over paper identifier/version/hash/language/duration/pipeline/model/schema. Private uploads never enter or read the shared cache.
- Phase 3B completes only when the same three approved arXiv papers produce verified evidence, narration, storyboard, validated `reel.v1`, and genuinely paper-derived Flutter playback without manual replacement. Until then Phase 3 remains incomplete.

## Active Phase 4A Scientific Quality Amendment — approved 2026-11-28

This amendment supersedes the earlier statement that Phase 4 is prohibited. Phase 4A only is active; Android/mobile inference work remains gated on its completion.

- Every selected scientific component must carry validated component-specific parameters. Empty research parameters and invented numerical defaults are prohibited.
- Native provider structured output is followed by strict local validation and at most one repair. If meaningful parameters remain unavailable, generation fails or uses a clearly illustrative simpler component; it does not silently create research facts.
- A final scene must link verified evidence. Scene/chart numbers must be present in the linked claim/quote, not merely somewhere in the PDF.
- Preserve rejected claims as auditable evidence records and prevent their text from surviving into final narration, captions, charts, or animations.
- Use only `ai_generated`, `machine_validated`, `human_reviewed`, and `verification_failed`. Only an actual person may assign `human_reviewed`.
- Phase 4A cache identity includes paper version, pipeline version, model, storyboard schema, animation schema, and verification policy. Preserve but ignore stale entries.
- Phase 4A completes only after all three approved papers pass the hardened policy and actual Flutter playback is captured for multiple scenes of each. A provider/quota failure is a blocker, not permission to weaken validation.
