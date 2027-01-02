# HamGPT — Engineering Progress Report 05

January 1, 2027 (Central Time)

## Scope

Cloud-client to local-model delegation, HamOS persistent knowledge, specialist tool access, public documentation synchronization, and the finance API upgrade. The reviewed portable implementations are included with this report. Personal runtime data, actual credentials and local client configurations are not.

## Local model MCP integration

Developed a stdio Model Context Protocol bridge enabling an authorized client to delegate narrow inference tasks to local Ollama models. The [published bridge](../applications/local-mcp/README.md) provides model discovery and allowlisted inference. Local models can classify, extract, draft, summarize and independently review while the client remains responsible for coordination and final validation.

```mermaid
flowchart LR
  U[Authorized AI client] --> M[Stdio MCP bridge]
  M --> O[Loopback Ollama]
  O --> R[Answer and inference metrics]
  R --> U
```

Task presets select generation budgets of 256 / 1,024 / 2,048 / 8,192 / 12,288 tokens. A positive explicit override or -1 for uncapped generation is supported; context, memory and timeout still constrain execution. The bridge distinguishes empty, truncated, unconfirmed and normally stopped outputs. It reports model token counts, model-side duration, decode throughput and stop reason without returning hidden reasoning content. Auto disables Qwen thinking and selects low GPT-OSS reasoning. For interactive workloads, the client can delegate lower-complexity work and retain higher-level decisions itself.

Initial Qwen reasoning-mode calls reportedly returned no visible response at their output limit. After adding explicit reasoning controls, the following single trials completed successfully:

| Model | Workload | Reported model time (s) | Input tokens | Output tokens | Decode tok/s |
|---|---|---:|---:|---:|---:|
| Qwen3.5 9B | Fourier explanation | 2.70 | — | 183 | 76.86 |
| Qwen3.5 9B | Classification | 12.77 | 952 | 257 | 76.49 |
| Gemma 4 12B | Draft generation | 52.75 | 2,298 | 309 | 56.57 |

A model-list request through the connected MCP server returned eight installed models, including the embedding model; the text-generation allowlist is separate. The orchestration demonstration used Qwen for classification and Gemma for drafting, with the client producing the final result. These are reported local observations, not controlled end-to-end speed, quality or cloud-usage comparisons. No cloud quota reduction is claimed. The bridge is inference-only: direct MCP-to-vault integration remains a separate future task.

## HamOS knowledge infrastructure

Developed the [HamGPT Knowledge API](../applications/knowledge/README.md), a containerized, role-scoped interface for an Obsidian-compatible private Markdown/PDF vault. A periodically refreshed SQLite index supports chunk-level keyword and semantic matching, using 768-dimensional Nomic embeddings from the CPU-only Ollama service. Reported CPU embedding verification showed zero model VRAM. An embedding failure temporarily falls back to keyword search; list/read access does not depend on indexing.

```mermaid
flowchart TD
  W[Open WebUI specialist] --> A[Role-specific authenticated knowledge API]
  A --> V[(Private Markdown and PDF files)]
  A --> D[(Private SQLite index and append history)]
  A --> C[CPU-only Nomic embeddings]
  G[Public GitHub main] --> S[One-way documentation import]
  S --> V
```

| Role | OpenAPI operations | Access |
|---|---:|---|
| Academic | 9 | Own domain, including candidate deadline extraction |
| Engineering | 8 | Own domain |
| Finance | 8 | Own domain |
| General | 5 | Read-only across all three domains |

Scoped bearer credentials enforce the role boundary independently of the model identity. Tools support bounded note listing/reading, recent changes, hybrid search, new-note creation, research archiving, proposed revisions and append history. The General role has no write endpoints. The implementation does not allow arbitrary file deletion or overwrite. Original local tests reported successful retrieval, note creation and cross-conversation memory. A long GPT-OSS tool call failed while Qwen3.5 9B completed a report creation task. Citation fidelity remains an open issue. Canvas integration is deferred.

The index contains extracted private text and vectors, and append history retains prior note versions. Those runtime artifacts are kept outside Git. The public setup accepts explicit local paths, generates role keys locally rather than including them, and does not print or copy keys automatically. The service is not suitable for internet exposure or multi-tenant use without additional hardening.

## Repository-to-vault synchronization

Developed a [one-way public-document importer](../integrations/SyncHamGPT.md) that shallow-fetches the public HamGPT main branch and imports Markdown, documentation PDFs and benchmark CSVs into the knowledge vault's Engineering domain. It tracks revision and content hashes, avoids unsupported/unsafe paths, preserves locally modified files and retains removed upstream documents. No private vault content is pushed upstream.

Original local synchronization reported 18 imported/eligible public files. The knowledge API subsequently retrieved the documented 74.4% finance context reduction. Retrieval and citation are distinct: the source was found, but final source citation was incomplete.

## Financial intelligence API 1.1.1

Upgraded the [Finance API](../applications/finance/README.md) from two tools to three, introducing `analyze_stock_risk` for USD equities and ETFs. It estimates 21-, 63- and 252-session annualized volatility from adjusted daily log returns and generates three one-year conditional GBM scenarios using 100,000 shared seeded Gaussian draws. The 252-session estimate is used; 21 and 63 sessions provide recent-volatility comparisons.

The historical provider uses the XNYS completed-session calendar. It selects 253 consecutive adjusted closes from 254 candidate sessions, validates data, and may tolerate one missing newest adjusted close using the preceding complete window. Price and volatility dates are separate. Interior gaps, multiple missing sessions, unsupported instruments and invalid annual volatility stop analysis rather than substituting an assumed value. The quote and manual simulation operations remain compatible with the prior API.

The returned data include mean and median ending portfolio values, loss probability, 95% VaR and CVaR, explicit drift and model assumptions, and source/date information. FinancePrompt.txt instructs the agent to make bounded automatic tool calls, report returned values and disclose unavailable data. Estimates are historical scenarios, not price predictions; no order execution or brokerage data access is implemented.

The historical benchmark of 16,005 → 4,092 peak context tokens (74.43% fewer; 11,913 recovered) belongs to [Progress Report 04](Progress_Report_04.md). The new version is not credited with that already published result. Fresh timing and context comparisons for the automatic tool remain pending.

## Verification and publication boundaries

| Check | Result |
|---|---|
| Finance v1.1.1 offline regression suite | 12/12 passed |
| Knowledge API synthetic integration suite | Passed: role/key authorization, traversal rejection, Markdown/PDF reads, search modes, note creation/append history and index removal |
| Standalone MCP bridge mocked suite | 6/6 passed |
| Public-document importer mocked suite | 1/1 passed: filtering, CSV conversion, update and conflict preservation |
| Finance and knowledge setup PowerShell syntax | Passed |
| New live Docker/provider or full workload rerun | Not performed |

A live Git-path fixture could not complete in the restricted publication environment (Git's helper process could not start); the importer logic was tested using mocked Git output instead. Live sync success is reported from the earlier deployment. The public source is intentionally separate from the configured production installation. No changes to that running installation are required for this commit.

The public artifact review excluded runtime credentials, per-client registrations and endpoints, vault contents, actual network and machine identities, private logs, backups, keys, index/history data and one-time installation state. The existing tree's text and archived PDF's extracted text/metadata were screened for recognizable credentials and private device/network markers. This was a bounded current-tree review, not a comprehensive audit of every historical commit, embedded PDF image, dependency or live service. See [security and privacy](SECURITY_AND_PRIVACY.md).

## Next steps

- Benchmark automatic finance analysis and validate narrative numerical fidelity against tool outputs.
- Compare client-only, local-only and delegated workflows on held-out tasks; record end-to-end time, output quality, actual token counts, model residency and failures.
- Harden key rotation, role isolation, prompt-injection handling and outbound data policies. Test revocation, authorization denial and private-data cleanup including cached vectors/history.
- Improve provenance and deterministic citations; retest long model tool calls and cross-chat retrieval.
- Validate private remote access restart recovery, telemetry and hardware-aware scheduling. Continue SSH/Wake-on-LAN and compression experiments without conflating planned and implemented features.
