# HamGPT CPU-only embeddings

A Windows/Docker Desktop helper that isolates Nomic Embed Text retrieval from GPU generation by running a separate Ollama listener on loopback port 11435. The normal chat service on port 11434 remains unchanged.

## What it does

- Disables CUDA and Vulkan visibility for the new Ollama process.
- Keeps the embedding model warm with a 2,048-token context, one parallel request and one resident model.
- Verifies a 768-dimensional embedding and zero reported model VRAM. Refuses to reuse a listener whose owning process does not match the recorded managed Ollama PID.
- Probes the existing WebUI container through Docker Desktop's host gateway before accepting installation.
- Optionally redirects the original HamGPT memory API embedding call, rebuilds only the API container and preserves a per-project source backup for rollback.
- Optionally starts the CPU process at Windows sign-in; no administrative service installation is required.

## Install

Prerequisites: Windows, Python 3, Ollama, the downloaded `nomic-embed-text:latest` model, Docker Desktop and an existing HamGPT Compose deployment. Review the code and confirm the private environment file exists in the stack directory; never commit that file. The default project root is inferred from the repository layout. If your running stack is elsewhere, provide its directory explicitly.

From the repository root:

```powershell
python applications/cpu-embeddings/HamGPT_CPU.py --install --root .
python applications/cpu-embeddings/HamGPT_CPU.py --check --root .
```

In Open WebUI, set **only the embedding endpoint** to `http://host.docker.internal:11435`. Keep the chat/generation endpoint unchanged. Docker Desktop must be able to reach the host loopback service; if the probe fails, stop and investigate rather than exposing the unauthenticated Ollama API on the LAN. The service binds to 127.0.0.1 and should not be shared through a public proxy.

To also switch the separate HamGPT memory API:

```powershell
python applications/cpu-embeddings/HamGPT_CPU.py --install --memory-api --root .
```

The script expects the original memory API code pattern and refuses unknown versions. The deployment uses the private environment file at `private/live.env`; it is neither supplied nor read into logs by this helper. Only use the correct stack root. Installation and rollback modify the selected stack and/or the current user's startup folder; review the change before running it.

## Verification and rollback

`--check` validates listener ownership, Nomic vector size, reported zero VRAM and connectivity from WebUI. Use `--selftest --root .` to check the source patch and Compose configuration and briefly start/verify CPU Ollama if needed; it can load the model and requires the actual deployment. These commands are not hardware-free unit tests.

To undo, restore the former WebUI embedding endpoint first:

```powershell
python applications/cpu-embeddings/HamGPT_CPU.py --undo --root .
```

This restores the memory API from this release's per-project backup if needed and removes its startup entry. The CPU process may remain active until reboot; the helper intentionally does not terminate a process based only on a stored PID. Existing deployments using an earlier script should keep that script and its original backup for rollback; this release does not migrate the old backup or startup entry automatically. It refuses to replace an earlier startup entry; use the original helper to undo that installation first.

## Evidence

Reported prior local tests measured 39.95 and 29.74 ms embedding latency alongside GPU generation at 70.74 and 71.90 tokens/s, respectively. No GPU eviction or CUDA error was observed in those two trials. These are small, reported observations rather than a controlled comparison. See [Progress Report 02](../../docs/Progress_Report_02.md) and [Performance Metrics](../../benchmarks/PERFORMANCE.md).

The public source generalizes the user-specific root, checks listener ownership and separates backups by root. Runtime changes require verification on the actual Windows/Docker host.

For hardware-free checks, run `python -m unittest test_cpu` from this directory. Four regression tests passed during publication; the real Windows listener, Docker connectivity and startup were not exercised.
