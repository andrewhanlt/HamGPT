. "$PSScriptRoot\common.ps1"
if(Get-Process -Name 'ollama app','ollama' -ErrorAction SilentlyContinue){
 throw 'Quit Ollama from the Windows tray, wait for it to exit, then retry. Leave Docker running.'
}
$app=Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama app.exe'
if(!(Test-Path $app)){throw 'Ollama app not found'}
$old=$env:OLLAMA_FLASH_ATTENTION
try{
 $env:OLLAMA_FLASH_ATTENTION='0'
 Start-Process -FilePath $app -WindowStyle Hidden
}finally{$env:OLLAMA_FLASH_ATTENTION=$old}
Wait-Endpoint http://127.0.0.1:11434/api/tags
Write-EventLine 'Retesting with Flash Attention disabled for this Ollama session'
try {
 $probe=@'
import requests
r=requests.get('http://search:8080/search',params={'q':'Which organization develops Python?','format':'json'},timeout=13)
print('SearXNG HTTP',r.status_code,r.headers.get('Content-Type',''))
if r.ok and 'json' in r.headers.get('Content-Type',''):
 d=r.json()
 print('Result count',len(d.get('results',[])),'unresponsive engines',len(d.get('unresponsive_engines',[])))
'@
 $probe | docker compose --env-file private/live.env -f compose/compose.yaml exec -T api python -
 Require-Success
}catch{Write-Warning 'Isolated search probe failed. Continuing with workflow checks.'}
& "$PSScriptRoot\Verify.ps1" -OnlineSearch
