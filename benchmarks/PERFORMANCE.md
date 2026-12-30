# HamGPT — Performance Metrics

Measurement period: December 28–29, 2026. Hardware: NVIDIA RTX 4070 Ti (12 GB), 32 GB system RAM. Historical measurements only; no new benchmark runs.

## Reported final model throughput summary

Historical conversational summary, not independently verified against raw finaltest.py logs. Representative values for ranges are midpoints, not sample means. These figures are provisional and must not replace the measured CSV baseline.

| Model | Reported output tok/s | Representative tok/s |
|---|---:|---:|
| Qwen3 4B | 142.5 | 142.5 |
| Gemma 4 12B | 106–135 | 120.5 |
| Qwen2.5 VL 7B | 97 | 97 |
| Qwen3.5 9B | 79–80 | 79.5 |
| GPT-OSS 20B | 58–68 | 63 |
| Qwen3 30B-A3B | 50–62 | 56 |
| Muse Glimmer 1.5 30B | 11–15 | 13 |

## 1. Cold and warm inference

Source: [baseline.csv](baseline.csv). Times in milliseconds; throughput in tokens/s; VRAM in MiB. Values rounded for display. All eight rows reported valid output and GPU residency.

| Model | Phase | Wall (ms) | Load (ms) | Prompt tok/s | Output tok/s | VRAM (MiB) |
|---|---|---:|---:|---:|---:|---:|
| Qwen3 4B | Cold | 4,766 | 2,605.89 | 304.91 | 137.68 | 3,027.92 |
| Qwen3 4B | Warm | 2,391 | 21.35 | 76.93 | 138.02 | 3,027.92 |
| Nomic Embed Text | Cold | 2,783 | 1,083.05 | — | — | 308.67 |
| Nomic Embed Text | Warm | 240 | 20.82 | — | — | 308.67 |
| Qwen2.5 VL 7B | Cold | 7,789 | 6,811.45 | 1,690.15 | 89.40 | 5,168.07 |
| Qwen2.5 VL 7B | Warm | 480 | 22.35 | 46,650.08 | 48.59 | 5,168.07 |
| GPT-OSS 20B | Cold | 23,620 | 18,488.72 | 137.32 | 58.93 | 9,823.11 |
| GPT-OSS 20B | Warm | 4,921 | 23.10 | 820.79 | 56.25 | 9,823.11 |

Prompt throughput is not output throughput. Cached prompts and short evaluation intervals may inflate reported prompt throughput; the unusually high Qwen2.5 VL warm value is retained as recorded, not treated as sustained processing speed.

## 2. Derived cold-to-warm latency metrics

Calculated from the CSV; speedup = cold wall time / warm wall time.

| Model | Wall time saved (ms) | Warm speedup | Wall latency reduction |
|---|---:|---:|---:|
| Qwen3 4B | 2,375 | 1.99x | 49.8% |
| Nomic Embed Text | 2,543 | 11.60x | 91.4% |
| Qwen2.5 VL 7B | 7,309 | 16.23x | 93.8% |
| GPT-OSS 20B | 18,699 | 4.80x | 79.2% |

### GPT-OSS 20B latency decomposition

| Metric | Cold (s) | Warm (s) | Cold minus warm (s) |
|---|---:|---:|---:|
| Wall time | 23.620 | 4.921 | 18.699 |
| Model loading | 18.489 | 0.023 | 18.466 |
| Remaining wall time | 5.131 | 4.898 | 0.233 |

Model loading explains approximately 98.8% of the wall-time difference. Remaining wall time is not pure decoding time.

## 3. Additional inference and task timings

Source: [Progress Report 01](../docs/Progress_Report_01.md).

| Model | Task | Wall time (s) | Output tok/s | Token count / limit |
|---|---|---:|---:|---|
| Qwen3 4B | Batch classification | — | 111.8 | — |
| Qwen3.5 9B | Individual classification 1 | 12.43 | — | — |
| Qwen3.5 9B | Individual classification 2 | 0.30 | — | — |
| Qwen3.5 9B | Individual classification 3 | 0.29 | — | — |
| Qwen3.5 9B | Individual classification 4 | 0.28 | — | — |
| GPT-OSS 20B | Paired math | 11.39 | — | — |
| GPT-OSS 20B | Final warm-up | 78.90 | — | — |
| GPT-OSS 20B | Subsequent math generation | — | 60.4 | — |
| GPT-OSS 20B | Structured weather tool call | 0.77 | — | — |
| Muse Glimmer 1.5 30B | Receipt vision | 30.92 | — | — |
| Qwen3 30B-A3B | Final math | — | — | 1,300 cap reached |
| Muse Glimmer 1.5 30B | Math | — | — | Cap reached; exact count unavailable |

First individual classifier call: 0.01 s reported model loading. Subsequent three classifier calls: 0.29 s mean. Final GPT-OSS warm-up: 69.16 s model loading, 9.74 s remaining wall time. Tool-call timing excludes actual weather retrieval.

## 4. CPU embedding isolation and concurrent generation

Source: [Progress Report 02](../docs/Progress_Report_02.md). Reported local observations; raw logs not independently reviewed.

| Metric | Trial 1 | Trial 2 | Mean |
|---|---:|---:|---:|
| CPU embedding latency (ms) | 39.95 | 29.74 | 34.845 |
| Concurrent GPU output (tok/s) | 70.74 | 71.90 | 71.32 |

Embedding dimension: 768. CPU embedding model reported VRAM: 0. No observed GPU model eviction or CUDA errors in these two trials. These are not controlled comparisons with the GPU embedding baseline.

## 5. Token budgets and context utilization

| Measurement | Value |
|---|---:|
| Baseline chat context limit | 4,096 tokens |
| GPT-OSS baseline output cap | 256 tokens |
| Final Qwen3 30B-A3B math output cap reached | 1,300 tokens |
| Web-enabled context limit | 16,384 tokens |
| Web-enabled context consumed | 15,894 tokens |
| Web-enabled context remaining | 490 tokens |
| Web-enabled context utilization (derived) | 97.01% |
| Search result limit | 4 |
| Search snippet character limit | 450 characters |

The CSV does not contain prompt_eval_count, eval_count, reasoning-token counts, or time to first token. Configured limits are not actual generated counts. Context consumption includes more than the user prompt. Exact counts are not reconstructed from wall time or throughput.

## 6. Accuracy and reliability metrics

| Test | Result | Rate |
|---|---:|---:|
| Qwen3 4B batch label completeness | 4/6 | 66.7% |
| Qwen3.5 9B batch labels correct | 6/6 | 100% |
| Qwen3.5 9B individual labels correct | 4/4 | 100% |
| Qwen3.5 9B combined labels correct | 10/10 | 100% |
| GPT-OSS paired math after runtime change | 2/2 | 100% |
| Qwen2.5 VL paired math | 0/2 | 0% |
| Nomic synthetic retrieval per pass | 3/3 | 100% |
| GPT-OSS initial sweep successful requests | 0/6 | 0% |
| GPT-OSS final sweep successful requests | 6/6 | 100% |
| Baseline CSV valid requests | 8/8 | 100% |

Small, partially repeated test sets; rates are descriptive, not generalization estimates. Routing confidence threshold: 0.65 (uncalibrated). The two GPT-OSS sweeps used different runtime conditions; they do not isolate the causal effect of Flash Attention.

## 7. Missing performance measurements

| Metric | Status |
|---|---|
| Actual input/output/reasoning token counts per request | Not recorded in available CSV |
| Time to first token | Not recorded |
| Separate prompt evaluation and decoding durations | Not recorded |
| End-to-end routing and model-switch overhead | Not isolated |
| p50/p95/p99 latency under repeated workloads | Insufficient samples |
| Sustained throughput at 16,384 context | Not established |
| Peak GPU/system RAM and power consumption | Not recorded |
| Full per-model timings for Gemma 4 12B and other models | Not available in reviewed Markdown/CSV |

## Sources

- [Raw baseline CSV](baseline.csv)
- [Engineering Progress Report 01](../docs/Progress_Report_01.md)
- [Engineering Progress Report 02](../docs/Progress_Report_02.md)
- [Original engineering PDF](../docs/HamGPT_Engineering_Report_01.pdf)

A dash indicates unavailable data, not zero. This consolidated record includes the numerical performance measurements available in the reviewed CSV and Markdown reports; it is not a complete archive of unreviewed local logs or screenshots.
