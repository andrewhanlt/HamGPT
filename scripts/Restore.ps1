param([Parameter(Mandatory)][ValidatePattern('^\d{8}-\d{6}$')]$Snapshot,[switch]$Stage)
. "$PSScriptRoot\common.ps1"
$src="$root\backups\$Snapshot"
$manifest=Get-Content "$src\manifest.txt"
foreach($file in 'web.tar','flows.tar','alerts.tar','config.tar','personal.dump','flows.dump'){
 if("$(Get-Digest "$src\$file") $file" -notin $manifest){throw "Integrity failure $file"}
}
if(!$Stage){return}
$dest="$root\private\recovery-$Snapshot"
New-Item -ItemType Directory $dest | Out-Null
foreach($v in 'web','flows','alerts','config'){
 New-Item -ItemType Directory "$dest\$v" | Out-Null
 tar.exe -xf "$src\$v.tar" -C "$dest\$v"
 Require-Success
}
Copy-Item "$src\*.dump" $dest
Write-Host "Recovered to isolated fixture. Live data unchanged."
