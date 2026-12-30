# Windows setup

Use a fresh checkout for a new installation. This distribution uses the Docker project name hamgptlocal. Do not run alongside an existing stack on the same ports.

## First run

Use the existing local AI-Infrastructure folder or extract one copy of the ZIP to a permanent, private, non-synced directory on C:. Do not move it after setup. Open a normal Windows PowerShell window in that folder. Review the scripts before running. If Windows marked a downloaded ZIP as internet content, check the source and unblock the trusted archive in Properties before extracting. No permanent execution-policy change is needed.

    powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Install.ps1 -RemoteTools

Omit -RemoteTools to skip Tailscale installation. Run as your regular Windows user. Accept Windows prompts only for the expected publishers. WinGet and an internet connection are required. No payment, cloud AI key or external account access is needed for local use.

1. The installer generates secrets in private/live.env, sets per-user Ollama options and requests WSL installation if missing. If prompted, restart Windows after saving work. Repeat the same command. If WSL fails, run wsl --install --no-distribution in an administrator terminal and check virtualization in Task Manager → Performance → CPU. Run wsl --update if needed.
2. Complete Docker Desktop's first launch and review its personal-use agreement. Choose Linux containers with the WSL 2 engine and enable startup at sign-in. Check Settings → Resources and leave unrelated distributions unchanged. Run the same command again. Keep Ollama enabled in Windows Startup Apps. Sign out and back in once if the Ollama tray was already running when options changed.
3. Allow downloads to finish. At the owner prompt, open http://localhost:5678 immediately, create a unique n8n owner login, then press Enter in the terminal. Do this on a trusted single-user desktop. If an owner already exists unexpectedly, stop. The first run starts stateful services and automated tests. A backup briefly pauses applications.
4. Open http://localhost:3000 and sign in as owner@home.test with ADMINPW from private/live.env. Change the password and save it in a password manager. Never paste the environment file into chat. The dashboard is http://localhost:8787. Sign in at http://localhost:8888 as owner using ALERTPW and subscribe to ai-health.
5. Inspect logs/checks-*.txt, logs/health.json and logs/benchmark-*.csv. A completed installation command alone does not prove readiness. Follow docs/Results.md to finish interactive checks. Only after local checks pass, use integrations/iPhone.md.

## Commands

From this folder, open a session with powershell.exe -NoProfile -ExecutionPolicy RemoteSigned. Use the following inside that session.

    .\scripts\Diagnose.ps1
    .\scripts\Manage.ps1 status
    .\scripts\Verify.ps1 -OnlineSearch
    .\scripts\Benchmark.ps1
    .\scripts\Manage.ps1 drill
    .\scripts\Manage.ps1 restart
    .\scripts\Backup.ps1
    .\scripts\Manage.ps1 gaming
    .\scripts\Manage.ps1 start

The drill briefly stops search. Restart interrupts active chats. Run both during idle time. The online check sends a synthetic query to external engines. See docs/Operations.md for security, recovery and updates.
