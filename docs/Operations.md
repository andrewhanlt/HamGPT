# Operations and recovery

Run commands from the project in Windows PowerShell as the installing user. Dot-source .\scripts\common.ps1 to use Invoke-Stack. Do not share docker inspect, rendered Compose config, execution payloads or environment dumps. They can reveal credentials. Keep private, logs and backups on an encrypted, non-synced disk. Windows ACLs restrict these directories to your user and SYSTEM. Files inside are not independently encrypted. Local administrators, Docker operators and malware acting as your user remain trusted. Do not grant others Docker access.

## Startup and maintenance

Docker Desktop and Ollama should start at Windows sign-in. Containers use unless-stopped. A manual stop persists. This is not a boot-before-login server. Confirm the WSL 2 engine in Desktop and check Docker stats. Container limits leave room for CPU inference and ordinary Windows use. No global .wslconfig changes are made.

Every week inspect checks, disk space, failed executions, last successful backup and schedule status. Execution content saving is disabled, pruning is set to 72 hours and container logs rotate. Health runs every five minutes. n8n cannot report its own complete outage and alerts cannot report loss of ntfy. The dashboard samples live state when opened. Open localhost:8787 if notifications go quiet. GPU and desktop metrics come from Diagnose and Benchmark.

Monthly review release notes, update pinned tags in compose/compose.yaml intentionally, then run .\scripts\Manage.ps1 update. This backs up, pulls configured tags, builds, records new image digests and checks the services. No unattended upgrades. Previous image references are saved in private/previous.yaml. Avoid running older applications against a migrated database. Test a recovery first. Use WinGet for native updates. Save model IDs before manually running ollama pull. Re-run Benchmark and Verify. Use Git only on source files and inspect git status before committing. Never force-add ignored paths.

## Backup

.\scripts\Backup.ps1 runs after installation and by scheduled task HamGPT-local-backup at 03:30 local while signed in. Check Get-ScheduledTaskInfo -TaskName HamGPT-local-backup. Keep Docker running. The backup pauses only running application services while capturing PostgreSQL custom dumps, web, flows and alerts volumes plus configuration and private keys. Models are excluded. SHA-256 checks detect accidental changes, not malicious replacement of both files and manifest. KEEP in private/live.env defaults to seven successful copies. Failed copies need inspection. A backup on C: cannot survive failure of C:. Keep a second encrypted offline copy, including the n8n key. Do not upload private backups here.

## Recovery

1. Select a timestamp with a complete marker. Replace the example stamp below. Verify the original backup source is trusted. Keep the current instance intact.
2. Run .\scripts\Restore.ps1 -Snapshot 20261217-033000 -Stage to check hashes and unpack into a new private/recovery-... directory. Repeated staging refuses an existing directory.
3. On a working stack run .\scripts\RecoverVolumes.ps1 -Snapshot 20261217-033000. This creates uniquely named volumes and an offline database container, restores both dumps without original ownership and stops the isolated container. Record its name and inspect table counts. No production volume is replaced. These isolated copies contain secrets and consume disk.
4. For full disaster recovery, use a clean Windows environment. Copy the staged config tree to a protected directory, preserving private/live.env and private/images.yaml. Reapply restricted permissions to private. Install the Windows dependencies and start Docker. Do not rerun first-time credential generation. In that folder run the following against a NEW, EMPTY project only. Verify there are no existing hamgptlocal volumes. Use the original backup directory as $src.

    . .\scripts\common.ps1
    if(docker volume ls -q --filter name=hamgptlocal){throw 'Existing volumes'}
    Invoke-Stack up -d db
    # Wait for db to report healthy in Invoke-Stack ps.
    foreach($d in 'personal','flows'){
      Invoke-Stack cp "$src\$d.dump" "db:/tmp/$d.dump"
      Invoke-Stack exec -T db pg_restore -U postgres -d $d --clean --if-exists --exit-on-error "/tmp/$d.dump"
    }
    $img=docker inspect --format '{{.Image}}' (Invoke-Stack ps -q db)
    foreach($v in 'web','alerts','flows'){
      docker volume create "hamgptlocal_$v"
      docker run --rm --network none -v "hamgptlocal_$($v):/target" -v "$($src):/save:ro" $img tar -xf "/save/$v.tar" -C /target
      Require-Success
    }
    Invoke-Stack up -d --build

Reapply native Ollama environment settings from Install and pull the four model tags. Check logins, existing notes, file citations and workflows with Verify before enabling remote access. Register Schedule on the new host. Never run the clean restore against production.

## Troubleshooting and rollback

- Run .\scripts\Diagnose.ps1 and Invoke-Stack ps. Inspect Invoke-Stack logs --tail 40 SERVICE privately. If Docker is not ready, finish first launch and check wsl --version. Do not reset distributions.
- If the desktop can access Ollama but containers cannot, test Invoke-Stack exec -T api python -c "import requests; print(requests.get('http://host.docker.internal:11434/api/tags').status_code)". Check the Docker Desktop backend and VPN. Keep localhost binding. Do not change to 0.0.0.0 or disable a firewall.
- If the primary model stalls, unload other models, reduce context, check GPU drivers and retry. A positive GPU allocation and mixed CPU/GPU in ollama ps is expected on a 12 GB card. A CPU-only result needs investigation.
- A 401 means check the correct credential. For webhook 404 check publication and restart flows. For search failures try another public query after a minute. Engines may throttle or block SearXNG.
- Disable remote routes individually with tailscale serve --https=443 off and repeat for 8443 and 10000 if used. Disable-ScheduledTask -TaskName HamGPT-local-backup stops scheduled backups. Invoke-Stack down removes project containers while retaining named data. Never add -v unless deliberately erasing data. Remove only per-user Ollama settings created during this installation after reviewing the settings block. Leave shared Windows components in place.

## Security limits

Only loopback ports are published. Database and raw search remain internal. API tokens are bearer secrets. The phone token grants all listed workflows, including reading and adding notes, so revoke it if lost by replacing PHONE with a new random key and recreating api. Do not share that shortcut. No generic shell, messaging, calendar or account tool is connected. Treat all AI output as suggestions. Search queries leave the computer. Snippets are bounded, citations come from result URLs and the custom search route never executes page instructions or fetches arbitrary supplied links. Prompt instructions cannot guarantee immunity to injection. Check sources before using them. Keep WebUI tools disabled and never enable automatic actions on retrieved text.
