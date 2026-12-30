param([switch]$ResetOwnerPassword)
. "$PSScriptRoot\common.ps1"
if($env:DOCKER_HOST -or (docker context inspect --format '{{.Endpoints.docker.Host}}') -notlike 'npipe:*'){throw 'Use local Docker Desktop.'}
$saved=(Read-Keys).ALERTPW
if($saved -cnotmatch '^[a-f0-9]{64}$'){throw 'Expected the installer-generated ALERTPW. Nothing changed.'}
if($env:ALERTPW -and $env:ALERTPW -cne $saved){throw 'ALERTPW override detected. Nothing changed.'}
function Test-AlertLogin {
 $basic=[Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("owner:$saved"))
 try{
  Invoke-WebRequest -UseBasicParsing -Headers @{Authorization="Basic $basic"} -Uri 'http://127.0.0.1:8888/ai-health/json?poll=1&since=1m' -MaximumRedirection 0 -TimeoutSec 8 | Out-Null
  return $true
 }catch{
  if([int]$_.Exception.Response.StatusCode -eq 401){return $false}
  throw
 }
}
if(!(Test-AlertLogin)){
 if(!$ResetOwnerPassword){throw 'Login rejected. Use -ResetOwnerPassword to restore the installer password for ntfy owner.'}
 $prior=$env:NTFY_PASSWORD
 try{
  $env:NTFY_PASSWORD=$saved
  Invoke-Stack exec -T -e NTFY_PASSWORD alerts ntfy user change-pass owner
 }finally{$env:NTFY_PASSWORD=$prior}
 if(!(Test-AlertLogin)){throw 'ntfy still rejects the saved login. Stop here.'}
 Write-Host 'ntfy owner login restored.'
}else{Write-Host 'ntfy login already works. No password changed.'}
& "$PSScriptRoot\Verify.ps1" -NotificationsOnly
