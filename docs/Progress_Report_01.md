# HamGPT — Engineering Progress Report 01

December 28–29, 2026 (Central Time)

## Scope

Initial development of local model routing on a single 12 GB GPU, including model selection, inference benchmarks, runtime debugging, tool integration and retrieval validation.

## System architecture and model selection

HamGPT is the default assistant in Open WebUI. Ollama runs the classifier and selected response model. The routing confidence threshold is 0.65, with Qwen3.5 as fallback; the threshold has not been calibrated on unseen prompts.

| Role | Model | Selection evidence |
|---|---|---|
| Technical work | GPT-OSS 20B | Passed paired math check |
| Writing and vision | Gemma 4 12B | Concise draft and accurate OCR |
| Routing and fallback | Qwen3.5 9B | Matched ten test labels |
| Memory retrieval | Nomic Embed Text | 768-dimensional vectors |

The Windows host uses an RTX 4070 Ti and 32 GB RAM. The original report identifies the CPU as an i7-14700KF; the exact CPU specification requires reconciliation with other inventory records. Docker services provide the chat interface, API, n8n, database, SearXNG and ntfy. The n8n route workflow was tested separately from the chat router; a passing workflow does not establish which model handled a chat.

## Cold and warm inference benchmarks

PowerShell stopped the model, timed a request and immediately repeated it. Client wall time was recorded separately from Ollama counters.

| GPT-OSS 20B measurement | Cold | Warm | Difference (cold minus warm) |
|---|---:|---:|---:|
| Request time | 23.620 s | 4.921 s | 18.699 s |
| Model load | 18.489 s | 0.023 s | 18.466 s |
| All other time | 5.131 s | 4.898 s | 0.233 s |
| Output throughput | 58.93 tokens/s | 56.25 tokens/s | 2.68 tokens/s |

Loading accounts for approximately 99% of the wall-time difference. Warm response time was approximately 4.8 times faster despite slightly slower decoding.

Simplified benchmark excerpt:

```powershell
ollama stop gpt-oss:20b
$timer = [Diagnostics.Stopwatch]::StartNew()
$r = Invoke-RestMethod @request
$wallMs = $timer.ElapsedMilliseconds
$loadMs = $r.load_duration / 1e6
$outputTPS = $r.eval_count * 1e9 / $r.eval_duration
```

The prompt requested a 50-word water-cycle explanation, with no streaming, low reasoning, temperature 0, a 256-token output cap and 4,096-token context. Ollama reported 9,823 MiB model VRAM in both runs. This single pair excludes routing and does not establish sustained performance at 16,384 context tokens.

## Comparison of eight local models

| Model | Format | Observation |
|---|---|---|
| Qwen3 4B | Q4_K_M | Four labels for six inputs at 111.8 tokens/s |
| Qwen2.5 VL 7B | Q4_K_M | Correct receipt reading; both math answers missed |
| Qwen3.5 9B | Q4_K_M | Six batch and four individual labels correct |
| Gemma 4 12B | Q4_K_M | Correct receipt fields and concise email |
| GPT-OSS 20B | MXFP4 | Both math answers correct after runtime change |
| Qwen3 30B-A3B | Q4_K_M | Final math run reached 1,300-token cap |
| Muse Glimmer 1.5 30B | Q4_K_S | Receipt read in 30.92 s; math reached token cap |
| Nomic Embed Text | F16 | All three synthetic queries matched documents |

The synthetic receipt contained an order ID, subtotal of $17.35 and total of $18.78. The vision task requested only the ID and final total. Retrieval tests used hardware, oil and rugby documents; indices [1, 2, 0] matched expected topics on both passes. Three examples establish basic functionality only.

The chat harness used seed 42, temperature 0 and 4,096 context tokens. Output budgets and reasoning settings varied across retries, preventing a controlled overall ranking.

## Routing accuracy and classification latency

| Format | Prompt topic | Qwen3.5 label |
|---|---|---|
| Batch 1 | Fix a CUDA race | code |
| Batch 2 | Derive RMS voltage | math |
| Batch 3 | Rewrite a cover letter | writing |
| Batch 4 | Suggest lunch | general |
| Batch 5 | Debug a Verilog latch | code |
| Batch 6 | Expected tosses until HH | math |
| Single 1 | Debug a CUDA kernel race | code |
| Single 2 | Draft recruiter email | writing |
| Single 3 | Expected value of a die roll | math |
| Single 4 | Lunch suggestions | general |

Individual classification latencies were 12.43, 0.30, 0.29 and 0.28 seconds. The first call reported only 0.01 seconds of loading, so model loading does not explain its delay. The JSON schema restricted labels but not array length, allowing valid JSON with missing results. Enforce one result per input and validate order before dispatch.

Ten correct labels on partially repeated intents do not establish generalization, calibration or downstream execution accuracy.

## Technical validation

For a CUDA reduction of 1,000 inputs with 256 threads per block, Qwen3.5 incorrectly recommended one block. Four blocks are required, with 24 inactive lanes in the final block.

```cuda
int i = blockIdx.x * blockDim.x + threadIdx.x;
tile[threadIdx.x] = (i < 1000) ? in[i] : 0.0f;
__syncthreads();
```

Out-of-range lanes contribute zero and all threads reach the barrier. This fragment was evaluated as text, not compiled.

GPT-OSS returned the correct paired answers, 10 and 270, in 11.39 seconds. The expected waiting time for HTH is 2^1 + 2^3 = 10 fair-coin tosses; a 730 Hz cosine sampled at 1,000 Hz aliases to 270 Hz.

A two-outcome payoff test failed initially during CUDA initialization and succeeded on retry. For a 55% probability of +$120 and 45% probability of -$100, the expected value is $21, variance is 11,979 dollars squared and standard deviation is $109.45. Count this as a failed first attempt and successful retry.

## CUDA initialization failures and retries

The initial Python sweep failed on all six GPT-OSS requests, including an OK-only warm-up.

```text
HTTP 500 / runner exit 0xc0000409
CUDA / shared object initialization failed
```

| December 29, CT | Flash Attention | Observation |
|---|---|---|
| 00:09–00:26 | Enabled | Warm-up and five task calls failed |
| 00:26–00:30 | Disabled | Correct paired math answers; logging encoding error |
| 00:30–00:35 | Disabled | All six calls completed with stop reason stop |

A Windows console encoding error occurred while printing a nonbreaking hyphen before writing the UTF-8 log, potentially losing valid results. Flash Attention remained disabled in the working configuration, but a later chat crash and changes to runner state and output limits prevent causal attribution.

The final warm-up took 78.90 seconds, including 69.16 seconds of loading. Subsequent math generation reached 60.4 tokens/s. Repeated switching tests are needed to quantify startup variability.

## Tool calling, notifications and web search

| December 28, CT | Verification result |
|---|---|
| 16:57 | Recall, ask, summary and notification checks failed |
| 19:39 | Recall, ask and summary passed; notifications still failed |
| 20:25 | Search citations, topic read and notification publish/poll passed |

GPT-OSS produced a structured weather function call with required city and state arguments in 0.77 seconds; the harness inspected arguments without fetching weather. Open WebUI used native function calling, BM25 tool search and disabled built-in tool deferral. A success HTML panel rendered, but the assistant also echoed its markup.

SearXNG retrieval was limited to four results and 450 characters per snippet. One trace consumed 15,894 of 16,384 context tokens, leaving 490. Unsupported specifications appeared even when search ran. Future tests should retain exact retrieved passages and verify claim-level citation support.

## Next steps

Compare HamGPT against fixed-model inference using the latency decomposition:

`T_total = T_route + T_switch + T_prompt + T_decode + T_other`

Routing includes classifier loading; switching includes answer-model loading.

- Repeat identical cold and warm prompts, recording load time and time to first token.
- Alternate writing and coding requests, logging model residency before each turn.
- Replay identical inputs at 4,096 and 16,384 context tokens and measure VRAM.
- Count first-attempt failures, retry recoveries and runner exits separately.
- Evaluate unseen mixed-intent prompts and score final answer quality.
- Test residency-aware follow-up routing if switching dominates short requests.
- Replay transitions with fixed inputs if CUDA failures cluster around model switches.
- Validate retrieval claims against exact source passages.

## Evidence limitations

This report summarizes the original December 28–29 engineering PDF, Benchmark.ps1 and its December 28 CSV, PowerShell verification logs, bench.py, second.py and finaltest.py runs, and the Model Routing Setup session. Recorded times indicate events, not hours worked. Results are reported historical observations, not newly rerun experiments. The original PDF is retained as a historical artifact. This Markdown edition preserves its technical sequence and numerical results while adopting the format of Progress Report 02.
