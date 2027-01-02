param(
    [Parameter(Mandatory)][string]$Vault,
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_.-]*$')][string]$WebContainer
)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
foreach($folder in 'Academic','Finance','Engineering'){
    $item=Get-Item -LiteralPath (Join-Path $Vault $folder)
    if(!$item.PSIsContainer -or $item.LinkType){throw "Check vault directory $folder"}
}
if(!$WebContainer){
    $found=@(docker ps --format '{{.Names}} {{.Image}}' | Where-Object {$_ -match 'open-webui/open-webui'} | ForEach-Object { ($_ -split ' ')[0] })
    if($found.Count -ne 1){throw 'Start Docker Desktop and Open WebUI or specify -WebContainer NAME.'}
    $WebContainer=$found[0]
}
$nets=docker inspect --format '{{json .NetworkSettings.Networks}}' $WebContainer | ConvertFrom-Json
$network=@($nets.PSObject.Properties.Name | Where-Object {$_ -notin 'bridge','host','none'})[0]
if(!$network){throw 'A user-defined Docker network is required.'}
$env:WEBNET=$network
$env:HAMVAULT=(Resolve-Path $Vault).Path.Replace('\','/')
if(!(Test-Path keys.json)){
    python -c "import json,secrets; json.dump({k:secrets.token_hex(32) for k in ['Academic','Engineering','Finance','General']},open('keys.json','x'))"
    if($LASTEXITCODE){throw 'Python key generation failed.'}
}
docker compose -p hamosknowledge up -d --build
if($LASTEXITCODE){throw 'Docker build or startup failed.'}
$probe=@'
import urllib.request,time,json
for i in range(20):
    try:
        for role,key in json.load(open('/keys.json')).items():
            url='http://127.0.0.1:8096/'+role.lower()
            req=urllib.request.Request(url+'/openapi.json',headers={'Authorization':'Bearer '+key})
            print(role,len(json.load(urllib.request.urlopen(req,timeout=3))['paths']),'tools')
        break
    except Exception:
        if i==19:raise
        time.sleep(1)
'@
$probe | docker compose -p hamosknowledge exec -T knowledge python -
if($LASTEXITCODE){throw 'API failed. Inspect docker compose -p hamosknowledge logs knowledge'}
docker exec $WebContainer python -c "import socket; socket.create_connection(('hamos-knowledge',8096),4).close(); print('Open WebUI can reach HamOS')"
if($LASTEXITCODE){throw 'Open WebUI network test failed.'}
Write-Host 'Register the role-specific OpenAPI connector locally. Read the matching key from keys.json privately; no credential was copied or printed.'
