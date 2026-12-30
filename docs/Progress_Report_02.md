# HamGPT — Engineering Progress Report 02

December 29, 2026 (Central Time)

## Scope

Changes investigated after initial release `05605927f5138d241466b2ca1fd5201a3143b99e`. This report documents local work; it does not imply that the new implementation scripts are included in this commit.

## CPU embedding isolation

The local deployment separates GPU chat inference (Ollama port 11434) from CPU-only Nomic Embed Text inference (port 11435). The CPU service binds to loopback, disables CUDA/Vulkan, and validates 768-dimensional embeddings and zero reported model VRAM. The API patch is designed to direct memory embeddings to the CPU endpoint, retain a backup, and rebuild the API. Container connectivity is checked separately.

Reported local end-to-end measurements:

| Measurement | Trial 1 | Trial 2 |
|---|---:|---:|
| Embedding latency | 39.95 ms | 29.74 ms |
| GPU generation throughput | 70.74 tokens/s | 71.90 tokens/s |

Qwen reportedly remained resident, with no observed eviction or CUDA errors during these checks. These are two reported observations, not a controlled CPU-versus-GPU comparison. Raw logs have not been independently reviewed for this commit.

## Remote administration

A PowerShell provisioning script was developed for Tailscale-restricted SSH on port 2222, public-key authentication, disabled password authentication and forwarding restrictions. It validates configuration, firewall scope and listener state. Windows OpenSSH service startup failed during installation. A separate standalone OpenSSH 10.4 preview recovery script was prepared with signature/hash verification, configuration checks and rollback on startup or listener failure. Successful deployment of that recovery path has not yet been established. Private addresses, usernames and keys are intentionally omitted.

## Next steps

- Publish sanitized implementation scripts after reviewing their exact source and configuration defaults.
- Verify CPU embedding connectivity from each relevant container and record raw measurements under repeated mixed workloads.
- Confirm SSH recovery, firewall scope and authentication from a remote client before claiming deployment success.
- Evaluate model switching against a fixed-model baseline; calibrate routing confidence on unseen prompts.
- Academic agent and Obsidian knowledge-base integration remain design-stage work.

## Evidence limitations

This report is based on the local development session and reported test results. No live inference or remote SSH tests were rerun during publication. The initial release remains unchanged; this is a documentation-only commit.
