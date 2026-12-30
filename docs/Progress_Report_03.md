# HamGPT — Engineering Progress Report 03

December 30, 2026 (Central Time)

## Scope

Live hardware observability, inference monitoring, private remote dashboard access and related infrastructure work.

## Telemetry architecture

A local FastAPI/Uvicorn backend binds to loopback on port 8081. The telemetry v1 package is designed around a shared sampler, browser canvas charts, WebSocket updates and SQLite history with 30-day retention.

| Source | Measurements | Target sampling |
|---|---|---|
| NVIDIA SMI | GPU utilization, temperature, power, VRAM, clocks and fan | 1 second |
| NVIDIA XML/process discovery | Extended GPU information and processes | 10 seconds |
| LibreHardwareMonitor | Hardware sensor readings | Local sensor endpoint |
| psutil | CPU, RAM, disk, network, processes and volumes | Shared sampler |
| Ollama API | Model residency and inference state | Shared sampler |

The package includes launcher, collector, dashboard, instrumentation, startup and remote-access scripts. Thirteen dashboard views and isolated tests were reported in the development session; full Windows/browser validation of the packaged version remains pending.

## API surface

| Endpoint | Purpose |
|---|---|
| /api/live | Latest telemetry |
| /ws | Live WebSocket updates |
| /api/gpu | GPU measurements |
| /api/system | Host metrics |
| /api/ollama | Ollama state |
| /api/sensors | Hardware sensors |
| /api/history | Historical samples |
| /api/driver | Driver information |
| /api/processes | Process metrics |

Stored history query: `/api/history?stored=true&seconds=86400`.

## Observed telemetry

A local GPU API response reported the following values. This is a point-in-time snapshot, not a controlled load test.

| Metric | Value |
|---|---:|
| GPU | NVIDIA GeForce RTX 4070 Ti |
| Driver | 621.47 |
| GPU temperature | 29.64 °C |
| GPU utilization | 4% |
| Fan speed | 0% |
| GPU power | 12.69 W |
| VRAM used | 10,565 MiB |
| Performance state | P8 |

Local GPU, sensor, system and Ollama endpoints were reported operational.

## Private remote access

Tailscale Serve was configured with a tailnet-only HTTPS listener on port 10001 forwarding to the loopback telemetry backend on port 8081. Open WebUI remains separately accessible.

```mermaid
flowchart LR
  C[Authorized tailnet client] --> S[Tailscale Serve HTTPS 10001]
  S --> A[Loopback FastAPI 8081]
  A --> G[NVIDIA telemetry]
  A --> H[Host sensors]
  A --> O[Ollama]
  A --> D[SQLite history]
```

The reported Serve status confirms the proxy mapping. A GPU API response was also reported, but independent off-host verification and iPhone dashboard/WebSocket rendering remain unresolved. Do not expose the backend publicly or enable Funnel. Restrict access to authorized tailnet identities; process and model metadata may be sensitive.

Example local diagnostic commands:

```powershell
tailscale serve status
Invoke-RestMethod http://127.0.0.1:8081/api/gpu
```

For off-host validation, use the HTTPS URL printed by Serve on an authorized client and check the API, live dashboard, WebSocket updates and history separately.

## Other active developments

| Feature | Status |
|---|---|
| iPhone Open WebUI access | Reported working |
| CPU embedding isolation | Previously reported operational; mixed-load testing pending |
| Wake-on-LAN | Scripts and dry-run preparation; actual wake unverified |
| SSH/PowerShell remote administration | Windows OpenSSH startup failure unresolved |
| SuperCompress | Proposed local A/B evaluation; installation and measured savings unverified |
| Finance specialist | Configuration and live retrieval testing; successful live market retrieval not established |
| Academic agent and Obsidian | Design-stage knowledge infrastructure |

## Next steps

- Validate telemetry dashboard and WebSocket delivery from laptop and iPhone.
- Measure sampling overhead, dropped samples, retention and inference latency impact.
- Verify startup after Windows restart and recovery after collector failure.
- Review telemetry source and configuration for secrets and private identifiers before publishing implementation files.
- Test Wake-on-LAN with an always-on LAN relay where required; resolve SSH startup and verify authentication.
- Benchmark context compression against uncompressed inputs for token savings, accuracy and latency.

## Evidence limitations

This report is based on retrieved development-session evidence and reported local observations. The exact installed telemetry source tree and raw test logs were not available for direct review in this publication. No new live tests were executed. This is a documentation update, not a release of telemetry implementation code. Private hostnames, addresses, credentials and device identifiers are intentionally omitted.
