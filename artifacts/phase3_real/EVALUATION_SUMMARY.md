# Phase 3 real-paper evaluation summary

Date: 2026-11-28

Status: **partial / model accuracy gate failed**

Model: `qwen3:0.6b` (Qwen3 751.63M parameters, GGUF Q4_K_M, Apache-2.0). Ollama model storage was process-scoped to `E:\PaperScroll\ollama_models`. The approved 1.7B model was not downloaded because the smaller model reduced observed available physical memory to approximately 255.7 MB.

| Paper | Version | SHA-256 | Pages | Bounded characters | Job | Result | Total time |
|---|---:|---|---:|---:|---|---|---:|
| Attention Is All You Need | v7 | `bdfaa68d8984f0dc02beaca527b76f207d99b666d31d1da728ee0728182df697` | 15 | 39,553 | `job-bc49c46e6be4` | ResearchAnalysis rejected (8 fields) | 19,281 ms |
| LoRA | v2 | `e9a0d3128767db616085dc0f4e6e455e672e89af823e8ed1282793682787395a` | 26 | 82,355 | `job-de5483296878` | ResearchAnalysis rejected (7 fields) | 15,641 ms |
| FlashAttention | v2 | `ca7f9fda10b90fc05dd291a3accc85e9c1a4a860b99b31928dab03ed3fcb14e4` | 34 | 107,809 | `job-03a150ab780c` | ResearchAnalysis rejected (6 fields) | 14,890 ms |

All PDFs came from official arXiv PDF endpoints and their records specify the arXiv non-exclusive distribution license. They are retained as local evaluation fixtures, not public app content.

No evidence bundle, narration script, storyboard, compiled reel or Flutter paper-derived playback artifact exists for these jobs. The model output was rejected before those stages. Per-job `generation_report.json` files preserve the actual terminal reports. Their approximately 2.2 MB `peak_memory_mb` values measure Python `tracemalloc` allocations only, not total system or Ollama memory.

Actual Chrome verification used the Attention PDF through the Flutter Create UI and reached the expected sanitized terminal failure. Screenshot: `docs/screenshots/phase3_attention_failed.png`.
