. "$PSScriptRoot\common.ps1"
if($env:DOCKER_HOST -or (docker context inspect --format '{{.Endpoints.docker.Host}}') -notlike 'npipe:*'){throw 'Use local Docker Desktop'}
if((Invoke-Stack ps -q api) -eq $null){throw 'Start the existing stack first'}
[Environment]::SetEnvironmentVariable('OLLAMA_FLASH_ATTENTION','0','User')
Write-EventLine 'Saved Ollama Flash Attention off for this Windows user'
Invoke-Stack up -d --no-deps --build api
Wait-Endpoint http://127.0.0.1:8787/
& "$PSScriptRoot\Verify.ps1" -ImageAndSearchOnly
$latest=Get-ChildItem logs/checks-*.txt | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if(Select-String -Path $latest.FullName -Pattern '^Search citations FAIL'){
 $probe=@'
import requests
for group in ('default','bing,brave,duckduckgo,wikipedia'):
    params={'q':'Which organization develops Python?', 'format':'json'}
    if group!='default':params['engines']=group
    r=requests.get('http://search:8080/search',params=params,timeout=15)
    print(group,r.status_code)
    if r.ok and 'json' in r.headers.get('Content-Type',''):
        d=r.json()
        print('Results:',len(d.get('results',[])))
        for x in d.get('unresponsive_engines',[]):print(str(x[0])[:50],str(x[1])[:90])
'@
 $probe | docker compose --env-file private/live.env -f compose/compose.yaml exec -T api python -
 Require-Success
}
