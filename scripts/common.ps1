$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Set-Location $root
$env:PATH+=";$env:LOCALAPPDATA\Programs\Ollama;$env:ProgramFiles\Docker\Docker\resources\bin;$env:ProgramFiles\Tailscale"
function Require-Success {if($LASTEXITCODE -ne 0){throw "Command failed with exit code $LASTEXITCODE"}}
function Test-PlatformRestartPending {
 $pending=Join-Path $env:windir 'WinSxS\pending.xml'
 if(Test-Path "$env:windir\System32\vmcompute.exe"){return $false}
 if(!(Test-Path $pending -ErrorAction SilentlyContinue)){return $false}
 return [bool](Select-String -LiteralPath $pending -SimpleMatch -Pattern '\System32\vmcompute.exe' -Quiet -ErrorAction SilentlyContinue)
}
function Invoke-Stack {
 $opts=@('compose','--env-file','private/live.env','-f','compose/compose.yaml')
 if(Test-Path private/images.yaml){$opts+=@('-f','private/images.yaml')}
 & docker @opts @args
 Require-Success
}
function Read-Keys {ConvertFrom-StringData (Get-Content private/live.env -Raw)}
function Write-EventLine($msg) { "$(Get-Date -Format o) $msg" | Tee-Object -FilePath logs/deploy.log -Append }
function Wait-Endpoint($url) {
 for($i=0;$i -lt 120;$i++){
  try{Invoke-RestMethod $url -TimeoutSec 4 | Out-Null;return}catch{Start-Sleep 3}
 }
 throw "Not ready: $url. Run scripts\Diagnose.ps1"
}
function New-Key {
 $b=New-Object byte[] 32
 [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
 [BitConverter]::ToString($b).Replace('-','').ToLowerInvariant()
}
function Protect-Directory($path){
 $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
 icacls.exe $path /inheritance:r /grant:r "*$($sid):(OI)(CI)F" '*S-1-5-18:(OI)(CI)F' | Out-Null
 Require-Success
}
function Save-Lock {
 $lines=@('services:')
 foreach($service in 'db','web','flows','search','alerts'){
  $id=Invoke-Stack ps -q $service
  if(!$id){throw "$service unavailable"}
  $img=docker inspect --format '{{.Image}}' $id
  Require-Success
  $digest=docker image inspect --format '{{index .RepoDigests 0}}' $img
  Require-Success
  $lines+="  ${service}:"
  $lines+="    image: $digest"
 }
 $lines | Set-Content private/images.yaml -Encoding ascii
}
function Get-Digest($file){
 $h=[Security.Cryptography.SHA256]::Create()
 $s=[IO.File]::OpenRead($file)
 try{[BitConverter]::ToString($h.ComputeHash($s)).Replace('-','')}finally{$s.Dispose();$h.Dispose()}
}
