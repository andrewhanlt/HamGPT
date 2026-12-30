. "$PSScriptRoot\common.ps1"
$ErrorActionPreference='Continue'
Get-Date
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' | Select-Object DisplayVersion,CurrentBuild,UBR,EditionID
Get-CimInstance Win32_Processor | Select-Object Name,VirtualizationFirmwareEnabled
Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory
Get-PhysicalDisk | Select-Object FriendlyName,MediaType,Size
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Free
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.used,utilization.gpu --format=csv
$PSVersionTable.PSVersion
Get-Command python,git,winget,docker,ollama,tailscale -ErrorAction SilentlyContinue | Select-Object Source,Version
wsl --status
wsl --version
Get-NetTCPConnection -State Listen | Where-Object LocalPort -in 3000,5678,8888,8787,11434,5432,8080 | Select-Object LocalAddress,LocalPort
try {
 Get-NetFirewallPortFilter -ErrorAction Stop | Where-Object LocalPort -in 3000,5678,8888,8787,11434,5432,8080 | Get-NetFirewallRule -ErrorAction Stop | Select-Object DisplayName,Direction,Enabled,Action
} catch {
 $notice="Optional firewall inventory unavailable ($($_.Exception.GetType().Name)). No rules changed."
 Write-Warning $notice
 Write-Output $notice
}
if(Get-Command ollama -ErrorAction SilentlyContinue){ollama list;ollama ps}
if((Get-Command docker -ErrorAction SilentlyContinue) -and !$env:DOCKER_HOST -and (docker context inspect --format '{{.Endpoints.docker.Host}}') -like 'npipe:*'){
 docker version;docker ps -a --format '{{.Names}} {{.Image}} {{.Status}}';docker volume ls;docker network ls;docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}'
}
