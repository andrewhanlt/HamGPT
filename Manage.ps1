param([ValidateSet('start','stop','update','gaming','status','restart','drill')][string]$Mode='status')
. "$PSScriptRoot\common.ps1"
switch($Mode){
 start {Invoke-Stack up -d}
 stop {Invoke-Stack stop}
 status {Invoke-Stack ps;ollama ps;nvidia-smi}
 gaming {Invoke-Stack stop;foreach($m in 'gpt-oss:20b','qwen3:4b','qwen2.5vl:7b','nomic-embed-text'){ollama stop $m}}
 restart {Invoke-Stack restart;Wait-Endpoint http://localhost:5678/healthz;Wait-Endpoint http://localhost:3000/health;& .\scripts\Verify.ps1}
 drill {
  try{
   Invoke-Stack stop search
   $resp=Invoke-RestMethod http://localhost:8787/v1/health -Method Post -Headers @{Authorization="Bearer $((Read-Keys).PHONE)"} -Body '{}' -ContentType application/json
   if($resp.services.search -ne $false){throw 'Outage missed'}
   Write-EventLine 'Search outage detected'
  }finally{Invoke-Stack start search}
 }
 update {
  & .\scripts\Backup.ps1
  Copy-Item private/images.yaml private/previous.yaml -Force
  docker compose --env-file private/live.env -f compose/compose.yaml pull --ignore-buildable
  Require-Success
  docker compose --env-file private/live.env -f compose/compose.yaml up -d --build
  Require-Success
  Save-Lock
  Wait-Endpoint http://localhost:5678/healthz
  Wait-Endpoint http://localhost:3000/health
  & .\scripts\Verify.ps1
 }
}
