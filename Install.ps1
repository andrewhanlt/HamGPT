param([switch]$RemoteTools)
. "$PSScriptRoot\scripts\common.ps1"
foreach($dir in 'private','logs','backups'){
 New-Item -ItemType Directory -Path $dir -Force | Out-Null
 Protect-Directory $dir
}
Write-EventLine 'Preflight'
if (Test-PlatformRestartPending) {
 Write-EventLine 'Virtual Machine Platform installation is pending. Save work and use Start > Power > Restart. Let Windows finish updates, then rerun this installer. If repeated, check Windows Update and the CBS servicing log.'
 return
}
& .\scripts\Diagnose.ps1 | Out-File logs/preflight.txt -Append
$wslReport=((wsl.exe --status | Out-String) -replace '\x00','')
if($wslReport -match 'WSL\s*2 is unable to start since virtualization is not enabled'){
 Write-EventLine 'WSL 2 cannot start. Check Windows Virtual Machine Platform and hypervisor startup. If Task Manager shows virtualization enabled, leave firmware settings unchanged.'
 return
}
if((Get-PSDrive -Name $root.Substring(0,1)).Free -lt 45GB -and !(Test-Path private/live.env)){throw 'Allow 45 GiB free for initial setup'}
if(!(Test-Path private/live.env)){
 $ports=@(3000,5678,8787,8888)
 if(Get-NetTCPConnection -State Listen | Where-Object LocalPort -in $ports){throw 'Required port busy. See preflight.'}
 if(Test-Path private/settings.yml){throw 'Existing configuration. Recover live.env before continuing.'}
 $lines=Get-Content config/example.env.template | ForEach-Object {if($_ -match '^[A-Z_][A-Z0-9_]*=$'){$_+(New-Key)}else{$_}}
 $lines | Set-Content private/live.env -Encoding ascii
}
$keys=Read-Keys
if(!$keys.N8NKEY){throw 'N8NKEY is empty. Restore the original key if n8n has already been deployed.'}
if(!(Test-Path private/settings.yml)){(Get-Content config/settings.yml -Raw).Replace('__RANDOM__',$keys.SEARCHKEY) | Set-Content private/settings.yml -Encoding ascii}
. "$PSScriptRoot\scripts\InstallTool.ps1"
if(!(Get-Command ollama.exe -ErrorAction SilentlyContinue)){Install-Tool Ollama.Ollama}
if($RemoteTools -and !(Get-Command tailscale.exe -ErrorAction SilentlyContinue)){Install-Tool Tailscale.Tailscale}
if(!(Test-Path private/ollama-configured)){
 $settings=@{OLLAMA_HOST='127.0.0.1:11434';OLLAMA_CONTEXT_LENGTH='4096';OLLAMA_MAX_LOADED_MODELS='1';OLLAMA_NUM_PARALLEL='1';OLLAMA_KEEP_ALIVE='3m';OLLAMA_FLASH_ATTENTION='0';OLLAMA_NO_CLOUD='1'}
 foreach($k in $settings.Keys){
  $old=[Environment]::GetEnvironmentVariable($k,'User')
  if($old -and $old -ne $settings[$k]){throw "Review existing $k before proceeding"}
  [Environment]::SetEnvironmentVariable($k,$settings[$k],'User')
  Set-Item "Env:$k" $settings[$k]
 }
 New-Item private/ollama-configured -ItemType File | Out-Null
 Write-EventLine 'Applied per-user single-model limits. Sign out once for existing tray process.'
}
wsl.exe --version | Out-Null
if($LASTEXITCODE -ne 0){
 Write-EventLine 'Requesting Windows elevation for WSL only'
 $proc=Start-Process wsl.exe -ArgumentList '--install --no-distribution' -Verb RunAs -WindowStyle Hidden -PassThru -Wait
 Write-EventLine "WSL returned $($proc.ExitCode). Restart Windows when ready and rerun Install.ps1. For errors run wsl --install --no-distribution from an elevated terminal."
 return
}
if(!(Get-Command docker.exe -ErrorAction SilentlyContinue)){Install-Tool Docker.DockerDesktop}
if(! (Test-Path "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe") -and !(Get-Command docker.exe -ErrorAction SilentlyContinue)){throw 'Restart terminal after Docker installation'}
if((docker context show) -notin 'desktop-linux','default' -or $env:DOCKER_HOST){throw 'Select local Docker Desktop Linux context first'}
if((docker context inspect --format '{{.Endpoints.docker.Host}}') -notlike 'npipe:*'){throw 'Expected local Windows named pipe'}
docker info --format '{{.OSType}}' | Out-Null
if($LASTEXITCODE -ne 0){Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe" -WindowStyle Hidden; Write-EventLine 'Complete Docker first launch, select WSL 2 and start at login. Rerun Install.ps1.';return}
if((docker info --format '{{.OSType}}') -ne 'linux'){throw 'Switch Docker Desktop to Linux containers'}
if(!(Test-Path private/project)){
 if((docker volume ls -q --filter name=hamgptlocal) -or (docker ps -aq --filter label=com.docker.compose.project=hamgptlocal)){throw 'Existing project detected. Restore its original private configuration.'}
 New-Item private/project -ItemType File | Out-Null
}
if(!(Get-Process ollama -ErrorAction SilentlyContinue)){Start-Process ollama.exe -ArgumentList 'serve' -WindowStyle Hidden}
Wait-Endpoint http://127.0.0.1:11434/api/tags
if(Get-NetTCPConnection -LocalPort 11434 -State Listen | Where-Object LocalAddress -notin '127.0.0.1','::1'){throw 'Ollama must be loopback only'}
foreach($m in 'qwen3:4b','nomic-embed-text','qwen2.5vl:7b','gpt-oss:20b'){
 if(!(ollama list | Select-String -SimpleMatch $m)){Write-EventLine "Pulling $m";ollama pull $m;Require-Success}
}
Invoke-Stack config --quiet
Invoke-Stack up -d --build
Wait-Endpoint http://localhost:5678/healthz
Wait-Endpoint http://127.0.0.1:8888/v1/health
Save-Lock
if(!(Test-Path private/alerts-ready)){
 if(!(Test-Path private/alert-user)){
 $env:NTFY_PASSWORD=$keys.ALERTPW
 try{Invoke-Stack exec -T -e NTFY_PASSWORD alerts ntfy user add --role=user owner}finally{Remove-Item Env:NTFY_PASSWORD}
 New-Item private/alert-user -ItemType File | Out-Null
 }
 Invoke-Stack exec -T alerts ntfy access owner ai-health rw
 New-Item private/alerts-ready -ItemType File | Out-Null
}
if(!(Test-Path private/imported)){
 Write-Host 'Open http://localhost:5678 and create your private owner account. Return here once signed in.'
 Read-Host 'Press Enter after account setup' | Out-Null
 $cred=@{id='LocalEngineKey01';name='Local Engine';type='httpHeaderAuth';data=@{name='Authorization';value="Bearer $($keys.ENGINE)"}}
 $json=ConvertTo-Json -InputObject @($cred) -Depth 5 -Compress
 if(!(Test-Path private/seeded)){
 $json | docker compose --env-file private/live.env -f compose/compose.yaml exec -T flows sh -c 'umask 077; cat > /tmp/seed.json && n8n import:credentials --input=/tmp/seed.json; code=$?; rm -f /tmp/seed.json; exit $code'
 Require-Success
 Invoke-Stack exec -T flows n8n import:workflow --separate --input=/seed/
 New-Item private/seeded -ItemType File | Out-Null
 }
 foreach($file in Get-ChildItem workflows/*.json){
  $id=(Get-Content $file -Raw | ConvertFrom-Json).id
  if(!(Test-Path "private/published-$id")){
   Invoke-Stack exec -T flows n8n publish:workflow "--id=$id"
   New-Item "private/published-$id" -ItemType File | Out-Null
  }
 }
 Invoke-Stack restart flows
 New-Item private/imported -ItemType File | Out-Null
}
Wait-Endpoint http://localhost:5678/healthz
Wait-Endpoint http://127.0.0.1:3000/health
Write-EventLine 'Stack started. Testing dependencies.'
& .\scripts\Verify.ps1
try{& .\scripts\Benchmark.ps1}catch{Write-Warning 'Benchmark incomplete. Retry scripts/Benchmark.ps1 after checking GPU and model availability.'}
& .\scripts\Backup.ps1
& .\scripts\Schedule.ps1
Write-EventLine 'Inspect logs and sign into Open WebUI using private/live.env ADMINPW and owner@home.test.'
