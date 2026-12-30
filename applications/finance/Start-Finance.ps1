param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_.-]*$')]
    [string]$WebContainer
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$web = $WebContainer
$network = 'hamgpt-finance-net'
$running = docker inspect --format '{{.State.Running}}' $web
if ($LASTEXITCODE -ne 0 -or $running -ne 'true') { throw "Start $web first." }
docker compose up -d --build --wait
if ($LASTEXITCODE -ne 0) { throw 'Finance build or health check failed. Check docker compose logs.' }
$attached = docker inspect --format '{{json .NetworkSettings.Networks}}' $web | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Could not inspect WebUI network.' }
if (-not $attached.PSObject.Properties[$network]) {
    docker network connect $network $web
    if ($LASTEXITCODE -ne 0) { throw 'Could not connect WebUI to finance.' }
}
Get-Content -Raw -LiteralPath .\check.py | docker exec -i $web python -
if ($LASTEXITCODE -ne 0) { throw 'WebUI connection or calculation failed.' }
Write-Host 'Open WebUI server URL: http://hamgpt-finance:8788' -ForegroundColor Green
