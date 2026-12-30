# HamGPT — Engineering Progress Report 04

December 30, 2026 (Central Time)

## Scope

Financial intelligence tools, prompt/context efficiency, tool-call reliability, and additional infrastructure verification.

## Financial intelligence API

Developed and deployed a containerized financial intelligence API integrating structured market data retrieval and deterministic Monte Carlo risk modeling with a locally hosted LLM. Reduced peak input token consumption by 74.4% across successive financial research benchmarks while recovering 11,913 tokens of context capacity and eliminating observed retrieval loops.

These are reported results from the development benchmarks, not a general performance guarantee. The original web-search benchmark peaked at 16,005 input/context tokens and the final structured-tool benchmark peaked at 4,092. The tests used successive configurations rather than a randomized controlled comparison.

The [finance implementation](../applications/finance/README.md) is a separate FastAPI service with two read-only OpenAPI tools:

| Tool | Function |
|---|---|
| `get_stock_quote` | Retrieve a compact, timestamped US equity/ETF quote and available valuation fields from Yahoo Finance through yfinance. |
| `run_monte_carlo` | Compute one-year conditional equity price and downside-risk scenarios on CPU using NumPy. |

```mermaid
flowchart LR
    UI[Open WebUI / local LLM] --> F[Finance OpenAPI service]
    F --> Q[Timestamped quote adapter]
    Q --> Y[Yahoo Finance]
    F --> M[NumPy Monte Carlo engine]
    M --> R[Structured scenario outputs]
    Q --> R
    R --> UI
```

The finance service is isolated in a separate Docker project and is not published on a host port. It runs as a non-root user with a read-only filesystem, dropped Linux capabilities, bounded memory and process resources, and a health check. The WebUI container must be explicitly connected to the finance network. The API has no application-layer authentication; restrict the network and WebUI tool access to trusted users.

The quote tool validates symbols, currency, exchange time zone and timestamp/price pairs, preserves unavailable sessions as null, and distinguishes regular, pre-market, after-hours and overnight data. It caches successful responses by minute, limits concurrent quote requests to two, and imposes a 16-second provider timeout. Market quotes can be stale, missing or delayed; no trading or brokerage access is implemented.

## Deterministic risk engine

The simulation uses exact one-year geometric Brownian motion, 100,000 shared Gaussian draws, seed 42, and three drift scenarios (0%, 8%, 15%). It returns simulated mean and median terminal prices, probability of loss, 95% dollar VaR and CVaR. It does not predict prices or account for dividends, transaction costs, taxes or regime changes.

A published test fixture uses an illustrative $627.32 starting price, $10,000 notional and 25% assumed annual volatility. At 8% drift the expected regression outputs are mean price $679.02, probability of loss 42.486%, VaR $3,063.84 and CVaR $3,721.06. VaR is the 95th percentile of loss, not a worst-case loss; CVaR is the mean loss in the modeled tail.

## Financial research benchmark

| Metric | Web-search workflow | Structured finance tools |
|---|---:|---:|
| Configured context | 16,384 | 16,384 |
| Peak input/context tokens | 16,005 | 4,092 |
| Context utilization | 97.69% | 24.98% |
| Context headroom at peak | 379 | 12,292 |
| Reported retrieval/calculation calls | ~10 | 2 |
| Analysis completed | No (retrieval loop; simulation not reached) | Yes |

Successive reported prompt counts in the structured-tool run were 2,024, 3,239, 3,579 and 4,092. The peak reduction is (16,005 - 4,092) / 16,005 = 74.43%; headroom increased by 11,913 tokens without changing the configured context size. Prompt counts are peak per-request context usage, not the total token cost across all tool calls.

The saved finance benchmark transcript shows a quote-tool result followed by a Monte Carlo tool result and a completed response, rather than repeated web retrieval. The simulation was fed the retrieved regular-session price, not a guessed price. The earlier conversation reports all nine checked numerical simulation values matched. The final LLM prose nonetheless contained a date-label error, inconsistent portfolio-value arithmetic/percentage wording, and overconfident VaR interpretation. Deterministic tools improve data and computation reliability but do not eliminate model reporting errors.

## Other recently measured improvements

A separate experiment disabled unused built-in tools while retaining a 16,384-token context. Reported input/context tokens dropped from 11,501 to 355 (96.91% reduction), recovering 11,146 tokens of headroom. Prompt processing time fell from 2.44 to 0.27 seconds and output throughput rose from 68.26 to 73.49 tokens/s. This was a different test from the finance benchmark: do not combine the two savings figures.

A 12-request CUDA/model-switching check under driver 621.47 reported 11/12 valid requests (GPT-OSS 4/5, Qwen 2/2, Gemma 2/2, Nomic 3/3). A recurring CUDA kernel failure was not resolved; no causal driver, VRAM or runtime conclusion is established. Additional recorded per-task generation counts, timings and throughput from the local final benchmark are summarized in [Performance Metrics](../benchmarks/PERFORMANCE.md).

## Infrastructure status

- Telemetry monitor v1 source was located locally: shared sampler, WebSocket dashboard, SQLite history, optional inference timing recorder, sign-in startup and private remote-access scripts. All four packaged telemetry tests passed in its installed environment on this publication date. Dashboard remote loading was reported working by the user after access-policy adjustment; full independent laptop/iPhone WebSocket and reboot tests remain pending. The telemetry source package was not yet published at the time of the finance release.
- CPU-only embeddings and GPU generation coexist in the reported local tests; implementation scripts exist locally and need public-release sanitization.
- SSH recovery and Wake-on-LAN scripts exist, but working remote login and actual wake are not yet established.
- SuperCompress, academic-agent/Obsidian integration, and persistent autonomous monitoring remain evaluation/design work rather than completed features.

## Verification and publication

Reviewed all nine files in the installed finance source directory. No credentials or live account/portfolio records were found in the reviewed source. Generalized the deployment-specific WebUI container name to an explicit launcher parameter and updated the setup guide. The original finance API, provider, tests, container build and Compose service are included. No private logs, saved chat transcripts, market-data caches, device identifiers or user-specific deployment configuration were published.

All five finance unit tests passed locally (Python 3.11.6, NumPy 1.26.3, FastAPI 0.170.4). These cover timestamped session handling, missing/mismatched data, fixed-input risk regression and OpenAPI operations. The prior development session reported a healthy Docker deployment and working quote/simulation integration; this publication did not rerun Docker or live quotes because Docker engine access is restricted in the current environment. The pinned container dependencies were not rebuilt in this publication.

## Source release follow-up — December 30, 2026

Published the [telemetry v1 source](../applications/telemetry/README.md) and [CPU embedding helper](../applications/cpu-embeddings/README.md). The dashboard package contains all 15 installed source/configuration files, with installation instructions adapted to the repository layout. The CPU helper removes the machine-specific root, checks listener ownership before reuse and keeps per-project rollback backups. Four telemetry tests and four hardware-free CPU regression tests passed on the Windows host; PowerShell syntax was also checked. No live service changes, remote access changes, Docker rebuilds or new inference benchmarks were performed. No runtime data or private deployment identifiers were committed.

## Next steps

- Record repeatable end-to-end finance benchmarks including prompt/output counts, time to first token, tool latency, total wall time and answer accuracy.
- Enforce bounded per-turn tool calls and programmatic checks for dates, percentages and portfolio-derived values.
- Add provider failure, stale data, caching and concurrency tests; assess licensed data-source alternatives before broader use.
- Revalidate the published CPU helper on the actual Windows/Docker host and verify remote telemetry WebSockets and restart recovery.
- Validate private remote access, startup/recovery and wake behavior end to end.

See [current development](CURRENT_DEVELOPMENT.md), [performance metrics](../benchmarks/PERFORMANCE.md) and [Progress Report 03](Progress_Report_03.md) for prior infrastructure work.
