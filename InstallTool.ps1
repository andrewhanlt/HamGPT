$catalogReady=$false
function Install-Tool($id){
 $toolsById=@{
  'Ollama.Ollama'=@('ollama.exe','https://ollama.com/download/windows')
  'Tailscale.Tailscale'=@('tailscale.exe','https://tailscale.com/download/windows')
  'Docker.DockerDesktop'=@('docker.exe','https://docs.docker.com/desktop/setup/install/windows-install/')
 }
 if(!$toolsById.ContainsKey($id)){throw 'Unknown application'}
 $exe,$url=$toolsById[$id]
 $oldTemp=$env:TEMP
 $oldTmp=$env:TMP
 try{
  $scratch=New-Item -ItemType Directory -Path (Join-Path $env:LOCALAPPDATA ('Temp\AISetup-'+[guid]::NewGuid().ToString('N')))
  $env:TEMP=$env:TMP=$scratch.FullName
  if(!$script:catalogReady){
   Write-EventLine 'Refreshing WinGet catalog with a fresh temporary directory'
   winget.exe source update --name winget
   Require-Success
   winget.exe show --exact --id Ollama.Ollama --source winget | Out-Null
   Require-Success
   $script:catalogReady=$true
  }
  Write-EventLine "Installing $id via WinGet"
  winget.exe install --exact --id $id --source winget --no-upgrade
  Require-Success
 }catch{
  Write-EventLine "WinGet failed for $id. $($_.Exception.Message)"
 }finally{
  $env:TEMP=$oldTemp
  $env:TMP=$oldTmp
 }
 if(!(Get-Command $exe -ErrorAction SilentlyContinue)){
  Write-Host "Install $id from the official page: $url"
  if($id -eq 'Ollama.Ollama'){Write-Host 'Choose the Windows installer and keep the default installation location.'}
  try{Start-Process -FilePath $url -WindowStyle Hidden}catch{Write-Warning 'Open the link above in your browser.'}
  Read-Host "Finish installing $id, then press Enter to continue" | Out-Null
  if(!(Get-Command $exe -ErrorAction SilentlyContinue)){throw "Cannot find $exe. Open a new PowerShell window after installation and rerun setup."}
 }
}
