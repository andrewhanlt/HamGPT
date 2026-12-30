# HamGPT — Current Development

Last updated: December 30, 2026 (Central Time)

This is a living engineering workboard, distinct from the historical progress reports and [long-term vision](VISION_AND_ROADMAP.md). Status reflects reported local development, not necessarily code published in this repository.

| Workstream | Status | Next milestone |
|---|---|---|
| Wake-on-LAN | Script prepared; remote wake not verified | Repeatable wake from supported power states |
| SSH remote administration | Blocked by Windows servicing | Working key-only remote shell |
| Live telemetry | [Source published](../applications/telemetry/README.md); four tests passed; remote page loading reported working | Validate remote WebSockets, restart recovery and overhead |
| Financial intelligence API | Deployed and benchmarked; source and five passing tests published | Repeatable latency/quality benchmarks and stricter reporting validation |
| Context efficiency | Structured tools and unused built-in tool removal benchmarked | Repeat controlled comparisons |
| SuperCompress | Under investigation; implementation unverified | Identify exact implementation and establish baseline |
| Mobile access | Reported working | Reconnection and restart testing |
| CPU embedding isolation | [Source published](../applications/cpu-embeddings/README.md); four hardware-free tests passed | Recheck live deployment and repeat mixed-workload tests |
| Model routing | Prototype tested | Residency-aware routing and held-out evaluation |
| Academic agent and knowledge vault | Design stage | Incremental ingestion and cited retrieval |

## Wake-on-LAN

A PowerShell magic-packet sender and network adapter wake configuration have been prepared. The objective is to wake the desktop on demand without keeping inference hardware active continuously. Verify firmware and adapter settings, sleep-state support, wired versus wireless behavior, and the availability of an authorized LAN relay when waking from outside the network. Measure wake-to-service-ready latency and successful wake attempts. Do not publish device MAC addresses, private network addresses or machine-specific configuration.

## SSH remote administration

The objective is secure desktop administration from another device through Tailscale, with Ed25519 public-key authentication, disabled password authentication, restricted forwarding and scoped firewall rules.

Windows OpenSSH installation/startup has encountered servicing failures. Reported diagnostics include 0x800F081F and DISM repair failure 0x800F0915. A standalone OpenSSH recovery approach has been prepared but successful deployment is not confirmed. Validate signed binaries, configuration, service startup, listener scope, remote authentication and rollback before marking complete.

## Live telemetry monitor

The local telemetry backend is operational and collecting NVIDIA GPU, LibreHardwareMonitor, system and Ollama information. A reported idle snapshot:

| Metric | Value |
|---|---:|
| GPU temperature | 30.69 °C |
| GPU power | 12.02 W |
| GPU utilization | 2% |
| VRAM used | 1,794 MiB |
| GPU performance state | P8 |
| GPU fan | 0% |
| CPU utilization | 8.6% |
| System RAM utilization | 60.1% |
| Collection latency | 265 ms |
| Ollama loaded models | 0 |

This is one idle observation, not a sustained baseline. The local v1 package implements live charts, SQLite history, expanded collectors, Ollama residency tracking, optional timing recording, private Tailscale viewing, startup and recovery scripts, and documentation. Four packaged tests passed on December 30. The user reported remote page loading after access-policy adjustment; independent off-host WebSocket and restart verification is still pending. Source is now published in [applications/telemetry](../applications/telemetry/README.md) with its runtime data excluded. Add per-request inference metrics, temperature and memory alerts, collection-overhead tests, retention limits and graceful handling of unavailable sensors. Correlate model loading and switching with latency, VRAM, power and failures.

## Financial intelligence and context efficiency

The separate containerized [finance API](../applications/finance/README.md) exposes timestamped equity quotes and seeded CPU Monte Carlo scenarios through two OpenAPI tools. In the reported finance benchmark the peak input/context count fell from 16,005 to 4,092 (74.43%), freeing 11,913 tokens in the same 16,384-token context and replacing approximately ten retrieval calls with one quote and one simulation call. All five local unit tests passed; live Docker revalidation was not performed during publication.

A separate built-in-tool experiment reduced input/context tokens from 11,501 to 355, with prompt processing falling from 2.44 to 0.27 seconds. The finance answer still demonstrated reporting errors even with correct tool data. Add deterministic output checks, bounded tool-call policies, and controlled end-to-end latency and quality testing. See [Progress Report 04](Progress_Report_04.md).

## SuperCompress

Investigate SuperCompress as a performance optimization. The exact upstream implementation, integration point, compatibility and measured benefit are not yet established in the available records. Do not assume that it reduces model weights, KV cache or prompt size until its mechanism is verified.

Before integration, record the upstream version and license, supported models and runtime requirements. Compare an unchanged baseline against the enabled configuration using identical prompts, context sizes, sampling settings and hardware. Measure VRAM, RAM, model loading, time to first token, prompt and output throughput, token counts, task quality and failure rates. Include long-context and repeated-switching workloads. Retain a rollback path and publish negative results as well as improvements.

## Other active and proposed feature implementations

- **Private mobile access:** Open WebUI access through the private tailnet is reported working; validate session recovery, authentication and service availability after restart.
- **[CPU-only embeddings](../applications/cpu-embeddings/README.md):** isolate Nomic embedding workloads from GPU generation. Reported trials achieved 39.95 and 29.74 ms embedding latency alongside 70.74 and 71.90 output tok/s. Repeat under controlled workloads.
- **Residency-aware routing:** avoid unnecessary model swaps, track classifier overhead, validate structured routing outputs and calibrate confidence using unseen tasks.
- **Persistent personal knowledge:** design an Obsidian-compatible private vault with incremental indexing, provenance, deletion handling and hybrid retrieval.
- **Academic specialist:** course-scoped retrieval, deadline extraction, textbook citations and workload planning.
- **Local execution tools:** scoped PowerShell, Python, Git and filesystem operations, initially read-only, with explicit approvals for consequential changes.
- **Continuous intelligence:** proposed event-driven news, research, career and system-health monitoring, using deterministic filters before inference and avoiding interactive GPU contention.
- **Reliability and observability:** crash diagnostics, restart recovery, durable jobs, notification deduplication, backup/restore testing and automated benchmark logging.

## Near-term engineering priorities

1. Stabilize remote administration and validate wake-to-ready behavior.
2. Validate telemetry history/dashboard, then integrate per-request inference instrumentation.
3. Benchmark finance end-to-end and validate final numerical reporting.
4. Capture reproducible per-model baselines before enabling SuperCompress or other optimizations.
5. Validate CPU embedding isolation and residency-aware routing under mixed workloads.
6. Build the private knowledge ingestion pipeline and first specialist agent.

## Evidence and publication boundaries

The telemetry snapshot and deployment statuses are reported local observations. Finance and telemetry unit tests were rerun; no live deployment or inference tests were rerun for this document. Proposed features are not claims of implementation. Reviewed finance, telemetry and CPU-embedding source is included. Other private scripts, credentials, device identifiers, private network details, runtime logs and personal records are intentionally excluded. See [performance metrics](../benchmarks/PERFORMANCE.md), [Progress Report 01](Progress_Report_01.md) and [Progress Report 02](Progress_Report_02.md).
