# Free AI Provider Evaluation and Phase 3B Recovery

Evaluation date: 2026-11-28 (Asia/Dhaka)

Status: Phase 3B benchmark completed with the configured unbilled `gemini-3.5-flash` override. Phase 4A hardening is implemented but its three-paper acceptance rerun is blocked by strict storyboard failures, an HTTP 503, and the remaining daily per-client guard budget.

## Phase 3 local-model root cause

`qwen3:0.6b` (751.63M parameters, GGUF Q4_K_M, Apache-2.0) failed the `ResearchAnalysis` gate for all three approved papers.

| Paper | Pages / bounded characters | Failure | Wall time |
|---|---:|---|---:|
| Attention Is All You Need (`1706.03762` v7) | 15 / 39,553 | 8 missing or invalid analysis fields | 19,281 ms |
| LoRA (`2106.09685` v2) | 26 / 82,355 | 7 missing or invalid analysis fields | 15,641 ms |
| FlashAttention (`2205.14135` v2) | 34 / 107,809 | 6 missing or invalid analysis fields | 14,890 ms |

The failure had multiple measured causes:

1. The safe `num_ctx=1024` setting forced Ollama to truncate the 1,848-token Attention prompt to 514 input tokens after reserving output space. Important method, results and limitation passages were lost.
2. Ollama `format: "json"` requested syntactic JSON, not conformance to the complete Pydantic schema. The model omitted required fields.
3. Reasoning leakage was not the principal problem: `think: false` was used and `<think>` blocks were stripped. The smoke response was JSON but introduced an unsupported claim about “uncertainty in attention weights.”
4. The 900-token analysis output allowance was sufficient for the intended object; input truncation and model capability were the stronger causes.
5. One repair attempt remains appropriate. Repeated retries would spend memory and quota without correcting inadequate source context or model capability.
6. The smoke test reduced observed free RAM to approximately 255.7 MB. That result blocked the 1.7B download on this machine; it does not prove every local model or better-equipped device is unsuitable.

## Revised Phase 3B architecture

```text
PDF
 → bounded local extraction
 → deterministic, page-tagged passage retrieval
 → explicit privacy/consent/provider checks
 → compatible approved-public cache lookup
 → selected ModelProvider (never automatic cloud switching)
 → call 1: analysis + evidence candidates (native schema where supported)
 → deterministic quote/page/number verification
 → call 2: narration + storyboard (native schema where supported)
 → deterministic reel compiler and scientific reviewer
 → canonical reel.v1 validation
 → Flutter ReelValidator and on-device CustomPainter playback
```

Cloud AI performs text understanding and structured planning only. It cannot call tools, access local files, make model-directed network requests, generate executable code or generate video. The animation remains local and provider-independent.

Only a reviewer-approved result is playable or eligible for the public cache. A reviewer rejection now terminates as `scientific_verification_failed`; it is not exposed as a playable draft.

## Provider evaluation

### Selected initial adapter: Google Gemini Developer API

| Item | Verified result |
|---|---|
| Model | `gemini-3.8-flash` (stable, updated September 2026) |
| Free eligibility | Official model pricing lists standard free-tier input and output as free of charge. Free tier requires an active eligible project; imported projects may require verification. |
| Payment | Free tier has no spend limit and does not require linking billing. Tier 1 requires an active billing account. PaperScroll must use an unbilled project and will not set up billing. Eligibility is still account-specific. |
| Limits | Google now directs developers to the AI Studio Rate Limits dashboard for the active project's exact RPM, TPM and RPD; published values are not guaranteed. RPD resets at midnight Pacific time. PaperScroll treats HTTP 429 as `quota_exhausted` and stops with no paid fallback. |
| Context/output | 1,048,576 input tokens; 65,536 output tokens. PaperScroll intentionally sends only about 14,000 characters of retrieved passages and bounded output. |
| Structured output | Supported. The adapter sends `responseMimeType: application/json` plus a converted `responseSchema`, followed by local Pydantic validation and at most one repair. |
| Data policy | Unpaid-service prompts and responses may be used to improve Google products; human reviewers may read/process them. Google explicitly says not to submit sensitive, confidential or personal information. |
| Region | Bangladesh is in the official availability list. |
| Deployment terms | The current Additional Terms describe the service as for professional/business developer use, require users to be 18+, forbid clients directed toward likely under-18 users, and restrict API clients to available regions. These terms require product/legal review before public deployment. |
| Key security | New AI Studio keys default to authorization keys. The key remains only in `backend/.env` or the backend process environment and is sent in the `x-goog-api-key` header, never a URL, Flutter bundle, log or artifact. |

This adapter is appropriate only for the three approved public arXiv benchmark papers after explicit consent. It is blocked for private, unpublished, confidential, personal or restricted documents.

Official sources:

- Model, limits, structured-output capability and pricing: https://aistudio.google.com/docs/models/gemini-3.8-flash
- Structured outputs: https://aistudio.google.com/docs/structured-output
- Active-project rate limits: https://aistudio.google.com/docs/rate-limits
- API keys: https://aistudio.google.com/docs/api-key
- Bangladesh availability: https://aistudio.google.com/docs/available-regions
- Unpaid-service data use and deployment terms: https://aistudio.google.com/docs/terms

### Secondary: Groq (documented, disabled)

- Current evaluated model ID: `qwen/qwen3.8-27b` (preview), replacing the now-deprecated Llama 3.1/3.3 IDs.
- Official model documentation lists a 131,042-token context, 16,384 maximum output and JSON Schema mode.
- Strict structured output is available for this model.
- The published base limits currently show 30 RPM, 1,000 RPD, 8,000 TPM and 200,000 TPD; exact organization limits are shown in the Groq console.
- Inference inputs/outputs are not retained by default, with limited temporary logging exceptions up to 30 days; account Data Controls may provide an opt-out.
- No account was created. No API key, payment method or regional eligibility was verified, so the stub stays disabled.

Official sources:

- Model: https://console.groq.com/docs/model/qwen/qwen3.8-27b
- Rate limits: https://console.groq.com/docs/rate-limits
- Structured outputs: https://console.groq.com/docs/structured-outputs
- Data handling: https://console.groq.com/docs/your-data

### Secondary: Cloudflare Workers AI (documented, disabled)

- Evaluated model ID: `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, currently active with a 24,000-token context.
- Workers Free includes 10,000 Neurons per day. After that allocation, free-plan operations fail; paid overage requires Workers Paid. Some separately listed frontier models require paid billing and are excluded.
- Workers AI states zero data retention for standard stateless inference and says customer content is not used for training.
- JSON mode can request a schema but Cloudflare explicitly does not guarantee schema conformance, so local validation/repair remains mandatory and the stub reports no native-schema guarantee.
- No Cloudflare account or token was created and no Bangladesh/account eligibility test was performed. The adapter remains disabled.

Official sources:

- Pricing/free allocation: https://developers.cloudflare.com/workers-ai/platform/pricing/
- Model: https://developers.cloudflare.com/workers-ai/models/llama-3.3-70b-instruct-fp8-fast/
- JSON mode limitation: https://developers.cloudflare.com/workers-ai/features/json-mode/
- Data usage: https://developers.cloudflare.com/workers-ai/platform/data-usage/

### Existing offline provider: Ollama

Ollama remains the private/offline option. It never transmits paper content, but the evaluated `qwen3:0.6b` configuration failed scientific and schema reliability. There is no automatic switch from Ollama to Gemini or from Gemini to any other provider.

## Zero-payment and quota enforcement

- Provider selection is explicit in the API and Flutter UI.
- Gemini requests require both `cloud_consent=true` and `document_visibility=approved_public`.
- Missing keys are rejected before a job starts.
- HTTP 429 becomes `quota_exhausted`; HTTP 402 becomes `billing_required`. Neither triggers fallback or retry on a paid service.
- Existing and compatible cached reels remain viewable after quota exhaustion.
- PaperScroll does not rotate accounts/keys, activate billing, purchase prepaid credit, rent GPUs or call cloud video services.

## Shared cache identity and isolation

The approved-public cache key includes arXiv ID or DOI when found, paper version, PDF SHA-256, language, target duration, pipeline version, model ID and reel schema version. Cache files must contain a reviewer-approved result and required validated artifacts. Corrupt/incomplete entries are ignored. Private uploads never read from or write to the shared cache.

## Current blocker and key setup

`backend/.env` exists and is gitignored; the key was never printed or embedded in Flutter. The successful Phase 3B benchmark used `gemini-3.5-flash` after 3.8 returned transient high-demand errors. Phase 4A retained the same consented public-paper scope and free-only guard. No billing or payment method was enabled. See `docs/SCIENTIFIC_QUALITY_CHECKLIST.md` for the current failed rerun and do not retry by resetting the ledger or rotating keys.
