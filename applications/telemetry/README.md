# HamGPT Telemetry

A Windows monitor for an existing local AI workstation. The read-only dashboard uses FastAPI, a shared sampler, WebSockets, native canvas charts and local assets. No cloud account, frontend build or inference job is needed to monitor hardware.

## Install from the repository

1. Keep LibreHardwareMonitor running on loopback with its JSON endpoint at http://127.0.0.1:8085/data.json. Keep Ollama available if desired. Stop any previous telemetry server on port 8081.
2. In PowerShell, open the `applications/telemetry` directory. Install Python 3.10+ and use a dedicated environment; no administrator rights are needed for the monitor.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest test_monitor
.\.venv\Scripts\python.exe launch.py --open
```

3. Visit http://127.0.0.1:8081 and verify the Live indicator, changing timestamps and hardware fields. Missing sources appear in amber. No sample means the service needs attention.
4. Click Settings for warning levels, display units and refresh. These browser preferences do not change hardware or sampling. Pause freezes the display only. On phones swipe the navigation row and wide tables horizontally. A dash indicates missing data; zero is valid.

The repository package is the extracted monitor source, not an executable installer. It does not overwrite an existing installation or configure Windows services automatically.

## Run again

From PowerShell in the telemetry package directory run one of the following.

```powershell
.\Start.ps1
# Or use Python directly
.\.venv\Scripts\python.exe launch.py --open
```

If pip failed, fix the connectivity or Python issue and run the following in the installed directory. If creation of the virtual environment failed, first run python -m venv .venv here.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest test_monitor
.\.venv\Scripts\python.exe launch.py --open
```

## Optional sign-in startup and recovery

Stop the foreground server first. Run .\Startup.ps1 from the installed folder. It registers a limited Windows task for your account and starts it immediately. It requests up to five restarts at one-minute intervals after failures. Check data\service.log and Task Scheduler for errors. A hung process may require a manual restart. Run .\Startup.ps1 -Remove to stop and unregister this task. If registration is denied, use Task Scheduler under your own account with the installed .venv\Scripts\python.exe as the program, launch.py --background as arguments and the installed directory as Start in. Review scripts before running, and comply with your Windows execution policy.

The task runs after sign-in. Configure LibreHardwareMonitor's own startup separately and verify its web server after reboot. Ollama, Open WebUI and Tailscale keep their existing startup settings. Sleep suspends sampling and remote availability. A locked, awake PC can continue sampling.

## Optional private remote access

The local server binds to 127.0.0.1 only. There is no dashboard password. Local users and permitted tailnet clients can read process names, device names, adapter identifiers, model names and historical readings. Restrict access to trusted devices in your tailnet policy before sharing. Do not use Funnel, a public port forward or public reverse proxy. A LibreHardwareMonitor listener on port 8085 is separate. Check its bind settings and Windows Firewall inbound rules. Keep external inbound access to that sensor API blocked. This package does not change the firewall.

With the dashboard running, run .\Remote.ps1 in the installed folder. Review the prompt. Enter SHARE only if you want to add a Tailscale Serve HTTPS proxy on 10001. It checks the existing config first and leaves ports 443, 8443 and 10000 alone. Use the printed HTTPS address on a connected phone or laptop and verify the Live indicator. Confirm existing endpoints with tailscale serve status. Use .\Remote.ps1 -Remove only to remove the matching dedicated route. If it detects an unexpected route, inspect the configuration manually. Never reset the whole Serve configuration for this app.

## Measurements and limits

- Core nvidia-smi CSV data is sampled at a one-second target. Every ten seconds a separate XML query discovers supported driver fields and GPU processes. Availability varies by device and Windows driver. Fan percentage is a driver reading, RPM requires an exposed sensor. The first NVIDIA GPU drives summary metrics. Raw driver data uses native units, including Celsius. The quick CSV fields use percentages, MiB, watts, MHz and degrees Celsius.
- All sensors traverses LibreHardwareMonitor recursively, including nested controllers. Themed views use English labels and identifiers. If missing, search All sensors. CPU package charts expect the English CPU Package temperature name. Reported minimum and maximum come from LibreHardwareMonitor. Frequencies, limits, SMART fields, hotspots, fans and voltages only appear when exposed. No P/E assignments are guessed.
- psutil provides current logical CPU load, memory, volume use, per-process RSS and CPU share across all logical CPUs. Allow two samples for rates and process CPU values. Counter resets and long gaps skip a rate sample. Network totals include virtual adapters and can double count. Disk and network rates are bytes per second. The overview uses the first volume. Drive capacity, Tailscale state and the assumed Open WebUI health endpoint on local port 3000 refresh every ten seconds. An HTTP result alone does not establish service identity. Edit webui() in collector.py if Open WebUI uses another port.
- History keeps up to 3,600 samples in memory. A local SQLite file stores snapshots of 12 summary metrics about every ten seconds for 30 days, pruned hourly while sampling. The week and month views take one sample per 2 and 5 minutes respectively. Chart statistics and exports cover displayed samples, so brief spikes may be missed. CSV and JSON exports use UTC, Celsius, watts, percentages, MiB for VRAM and bytes per second for I/O. Sensor trees and process lists stay out of the database. Do not commit data, logs, backups, virtual environments or exports.
- /docs is a local endpoint directory. /openapi.json exposes the schema. /api/live and /ws carry the latest snapshot. Original /api/gpu, /api/system, /api/ollama, /api/sensors and /api/history routes remain. Use /api/history?stored=true&seconds=86400 for stored readings. Run one worker only. A slow source can extend the collection cycle. The browser retries closed connections and marks unchanged samples stale after five seconds.

## Optional Ollama timing

The model list comes from /api/ps. An empty list with Online means no models are resident. To measure one real generation, run ollama list and use an installed model name in the following command. This loads the model and uses compute.

```powershell
.\.venv\Scripts\python.exe instrument.py "YOUR_MODEL_NAME"
```

For gateway integration import record from the installed instrument.py. Pass the final Ollama stream object, time.perf_counter() captured before sending, and the same clock captured on the first nonempty visible output chunk. Pass None if that timestamp is unavailable. Generation rate uses eval_count and eval_duration. First visible output includes loading, prompt processing and any prior reasoning. The helper appends only model, timestamp, counts and timing to data/inference.jsonl. Rotate that file manually as needed. The dashboard reads up to 50 recent entries. Existing Open WebUI requests are not intercepted.

## Rollback and tests

Remove the optional remote route and scheduled task if enabled. Stop any foreground monitor. If replacing an older installation, restart it from its own directory using its original instructions. This repository package does not overwrite that installation. Keep or archive the separate monitor-v1 folder for its history.

Run python -m unittest test_monitor in the installed environment to test synthetic readings, rate resets, optional driver parsing, SQLite, HTTP access checks and WebSockets. On actual hardware, compare the dashboard with nvidia-smi and LibreHardwareMonitor. Confirm recovery after stopping and restarting a data source. Verify the phone connection and sign-in task separately.

Reference links: [NVIDIA](https://docs.nvidia.com/deploy/nvidia-smi/), [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor), [Ollama](https://docs.ollama.com/api/ps), [Tailscale](https://tailscale.com/kb/1242/tailscale-serve).

## Source release verification

The extracted package's four synthetic unit tests passed in the installed Python environment during publication. PowerShell scripts were syntax-checked, not executed. No live sensor values, device identifiers, process lists, model metadata, access-policy configuration, databases or logs are distributed. Runtime remote access and startup/recovery still require validation on the actual host.
