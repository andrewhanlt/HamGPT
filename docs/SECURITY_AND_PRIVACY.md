# Security and privacy

HamGPT publishes source, synthetic fixtures, architecture and selected non-identifying engineering metrics. Personal operational state remains separate. Source availability does not mean a service should be exposed publicly.

## Data and service boundaries

| Component | Permitted access | Sensitive state to keep private |
|---|---|---|
| Original private API | Authenticated approved clients | API tokens, environment files, workflow credentials, database, chat logs |
| Finance | Trusted Docker network, public market data | Local connector configuration, prompts/amounts and internal runtime logs; no brokerage access |
| Knowledge | Dedicated role-specific bearer credentials on private Docker network | The entire vault, keys.json, extracted-text index, vectors, note history, client registrations and user records |
| MCP | Authorized stdio client to localhost Ollama | Actual client configuration, absolute deployment paths, prompts and returned data |
| Telemetry and remote access | Loopback and explicitly authorized private tailnet | Device names, private addresses, policy exports, SSH keys, history and raw metrics |
| Documentation sync | Public repository into private vault | Sync state, local edits and entire vault; no reverse upload |

A local model does not make a cloud-client workflow local-only: the client can receive prompts and answers. Authorize only information appropriate for both sides. Keep role credentials separate, register only necessary tools, restrict audiences, and avoid exposing ports or tool endpoints to the public internet. Finance has no application-layer authentication inside its dedicated network. The knowledge API's General key can read all indexed domains. Prompt instructions are not authorization checks.

Source files and synthetic test fixtures are not secret. Service-local aliases, loopback endpoints, sample prices, engineering measurements and model names are deliberately public when they convey implementation details. Do not publish actual host access URLs, customer/account IDs, private notes, live secrets, raw transcripts, system logs or copied secrets disguised as examples.

## Safe publication

1. Select only reviewed source, generic examples and deliberately sanitized documentation. Avoid blanket `git add .`.
2. Inspect every staged diff and filenames. Keep private environment files, connector exports, databases, keys, logs, vaults and backups outside the repository; ignore rules are supplementary, not a security boundary.
3. Run `python tests/check_publication.py` from the repo root after staging. The basic scanner checks tracked paths and recognizable credential/tailnet patterns, not arbitrary personal data, images or secrets using unrecognized formats.
4. Review document text, metadata, screenshots and synthetic fixtures manually before push. Keep public benchmark samples free of prompts and personal identifiers.
5. If a secret was ever published, revoke or rotate it immediately, review its scope and audit use. Removing a file in a newer commit does not remove earlier Git copies. Review history and seek explicit authorization before any history rewrite.

## Limitations and priorities

The public-release inspection is not a penetration test, dependency audit, or assurance of all prior commits. The project is a single-user prototype. Deploy behind private access controls; test key rotation, least privilege, network isolation and backup/restore. Treat retrieved documents, webpages and model output as untrusted data. Do not grant shell, network or financial-action capabilities solely through a prompt. The index and history may retain data after the original note is deleted; define retention and removal policies before using sensitive records.

Report concerns privately without attaching credentials, actual endpoint identifiers or personal information to a public issue.
