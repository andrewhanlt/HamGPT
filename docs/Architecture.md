# Architecture and service inventory

Native Ollama runs under the Windows user. Docker Desktop provides Linux containers. The UI talks directly to Ollama for streaming, document embeddings and model selection. Open WebUI stores its own chats and native document index in the web volume. pgvector holds reusable memory. No Qdrant server is needed. A separate vector service would add backup and uptime work without a demonstrated scale requirement. The local dashboard and scheduled health workflow cover the functions needed here without a Docker socket, Homepage or Uptime Kuma.

| Service | Version target or release observed | Access | Dependencies and state |
|---|---|---|---|
| WSL / Docker Desktop | WSL 2, Desktop 4.103.0 observed | local engine only | Windows virtualization, Linux containers |
| Ollama | 0.40.23 observed | 127.0.0.1:11434 | NVIDIA, user .ollama/models |
| WebUI | v0.14.2 | http://localhost:3000 | native Ollama, web volume, search adapter |
| n8n Community | 3.6.6 | http://localhost:5678 | flows PostgreSQL DB, flows volume, engine token |
| pgvector | pg16 tag | db:5432 internal | db volume, isolated flows and personal databases |
| SearXNG | latest at pull | search:8080 internal | internet engines, private settings |
| ntfy | v2.38.4 | http://localhost:8888 | alerts volume, deny-by-default access |
| Python adapter | project 1, Python 3.12 | http://localhost:8787 and internal 8790 | n8n, Ollama, Postgres, ntfy and search |
| Tailscale | 1.106.7 observed | approved HTTPS devices only | sign-in, MagicDNS and policy |

Release observations are not installed versions. WinGet resolves available Windows builds. Image digests are recorded after deployment. Use docker compose images via Invoke-Stack images and ollama list for the actual build inventory. Python dependency ranges and model tags may change on reinstallation.

## Optional telemetry and isolated embedding subsystems

| Subsystem | Implementation | Access and data |
|---|---|---|
| Hardware telemetry | [FastAPI monitor v1](../applications/telemetry/README.md) | Loopback 8081; optional tailnet-only HTTPS proxy on 10001; local SQLite summary history and instrumented timing JSONL |
| CPU-only memory embeddings | [CPU Ollama launcher](../applications/cpu-embeddings/README.md) | Loopback 11435; 768-dimensional Nomic vectors; optional memory API reroute through Docker's host gateway |

The telemetry collector samples NVIDIA, LibreHardwareMonitor, psutil and Ollama in a shared loop, refreshing slower probes separately. A browser receives read-only snapshots through HTTP and WebSocket. The monitor exposes runtime metadata to authorized viewers, so use only trusted local/tailnet clients. The CPU-only Ollama process separates embedding requests from the GPU chat service on 11434 and verifies zero model VRAM. It is not exposed publicly. Both optional packages have independent installation guides and tests; neither changes the original stack automatically.

## Optional specialist knowledge and inference services

| Subsystem | Implementation | Trust boundary |
|---|---|---|
| Financial intelligence | [Finance 1.1.1](../applications/finance/README.md) | Read-only public quote/history provider; private Docker network only; no host port or account access |
| HamOS knowledge | [Knowledge API 1.0](../applications/knowledge/README.md) | Role-specific bearer credentials, private Docker network; Markdown/PDF vault and separate SQLite state |
| Local inference delegation | [Stdio MCP bridge](../applications/local-mcp/README.md) | Authorized MCP client to local stdio process, then loopback Ollama; model allowlist, no direct vault access |
| Public documentation import | [One-way sync](../integrations/SyncHamGPT.md) | Public GitHub main to private Engineering vault; no vault upload |

These are independently deployed optional services, not part of the original six-container installer. The knowledge API uses the CPU-only Nomic embedding endpoint and falls back to keyword matching on embedding failure. Academic, Engineering and Finance have separate read/write scopes; General has cross-domain read access and no write tools. The client must enable only the appropriate role. Prompt-level restrictions supplement, but do not replace, API authorization. The published MCP bridge provides inference only; it does not directly access the knowledge vault. Automatic delegation decisions are made by the client.

See [Progress Report 05](Progress_Report_05.md) for observations and validation limits, and [security and privacy](SECURITY_AND_PRIVACY.md) for deployment boundaries.

## Interface

POST /v1/{task} with Authorization header Bearer followed by a space and PHONE, Content-Type application/json and a JSON object. The adapter checks credentials, allows 20 calls/minute total and forwards to n8n /webhook/local-{task}. n8n authenticates with a different secret, then calls /engine/{task} with the corresponding header credential. All model calls in this adapter are serialized. WebUI uses Ollama's own single-request controls. Internal search adapter accepts six searches/minute across clients.

Use {"text":"Summarize this synthetic note"} for ask, summary, classify, extract, events, tasks, reply, route, store, recall and search. The route chooses vision for image input, lightweight classification for a leading Classify and primary reasoning otherwise. For image add an image field containing base64 JPEG or PNG with no data URL prefix. Maximum JSON size 6,000,000 bytes. Text limit 8,000 characters and 2,000 for memory. Shorten long documents to fit context. Use {} for health or notify. Read answer, optional sources, notes, model and ms. Structured responses contain JSON text inside answer. Errors include 400 malformed input, 401 invalid token, 404 unknown task, 429 backpressure and 503 downstream failure. n8n may translate a downstream validation failure into 503. Never retry a store blindly.

Inspect with scripts/Memory.ps1 list or export. Use correct -Id 7 -Text 'replacement' to recompute an embedding, or delete -Id 7 -ConfirmDelete after reviewing the row. CSV exports are sensitive. Import text as text to avoid spreadsheet formula execution. Nearest three notes are candidates, not proof of relevance. Review before relying on results.

## Defaults for this PC

The installer starts at 4096 context, one model, one parallel request and three-minute residency. Measure residency at each context size. See the root README for the original test results.

- Everyday use the supplied defaults. Close GPU-heavy programs for long chats.
- Throughput group same-model tasks, close games and keep the model warm between requests. Compare cold and warm timings before increasing residency. Avoid multiple parallel contexts.
- Background use classify or extract, reduce CONTEXT to 2048 in private/live.env and run Manage start. Keep long jobs for later.
- Gaming run Manage gaming to stop the stack and unload the four models. Run Manage start afterwards. Other Ollama clients can reload a model.

## Next modules

Begin with food inventory, expiration reminders and user-confirmed recipes. Add wardrobe photo metadata and laundry state next. Separate each application's tables and role, keep images outside prompts until requested, and require confirmation for persistent changes. Add document indexing with source IDs and deletion paths. Only then consider scoped, read-only recruiting or calendar access. Keep finance, outgoing messages and calendar writes behind separate approvals.

## Official references

- https://docs.ollama.com/windows and https://docs.ollama.com/faq
- https://ollama.com/library/gpt-oss:20b and https://ollama.com/library/qwen3:4b
- https://ollama.com/library/qwen2.5vl:7b and https://ollama.com/library/nomic-embed-text
- https://learn.microsoft.com/windows/wsl/basic-commands and https://docs.docker.com/desktop/setup/install/windows-install/
- https://docs.docker.com/subscription-billing/desktop-license/ (personal use), https://docs.docker.com/desktop/features/networking/networking-how-tos/
- https://docs.openwebui.com/reference/env-configuration/ and https://docs.openwebui.com/license/ (retain branding)
- https://docs.n8n.io/hosting/cli-commands/ and https://docs.n8n.io/sustainable-use-license/ (personal self-hosting, no resale)
- https://github.com/pgvector/pgvector and https://docs.searxng.org/admin/installation-docker.html
- https://docs.ntfy.sh/config/ and https://tailscale.com/docs/features/tailscale-serve
- https://github.com/ollama/ollama/releases/latest and https://github.com/open-webui/open-webui/releases/latest
- https://docs.n8n.io/release-notes/ and https://github.com/binwiederhier/ntfy/releases/latest
- https://tailscale.com/changelog and https://docs.docker.com/desktop/release-notes/
