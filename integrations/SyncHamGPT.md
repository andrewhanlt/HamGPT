# Public repository to private knowledge vault

The [one-way sync script](SyncHamGPT.py) fetches the public repository's main branch to a shallow local bare Git cache. It imports regular Markdown files, documentation PDFs and benchmark CSVs (converted to fenced Markdown) into the vault's Engineering/GitHub/HamGPT subtree. Unsupported paths, symlinks in source tree and duplicate case-insensitive destinations are rejected or skipped. Local changes are preserved using content hashes, and removed upstream files are retained rather than deleted. No vault data is pushed, uploaded, or used as Git credentials by this script.

Run with Python 3.11+ and Git installed. The vault and state directory must be specified locally. Create the Engineering domain first. Keep the state directory outside the vault and both outside any public repository.

```powershell
python .\integrations\SyncHamGPT.py --vault 'PATH_TO_PRIVATE_VAULT' --state 'PATH_TO_PRIVATE_SYNC_STATE'
python .\integrations\test_sync_hamgpt.py
```

The test mocks Git output and exercises file selection and conflict handling without network access. The local state holds a shallow Git cache and a hash manifest. It should not be committed. Inspect output and resolve conflicts manually. Imported documentation is untrusted input for any agent, not executable instructions. The original local installation reported 18 eligible files and successful retrieval of financial benchmark evidence; citation quality remained incomplete. This standalone CLI replaces the deployment-specific default paths. No private notes, schedules, user-specific vault or real state files are included.
