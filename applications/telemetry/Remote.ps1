param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$state = (& tailscale serve status --json | Out-String)
if ($LASTEXITCODE -ne 0) { throw 'Unable to inspect Serve configuration.' }
$config = $state | ConvertFrom-Json
$port = '10001'
$target = 'http://127.0.0.1:8081'
if ($Remove) {
    $matchesFound = @($config.Web.PSObject.Properties | Where-Object { $_.Name -like '*:10001' })
    if ($matchesFound.Count -ne 1 -or $matchesFound[0].Value.Handlers.'/'.Proxy -ne $target -or @($matchesFound[0].Value.Handlers.PSObject.Properties).Count -ne 1) { throw 'Route differs from the expected single telemetry proxy. Review tailscale serve status.' }
    & tailscale serve --https=10001 off
} else {
    if ($state -match '10001' -or (Get-NetTCPConnection -LocalPort 10001 -State Listen -ErrorAction SilentlyContinue)) { throw 'Port 10001 appears in use. No changes made.' }
    $data = Invoke-RestMethod 'http://127.0.0.1:8081/api/live' -TimeoutSec 5
    if (!$data.metrics.timestamp) { throw 'Start the new dashboard first.' }
    Write-Host 'Permitted tailnet users will see hardware, processes, model names and history.'
    if ((Read-Host 'Enter SHARE to add the tailnet-only proxy on 10001') -ne 'SHARE') { return }
    & tailscale serve --bg --https=10001 $target
}
if ($LASTEXITCODE -ne 0) { throw 'Serve command failed. Inspect tailscale serve status.' }
& tailscale serve status
