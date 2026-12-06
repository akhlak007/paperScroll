# Third-party software audit

Audit date: 2026-11-27. Versions are locked in `app/pubspec.lock`. License texts were checked from the locally resolved package cache. All Phase 1 dependencies are free/open-source and require no account, card, billing or runtime API.

**Phase 2 audit 2026-11-28:** no runtime or development package was added. Advanced rendering, components, validation, benchmarks and browser probes use Flutter/Dart, the existing packages, and a small Node script using Node 24's built-in `fetch` and `WebSocket`. No hosted service or paid dependency is involved.

**Phase 3 audit 2026-11-28:** added Flutter packages `http` (1.6.0, BSD-3-Clause) and `file_picker` (13.4.1, MIT) for localhost backend communication and local PDF selection. Added Python local development backend dependencies in `backend/requirements.txt`: `fastapi` (0.115.12, MIT), `uvicorn` (0.34.0, BSD-3-Clause), `pydantic` (2.11.3, MIT), `pypdf` (5.4.0, BSD-3-Clause), `python-multipart` (0.0.20, Apache-2.0), `httpx` (0.28.1, BSD-3-Clause), `jsonschema` (4.23.0, MIT), and `pytest` (9.2.0, MIT). Local inference uses the pre-installed Ollama runtime (`0.40.18`, MIT). No paid API, cloud billing, or subscription service is used.

The only downloaded Phase 3 model is Ollama `qwen3:0.6b`: Qwen3, 751.63M parameters, GGUF Q4_K_M, 522,662,075 stored bytes, Apache-2.0. It is stored outside the repository at `E:\PaperScroll\ollama_models` and is not redistributed. The approved `qwen3:1.7b` model was not downloaded because the 0.6B memory benchmark left an unsafe margin. The previously installed `qwen3:8b` remains unchanged at its existing C: model store.

Three official arXiv PDFs are retained under `fixtures/papers/` solely as local evaluation inputs: Attention Is All You Need v7 (`1706.03762`), LoRA v2 (`2106.09685`) and FlashAttention v2 (`2205.14135`). Their arXiv records link the arXiv non-exclusive distribution license. PaperScroll does not reuse their figures or redistribute their full text as public application content. Any future distribution must be reviewed independently against each record and applicable rights.

**Phase 3B audit 2026-11-28:** no new runtime package or vendor SDK was added. The Gemini adapter uses the already audited `httpx` package and direct REST, so no Google SDK license/runtime was introduced. The selected external model/service is Google Gemini Developer API `gemini-3.8-flash`; it is a hosted service governed by Google API and Gemini API Additional Terms, not an open-source dependency. Its free tier may use submitted inputs/outputs for product improvement and human review, so PaperScroll blocks private documents and requires approved-public visibility plus explicit consent. No key, account, external request, billing or payment was configured.

**Phase 4A audit 2026-11-28:** no package, SDK, model weight, font, image, or other third-party runtime asset was added. The configured unbilled Gemini service was used only for the same approved public benchmark scope. Four counted Phase 4A requests produced no accepted reel (one schema/repair sequence and one HTTP 503). No payment, billing activation, alternate credential, cloud video service, or new model download occurred.

Groq `qwen/qwen3.8-27b` and Cloudflare Workers AI `@cf/meta/llama-3.3-70b-instruct-fp8-fast` are documentation-only disabled adapters. Their presence in source does not add an SDK, account, network call or redistribution right. Review current hosted-service terms and underlying model licenses before enabling either.

## Direct dependencies

| Component | Locked version | License | Phase 1 use |
|---|---:|---|---|
| Flutter SDK | 3.47.0 | BSD-3-Clause | UI, animation, rendering and platform builds |
| Dart SDK | 3.13.0 | BSD-3-Clause | Language and runtime |
| flutter_riverpod | 3.5.0 | MIT | Repository/provider boundary |
| go_router | 18.1.4 | BSD-3-Clause | Application routing boundary |
| flutter_lints | 6.0.0 | BSD-3-Clause | Development-only static analysis rules |

## Material transitive dependencies

Riverpod and GoRouter resolve additional packages. Their local license files were inspected: `riverpod` and `state_notifier` are MIT; `material_ui`, `cupertino_ui`, `crypto`, `intl` and `logging` use permissive BSD-style licenses; `uuid` uses the MIT license. Remaining Dart/Flutter SDK support and test packages are covered by their included permissive license files and are recorded with exact versions in `app/pubspec.lock`.

## Intentionally absent through Phase 3

No TTS engine, media encoder, analytics SDK, cloud client, database driver or paid API was added. No cloud fallback or external transmission path exists. Long-term packages such as `sqflite`, `path_provider`, `flutter_tts`, `just_audio` and `share_plus` remain unevaluated and absent.

## Build observation

The web build emitted a non-fatal tree-shaking warning saying that a Cupertino icon font was referenced but not bundled. PaperScroll itself does not import `CupertinoIcons` or `cupertino_icons`; the reference is transitive through the current UI packages. The release build completed and PaperScroll's Material icons rendered in the captured application. This should be rechecked after dependency changes.
