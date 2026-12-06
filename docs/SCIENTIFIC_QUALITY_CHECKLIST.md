# Scientific Quality Checklist

Last updated: 2026-11-28 (Asia/Dhaka)

Status: Phase 4A implementation is complete at the code/test layer. Acceptance is blocked because the hardened three-paper cloud benchmark has not produced three machine-validated reels.

## Status vocabulary

- `ai_generated`: model output exists but deterministic scientific verification has not passed.
- `machine_validated`: quote/page checks, linked-claim numeric checks, component contracts, reviewer policy, canonical schema, and Flutter validation passed. This is not human review.
- `human_reviewed`: a qualified person actually reviewed the reel. No current benchmark reel has this status.
- `verification_failed`: generation or scientific validation failed; no playable reel is published or cached.

Historical Phase 3B `ai_generated_reviewed` labels meant deterministic checks only. They are preserved in old artifacts for audit history but are deprecated, are not interpreted as human review, and are ineligible for the Phase 4A cache.

## Machine validation gate

- [x] Evidence quote must be found on its cited page.
- [x] Every number in a claim must occur in that claim's cited quote, not merely elsewhere in the PDF.
- [x] Claim text must have minimum lexical alignment with its quote.
- [x] Rejected claims remain in the evidence artifact with `rejected` status for downstream leak checks.
- [x] Every final scene requires at least one verified linked claim.
- [x] Scene numbers and non-illustrative chart value labels must occur in linked evidence.
- [x] Rejected-claim text is checked against titles, narration, and captions.
- [x] A limitation or evidence-backed scope scene is required.
- [x] Every scientific component has required component-specific parameters; empty parameters are invalid.
- [x] Bar heights, labels, and displayed value labels must align.
- [x] Only `machine_validated` or `human_reviewed` approved-public results may enter the cache.
- [x] Flutter independently validates the compiled component contract.
- [ ] Human scientific review completed for benchmark reels.

## Phase 3B artifact re-evaluation against source PDFs

The source PDFs in `fixtures/papers/` were extracted again on 2026-11-28. This audit evaluates the final script/storyboard, not just whether a phrase occurs somewhere in a paper.

### Attention Is All You Need

- The Transformer-only architecture description, scaled dot-product attention, `h = 8`, and `d_k = d_v = 64` are supported by the cited pages.
- The paper does report 41.8 BLEU on WMT 2014 English-to-French after 3.5 days on eight GPUs. The Phase 3B result scene nevertheless linked that narration to the general architecture claim, not a BLEU/dataset/training-condition claim. It fails the Phase 4A linked-evidence rule.
- The quadratic-complexity scene linked a claim about constant path length rather than a cited complexity claim. The caption also changed this to “quadratic memory growth.” It is not machine-validated under the new policy.
- All five scenes used empty generated parameters; the compiler substituted generic neural-network, data-flow, attention, chart, and function defaults. The animation was playable but not sufficiently paper-specific.

### LoRA

- The 10,000-times trainable-parameter reduction and three-times GPU-memory statement is explicitly scoped to GPT-3 175B versus Adam fine-tuning and is supported.
- The 32.5 versus 43.1 tokens/s/V100 throughput statement is supported with its model-parallelism condition.
- The E2E NLG table values are present, but a number appearing in that table does not validate a different chart or a broad “maintaining quality” statement by itself.
- The paper discusses the thought experiment that a substantially different downstream language may favor full retraining. The Phase 3B final limitation used this idea without retaining a linked evidence claim, so it fails the new gate even though the source statement exists.
- Empty matrix/chart/component parameters produced generic visuals unrelated to the cited parameter ratios.

### FlashAttention

- The 7.6-times GPT-2 attention-computation speedup is tied to avoiding the N-by-N HBM read/write and is supported.
- The Path-X 61.4% and Path-256 63.1% results are supported with their sequence lengths.
- The RTX 3090 2.5–4.5-times range is supported only with the stated hardware/bandwidth conditions.
- Tiling, on-chip recomputation, and CUDA implementation are described in the paper, but the Phase 3B mechanism and limitation scenes did not link claims that contained those statements. They therefore fail the new final-scene evidence rule.
- The result chart rendered generic `Base/Abl/Ours` values rather than the cited speedup/accuracy conditions.

## Phase 4A external benchmark attempts

The existing unbilled Gemini key remained backend-only. No private paper or whole PDF was transmitted.

1. A fresh `4a.1/storyboard.2/scientific.2` Attention job reused no stale reel cache. Analysis/evidence succeeded. The storyboard failed after one bounded repair because scenes 4 and 5 still violated component-specific parameter validation. Three AI requests were counted and no reel was written.
2. Repair feedback was improved to include the exact Pydantic validation message rather than only scene indexes.
3. A safe hardening attempt then reused Phase 3B analysis/evidence, re-verified it against the actual PDF, and requested only a new storyboard. Gemini returned HTTP 503. One request was counted, no reel was written, and processing stopped.

The existing per-client ledger now has 13 of 16 requests used for 2026-11-28. PaperScroll did not reset the ledger, rotate credentials, enable billing, or force a successful result. Phase 4A acceptance remains blocked until all three papers produce `machine_validated` reels and all three play in Flutter.
