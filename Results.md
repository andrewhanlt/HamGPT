# Deployment checklist

Run these checks on each new host. See the root README for historical measurements.

| Test | How to verify |
|---|---|
| Windows script syntax, YAML structure, workflow mapping | PowerShell parser, PyYAML and workflow assertions. Docker Compose schema still needs the engine tools. |
| Local HTTP authentication and rejection, bounds, throttling | Real ephemeral loopback requests. Engine and phone credentials tested separately. |
| Routing, error redaction, search attribution and phone forwarding | Mocked upstream dependencies. |
| Isolated file recovery and tamper rejection | Actual Windows tar, staged restore and modified dummy dump rejected. |
| Ollama API, primary generation and NVIDIA acceleration | Install WSL stack and Ollama. Inspect Benchmark CSV for valid output and positive size_vram. Cross-check ollama ps during generation. |
| Open WebUI connection, login and conversation persistence | Run Verify, sign in, send a synthetic message, restart with Manage and reopen the chat. Check streaming and model selection. |
| n8n local AI execution, authorized and unauthorized webhooks | Complete owner step, inspect checks file and run health workflow. |
| PostgreSQL write and retrieval, vector memory, synthetic DB restore | Verify creates isolated random databases, restores a vector and removes only its test data. Semantic test stores a random locker fact and checks the answer and note ID. |
| Document RAG | Upload a text file with “Sample instrument ALTO-87 is stored in box mauve-34.” Attach in a new WebUI chat. Ask for its box and check the file citation. Delete test chat and file. |
| Vision and structured extraction | Verify sends an embedded red synthetic PNG and parses JSON. Review the answers for accuracy. |
| Online search | Run Verify -OnlineSearch. Check numbered URLs support the answer. Repeat with web search enabled in WebUI. |
| ntfy publish and receipt | Verify publishes then polls locally. Inspect subscription separately. |
| Tailscale and iPhone | User login, policy review, certificate approval and physical phone test required. |
| Restart recovery and outage detection | Run Manage restart and drill. Confirm alert, then green search status. Recheck after a real Windows sign-in. |
| Production backup and restore | Check manifest and complete marker, run RecoverVolumes against a snapshot. |
| Unintended public listeners | Review live Windows listeners and firewall filters. From a non-tailnet LAN device verify that all project ports refuse connections. |
| Idle and active resource use | Need model files and running services. Capture baseline after five quiet minutes. |
