# HamGPT

Personal AI infrastructure running on a single 12 GB RTX 4070 Ti: local model routing, specialized agents, private persistent knowledge, deterministic tools, live telemetry and cloud-client delegation through MCP. Built by Andrew Han.

How much time does a specialist model have to save to justify switching to it? In one paired GPT-OSS 20B test, the same request took **23.62 seconds cold and 4.92 seconds warm**. Ollama reported 18.47 seconds less loading time on the second request. That accounts for 98.8% of the wall-time difference even though generation slowed slightly.

[Latest progress report](docs/Progress_Report_05.md) · [Performance metrics](benchmarks/PERFORMANCE.md) · [Current development](docs/CURRENT_DEVELOPMENT.md) · [Raw measurements](benchmarks/baseline.csv) · [Windows setup](SETUP.md) · [Recovery guide](docs/Operations.md) · [Security and publication](docs/SECURITY_AND_PRIVACY.md)

## Architecture

~~~mermaid
flowchart TD
    UI[Open WebUI] --> O[Ollama on Windows]
    CLI[Python text router] --> Q[Qwen3.5 classifier]
    Q --> O
    Client[Private client] --> API[Python API]
    API --> N[n8n workflows]
    N --> E[API execution endpoints]
    E --> O
    E --> DB[(PostgreSQL + pgvector)]
    E --> S[SearXNG]
    E --> A[ntfy]
    Cloud[Authorized MCP client] --> MCP[Stdio MCP bridge]
    MCP --> O
    UI --> F[Finance API]
    UI --> K[Role-scoped knowledge API]
    K --> V[(Private Markdown/PDF vault)]
    K --> CPU[CPU Ollama embeddings]
    Pub[Public GitHub documents] --> Sync[One-way import]
    Sync --> V
~~~

The Windows installer provisions six containers and configures host inference. The API exposes 14 authenticated workflows covering chat, document processing, image analysis, memory, search and service checks. [Service inventory](docs/Architecture.md)

The original routing and automation paths are still distinct. New modules are optional and independently configured.

- **Chat experiment** — Open WebUI used Qwen3.5 9B to classify requests, GPT-OSS 20B for technical work and Gemma 4 12B for writing and vision. The installer starts with GPT-OSS as the default. The dashboard's router settings are not bundled.
- **Text demo** — [router.py](router.py) recreates the reported policy as a standalone client. The classifier estimates confidence. Below 0.65, or with an invalid classification, Qwen answers directly. Transport failures surface to the caller. General requests use Qwen. The threshold is uncalibrated.
- **Automation** — [server.py](applications/server.py) implements the original deterministic route workflow. Images go to Qwen2.5 VL 7B, requests beginning with "classify" go to Qwen3 4B and other text goes to GPT-OSS. Nomic Embed Text provides retrieval vectors.

## Financial intelligence and context efficiency

The [containerized financial intelligence API](applications/finance/README.md) integrates structured timestamped market-data retrieval and deterministic CPU Monte Carlo risk modeling with local LLM tool calling. In a reported financial research comparison, peak input/context consumption fell from **16,005 to 4,092 tokens (74.4%)**, recovering **11,913 tokens** in the same 16,384-token context. The completed structured-tool run used a single quote call and a single simulation call with no observed retrieval loop.

A separate experiment removing unused built-in tools reduced input/context consumption from 11,501 to 355 tokens (96.9%). These are workload-specific observations, not general speedup guarantees. See the [Progress Report 04](docs/Progress_Report_04.md) for methodology, limitations and test results.

**Version 1.1.1** adds automatic historical-volatility analysis, 21/63/252-session estimates, 100,000 seeded Monte Carlo draws, one-session lag handling and portfolio-level risk outputs. The published API preserves the old quote and manual simulation tools; 12 offline tests pass. Live deployment of the public package has not been rerun.

## Cloud-to-local MCP delegation

The [local MCP bridge](applications/local-mcp/README.md) exposes a model inventory and local inference with model allowlisting, task-dependent token budgets, reasoning controls, timeout, and explicit empty/truncated response handling. An authorized client can delegate classification, extraction or drafting to local models, retaining final validation and higher-level decisions. Reported Qwen3.5 9B and Gemma 4 12B trials achieved 76.86 and 56.57 output tok/s respectively on different workloads. This does not establish a fixed routing speedup or cloud token saving.

## HamOS persistent knowledge

The [knowledge API](applications/knowledge/README.md) connects specialist models to a private Obsidian-compatible Markdown/PDF vault: role-scoped bearer access, hybrid search using CPU embeddings, bounded reads, candidate academic deadlines, controlled note creation and append history. The General role reads all indexed domains and has no write endpoints. The [one-way repository sync](integrations/SyncHamGPT.md) imports public documentation into the Engineering domain while preserving local edits. The original sync observed 18 eligible files. Actual notes, credentials, local connector settings, index databases and histories are intentionally excluded.

## Live telemetry and private remote access

A separately developed FastAPI telemetry backend collects GPU, host sensor and Ollama metrics. The telemetry v1 package adds live WebSocket charts and SQLite history. Tailscale Serve provides a tailnet-only HTTPS proxy; the local API and proxy mapping have been reported working, and remote page loading was reported after an access-policy adjustment. Full independent off-host WebSocket and restart validation remains pending. See [Progress Report 03](docs/Progress_Report_03.md) for the architecture, measurements and verification status. The [telemetry dashboard source](applications/telemetry/README.md) is now included, including collectors, 13 views, WebSocket streaming, history, timing instrumentation, startup and optional private-access scripts.

## CPU-only embedding isolation

The [CPU embedding helper](applications/cpu-embeddings/README.md) runs a second Ollama listener for Nomic Embed Text, verifies 768-dimensional vectors and zero reported model VRAM, and optionally redirects the memory API. Reported prior mixed-workload trials achieved 39.95 and 29.74 ms embedding latency alongside 70.74 and 71.90 output tokens/s. The published helper defaults to loopback and verifies managed listener ownership; the GPU chat endpoint remains separate.

## Try the text router

With Python 3.11 and Ollama running locally, run these commands from the repository root. Model downloads require substantial disk space. Only Qwen is needed for the first example.

~~~powershell
python -m pip install -r requirements-dev.txt
ollama pull qwen3.5:9b
python router.py --route-only "Find the race in a CUDA reduction"
ollama pull gpt-oss:20b
ollama pull gemma4:12b
python router.py "Derive the RMS voltage of a sinusoid"
~~~

The demo times classification and response separately. It sends one prompt at a time to loopback and keeps no chat history. For the full stack, read [SETUP.md](SETUP.md) before running Install.ps1. Installation changes per-user Ollama settings, downloads models, starts services and schedules backups. Search requests can leave the machine through external engines. Remote access is optional.

## Baseline measurements

Windows desktop, 32 GB RAM, RTX 4070 Ti, December 28, 2026. One unload-and-repeat pair per model, direct Ollama calls, 4,096-token context. Times include local HTTP. The workloads differ by model.

| Model | Workload | Cold | Warm | Warm output tokens/s |
|---|---|---:|---:|---:|
| GPT-OSS 20B | Water cycle | 23.620 s | 4.921 s | 56.25 |
| Qwen3 4B | Water cycle | 4.766 s | 2.391 s | 138.02 |
| Qwen2.5 VL 7B | Color identification | 7.789 s | 0.480 s | 48.59 |
| Nomic Embed Text | Embedding | 2.783 s | 0.240 s | n/a |

Run [Benchmark.ps1](scripts/Benchmark.ps1) after setup when the models are idle. It unloads models and writes fresh CSVs under logs/. These measurements exclude classification and do not establish an end-to-end routing speedup.

**Hardware correction.** Windows reports an i7-13700K on the source desktop. The archived engineering report lists an i7-14700KF. The CPU was not recorded in the benchmark CSV.

## What failed and what to test next

- Initial MCP reasoning calls could return empty responses at their generation cap. The bridge now exposes status and reasoning controls; evaluate quality and client-to-model overhead under repeated tasks.
- Knowledge API long tool calls with GPT-OSS failed in reported testing where Qwen3.5 completed a note. Retrieval worked, but reliable final citations and end-to-end authorization tests need more work.

- Qwen3.5 matched ten labels across five requests. Several intents repeat. Test on unseen mixed requests and score the final answer as well as the label.
- GPT-OSS experienced CUDA initialization failures, including a failed first attempt followed by a successful retry. Disabling Flash Attention did not establish a root cause.
- Compare alternating writing and code requests with a fixed model at 4,096 and 16,384 context. Record time to first token, model residency and first-attempt failures.
- The historical report describes four search snippets. The packaged API now caps results at eight by default. Check each cited claim against the text actually provided to the model.

## Verification

~~~powershell
python -m pip install -r requirements-dev.txt
python tests/check.py
python -m unittest test_router
# Optional modules: see their READMEs for individual dependencies and tests.
~~~

The Windows suite uses temporary files, a loopback HTTP server and mocked upstream calls. It checks authorization, workflow definitions, routing, search, failure handling and staged recovery. The separate policy suite covers dispatch and fallback. GitHub Actions runs both suites. Live checks are listed in [the deployment checklist](docs/Results.md).

Keep credentials, private notes, local API/MCP configuration, runtime state, backups and logs outside version control. See [security and publication boundaries](docs/SECURITY_AND_PRIVACY.md).
