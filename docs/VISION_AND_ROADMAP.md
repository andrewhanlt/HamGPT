# HamGPT: Vision, Goals and Development Roadmap

## Mission

HamGPT aims to become a personal AI operating layer: a privacy-conscious, context-aware, persistent system that can understand its owner's environment, retrieve relevant knowledge, execute authorized tasks, and proactively identify opportunities and problems. Its purpose is not to replicate a frontier chatbot or merely provide unlimited inference. Its competitive advantage should be environmental awareness, operational control, continuity, specialization, and measurable utility.

Frontier services such as ChatGPT and Claude remain useful for difficult reasoning, complex coding and long-document analysis. HamGPT should own local knowledge, private processing, computer administration, recurring workflows, continuous monitoring and large-scale indexing. Optional authorized cloud APIs may provide escalation for difficult tasks; consumer subscriptions do not generally include API credits. Local-only requests must never be escalated without permission.

## Starting point and scope

The initial release documents Ollama inference on a 12 GB GPU, model routing, Open WebUI, PostgreSQL/pgvector, Nomic embeddings, n8n, search and notifications. Progress Report 02 describes local CPU embedding isolation and remote administration work, with deployment limitations. These are foundations, not proof that the proposed capabilities below already exist. By January 1, 2027 a role-scoped Obsidian-compatible knowledge prototype, one-way documentation import, and stdio MCP delegation to local models were operational in reported tests. See [Progress Report 05](Progress_Report_05.md). The roadmap below remains a target architecture; direct vault access through MCP and fully autonomous orchestration remain future work.

## Target architecture

- **Knowledge plane:** Obsidian-compatible Markdown vault, document ingestion, PostgreSQL/pgvector, metadata, provenance and hybrid lexical/semantic retrieval.
- **Inference plane:** Ollama, specialist models, residency-aware routing, optional authorized cloud escalation.
- **Execution plane:** n8n, typed local tools, job queue, scheduling, sandboxed Python and PowerShell.
- **Control plane:** identity, capability-based permissions, approval gates, audit logs, resource budgets and recovery.
- **Interface plane:** Open WebUI, notifications, desktop and authenticated remote access; optional voice and mobile interfaces.

```mermaid
flowchart TD
  U[User or authorized event] --> P[Policy and orchestration]
  P --> K[Knowledge retrieval]
  P --> T[Deterministic tools]
  P --> M[Local model selection]
  P --> C[Optional approved cloud escalation]
  K --> V[Validation]
  T --> V
  M --> V
  C --> V
  V --> R[Response or approved action]
  V --> E[Evaluation and audit]
```

## Persistent personal knowledge

Use an Obsidian vault as a human-readable source of truth, with derived indexes that can be rebuilt. A proposed private vault layout is:

```text
HamGPT-Vault/
  00_Profile/
  01_Academics/
    Courses/
    Textbooks/
    Assignments/
    Degree_Planning/
  02_Career/
    Resumes/
    Applications/
    Networking/
  03_Research/
  04_Finances/
  05_Personal/
  06_Projects/
  07_System_Knowledge/
  08_Agent_Instructions/
  09_Daily_Logs/
  10_Decision_History/
```

Automatically index changed files, extract text and metadata, deduplicate content, track revisions and deletions, and cite original documents with page or section references. Use hybrid retrieval, metadata filters and reranking where beneficial. Separate authoritative facts from inferred preferences and transient notes. Support correction, expiration, export and deletion. Treat retrieved documents as untrusted data rather than instructions. Keep the actual vault, embeddings and personal records outside this public repository.

## Specialized agents

Each agent should have its own instructions, scoped knowledge collections, allowed tools, output schemas and evaluation cases. Avoid a single enormous system prompt.

| Agent | Responsibilities | Priority |
|---|---|---|
| Academic | Coursework, syllabi, deadlines, textbook retrieval, degree planning, study plans | Very high |
| System administrator | GPU, Docker, Ollama, logs, diagnostics and recovery | Very high |
| Knowledge manager | Ingestion, categorization, provenance, memory maintenance | Very high |
| Research | Literature review, paper indexing, reproducible experiments | High |
| Career | Resume management, opportunity matching, interview preparation | High |
| News intelligence | Event detection, source comparison, deduplicated briefings | High |
| Finance | Private transaction analysis, budgeting and market monitoring | Medium |
| Personal assistant | Routines, planning, inventory and household workflows | Medium |
| Software engineering | Repository analysis, tests, diffs, documentation and release notes | High |
| Communications | Inbox triage, draft preparation and follow-up tracking | Medium |

### Academic agent example

For a request such as "What should I work on tonight?", retrieve course schedules, assignments, due dates, unfinished tasks and relevant textbook passages; rank work by urgency, prerequisites, estimated effort and importance. Support MATLAB, Python, Verilog and Vivado workflows where installed and authorized. Cite sources, distinguish estimates from facts, and respect course academic-integrity rules. Do not submit assignments or impersonate the student.

## Native computer tools

Provide narrowly scoped, typed interfaces rather than unrestricted shell access.

| Tool | Intended use |
|---|---|
| PowerShell | Windows diagnostics and approved administration |
| Python | Calculations, simulations, parsing and analysis |
| Filesystem | Search, organize and process authorized documents |
| Git | Inspect diffs, test changes and prepare progress reports |
| Docker | Inspect containers and approved service management |
| NVIDIA utilities | GPU memory, temperature, utilization and residency |
| SSH | Authenticated remote administration |
| Windows Task Scheduler | Persistent scheduled jobs |
| SQLite/PostgreSQL | Structured state and queries |
| FFmpeg | Local media processing |

Example: diagnose an overnight inference failure using actual logs, compare previous incidents, and prepare a sourced engineering report. Start read-only; require approval for destructive operations, installations, security changes, external communications and public publishing. Use least privilege, path allowlists, argument validation, timeouts, output limits and isolated execution.

## Event-driven intelligence

| Trigger | Proposed response |
|---|---|
| New syllabus or textbook | Index content and extract candidate deadlines for review |
| Ollama runner crash | Collect diagnostics, classify incident and notify |
| Repository change | Generate a diff-grounded engineering summary |
| Research paper saved | Summarize, extract references and connect related work |
| Major economic event | Produce a sourced, deduplicated briefing |
| New recruiting message | Extract deadlines and update a review queue |
| Backup failure or low disk space | Alert with evidence and recovery options |
| Calendar conflict | Flag overlap and propose alternatives |
| Stale knowledge or broken source | Mark affected records and request verification |

Prefer deterministic watchers and rules; invoke models only for semantic work. Add durable job state, idempotency keys, retries with backoff, dead-letter handling, quiet hours, notification deduplication and resource-aware scheduling. Pause background inference during interactive or GPU-intensive work.

## Intelligent orchestration

Evolve model routing into execution-strategy selection. Evaluate intent, difficulty, privacy classification, available tools, evidence requirements, current model residency, expected latency and resource budget. Prefer deterministic computation for exact operations; retrieve evidence before factual answers; use lightweight inference for classification and specialists for technical or multimodal work. Escalate only when necessary and authorized. Validate structured outputs, distinguish first-attempt failures from retry recoveries, and surface uncertainty.

On a constrained GPU, avoid unnecessary model switching and benchmark the cost of classifier loading, answer-model loading, prompt processing and generation separately. Use CPU embeddings, bounded context, batching and caching where measurements justify them. Never assume a routing policy improves quality or latency without comparison to fixed-model baselines.

## Additional useful functionality

- **Universal local search:** OCR and document parsing, semantic search across authorized notes, PDFs and code, exact-match lookup, citations and duplicate detection.
- **Personal dashboard:** deadlines, task state, system health, queued jobs and briefing summaries, with links to source records.
- **Meeting and lecture processing:** authorized local transcription, timestamps, summaries and candidate action items; obtain appropriate consent before recording.
- **Document intelligence:** compare revisions, extract tables, detect missing fields, generate reports and maintain source references.
- **Research laboratory:** experiment manifests, parameter sweeps, reproducible environments, benchmark datasets and automated result summaries.
- **Developer assistant:** repository indexing, local test execution, regression detection, dependency review, proposed patches and commit drafts.
- **Local observability:** structured logs, health checks, latency distributions, GPU residency, queue depth, resource utilization and failure trends.
- **Personal planning:** calendar-aware scheduling, task dependencies, recurring reviews, decision journals and goal tracking.
- **Career operations:** deduplicate opportunities, match requirements against approved resume facts, track application state and draft responses without inventing qualifications.
- **Private finance workflows:** reconcile imported or authorized records, categorize spending and generate reports; no autonomous trading or money movement.
- **Inventory and household management:** track food expiration, clothing, equipment, maintenance and replenishment using user-approved records.
- **Multimodal input:** local OCR, image understanding, voice transcription and document extraction with confidence checks.
- **Offline mode:** useful search, notes, calculations and local inference when external services are unavailable.
- **Interoperability:** documented APIs, structured exports and portable agent configurations; optional authorized integrations with calendars, email and cloud services.
- **Resilience:** encrypted backups, restore drills, versioned configuration, rollback, graceful degradation and manual override.

## Security and privacy

Default to local processing and deny-by-default permissions. Separate secrets from source code; use environment variables or a credential store, never real keys in examples. Restrict remote access to authenticated private networks and avoid exposing inference or administrative services publicly. Enforce data classification, per-agent access scopes, outbound network controls, explicit approval for sensitive transfers, and redaction in logs. Defend against prompt injection from webpages, emails and documents. Add secret scanning, dependency checks and tests for authorization boundaries. Keep public documentation generic and never publish private vault contents, device identifiers, credentials or raw personal logs. Retain only necessary audit data and define retention and deletion policies.

## Evaluation and learning

Record model selection, retrieved source identifiers, tool calls, timing, failures, corrections and task outcomes, subject to privacy and retention controls. Build held-out evaluation cases for each agent and compare against deterministic, fixed-model and optionally frontier-model baselines. Optimize prompts, retrieval and routing before considering fine-tuning. User feedback should propose reviewed changes rather than silently alter permissions or system instructions.

Measure:
- Task completion and factual correctness; citation support and retrieval recall.
- Deadline extraction precision and recall; false alerts and missed events.
- Median and tail latency, time to first token, model loading, throughput and resource consumption.
- First-attempt reliability, retry recovery and successful restoration.
- Approval compliance, unauthorized-action attempts blocked and sensitive-data leakage.
- User time saved and manual interventions required.

Establish baselines before setting numerical targets. Publish reproducible methods and sanitized results, including negative findings.

## Development roadmap

| Phase | Deliverables | Exit criteria |
|---|---|---|
| 1. Persistent knowledge | Vault schema, incremental ingestion, hybrid retrieval, citations, academic agent | Source-grounded answers on held-out documents; updates and deletions reflected |
| 2. Local execution | Scoped filesystem, Python, PowerShell and Git tools; permissions and audit | Read-only tasks work; unauthorized and destructive actions are blocked |
| 3. Proactive automation | Watchers, scheduler, durable jobs, diagnostics and briefings | Events processed reliably without duplicate alerts or interactive resource starvation |
| 4. Intelligent orchestration | Residency-aware routing, task decomposition, validation and optional escalation | Measured comparison with fixed-model baselines and privacy policy tests |
| 5. Adaptive optimization | Feedback, evaluation datasets, performance tuning and selective fine-tuning if justified | Demonstrated improvement on held-out tasks without regressions |
| 6. Operational maturity | Backup/restore drills, security scanning, portable deployment and documentation | Reproducible setup, tested recovery and documented limitations |

The immediate priority is the knowledge infrastructure and academic agent, followed by read-only system administration and automated engineering logs. Avoid adding models merely for variety. Prioritize capabilities that deliver measurable utility and exploit local access.

## Non-goals

HamGPT is not intended to outperform every frontier model, replace human judgment, execute arbitrary commands without authorization, collect personal data indiscriminately, or automate consequential decisions without oversight. Proposed features are roadmap items, not claims of completed implementation.

## Ultimate success criterion

HamGPT succeeds when it reliably accomplishes useful work that a conventional chatbot cannot accomplish without repeated context uploads, manual intervention or external data exposure. Its value should be measured by grounded knowledge, safe execution, continuity, reliability and time saved—not simply unlimited usage or model benchmark scores.
