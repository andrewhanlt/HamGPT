# HamGPT local-model MCP bridge

A stdio MCP server delegates approved work to a local Ollama instance on loopback. It exposes exactly two tools: `list_local_models` and `ask_local_model`. The client chooses when to delegate; the server does not implement autonomous orchestration or cloud fallback. Only an allowlisted model may be invoked.

## Local setup

Use a separate Python 3.11+ environment. From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py --test
.\.venv\Scripts\python.exe -m unittest test_server
```

The first test requires local Ollama and the default model; the second mocks HTTP and needs no inference. Configure an authorized MCP client for stdio, using the absolute interpreter and server.py paths from your local environment. Local registration is client-specific and intentionally omitted. Never commit your actual client configuration. The published server is standalone; the private one-time installer and its machine-specific target are excluded.

## Tool contract

| Task | Default generation limit |
|---|---:|
| classify | 256 |
| extract | 1,024 |
| general | 2,048 |
| review | 8,192 |
| long | 12,288 |

A positive override sets the output budget; -1 requests uncapped generation within runtime/model/timeout constraints. Context is configured to 16,384, not a guarantee of sufficient remaining space. Default timeout is 330 seconds for HTTP read/write/pool operations and 5 seconds for connection. Keep-alive is 10 minutes. Auto selects low reasoning for GPT-OSS and disables Qwen thinking. Other models retain native defaults unless a supported override is specified.

The response reports input/output token counts, model, elapsed model time, decode throughput, stop reason, truncation, empty response, and presence (not contents) of hidden thinking. Only status `ok` confirms a nonempty response with a normal stop. Treat other statuses as partial or failed; do not retry blindly. Even successful output requires validation, particularly for quantitative claims, citations and actions.

## Privacy and scope

Ollama is contacted on loopback with environment proxies disabled. This is not a public HTTP service and includes no filesystem, shell, vault, finance, email, or calendar tools. MCP-client transport and data processing are separate trust boundaries: an external client can already see the prompt and may receive the result. Local inference does not imply that the entire workflow is private. Send only material approved for the client and model; exclude secrets, identifiable records and unnecessary context. Keep inference prompts, responses, logs, actual MCP registrations and credentials out of Git. No personal configuration is included.

See [Progress Report 05](../../docs/Progress_Report_05.md) for the reported integration tests and limitations.
