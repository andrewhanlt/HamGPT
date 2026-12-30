. "$PSScriptRoot\common.ps1"
$stamp=Get-Date -Format yyyyMMdd-HHmmss
$dest="$root\backups\$stamp"
$keep=[int](Read-Keys).KEEP
if($keep -lt 1){throw 'Invalid retention'}
New-Item -ItemType Directory $dest | Out-Null
Protect-Directory $dest
$image=docker inspect --format '{{.Image}}' (Invoke-Stack ps -q db)
Require-Success
Write-EventLine "Backup $stamp starting"
$running=@(Invoke-Stack ps --services --status running | Where-Object {$_ -in 'flows','web','alerts','api'})
try{
 if($running.Count){Invoke-Stack stop @running}
 foreach($db in 'personal','flows'){
  Invoke-Stack exec -T db pg_dump -U postgres -Fc -f "/tmp/$db.dump" $db
  Invoke-Stack exec -T db pg_restore -l "/tmp/$db.dump" | Out-Null
  Invoke-Stack cp "db:/tmp/$db.dump" "$dest\$db.dump"
  Invoke-Stack exec -T db rm -f "/tmp/$db.dump"
 }
 foreach($v in 'web','flows','alerts'){
  docker volume inspect "hamgptlocal_$v" | Out-Null
  Require-Success
  docker run --rm --network none -v "hamgptlocal_$($v):/data:ro" -v "$($dest):/save" $image tar -cf "/save/$v.tar" -C /data .
  Require-Success
  tar.exe -tf "$dest\$v.tar" | Out-Null
  Require-Success
 }
 tar.exe -cf "$dest\config.tar" compose config scripts workflows integrations applications tests docs Install.ps1 private
 Require-Success
}finally{if($running.Count){Invoke-Stack start @running}}
Get-ChildItem $dest -File | ForEach-Object {"$(Get-Digest $_.FullName) $($_.Name)"} | Set-Content "$dest\manifest.txt" -Encoding ascii
& "$PSScriptRoot\Restore.ps1" -Snapshot $stamp
Set-Content "$dest\complete" $stamp
Get-ChildItem "$root\backups" -Directory | Where-Object {$_.Name -match '^\d{8}-\d{6}$' -and !($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -and (Test-Path "$($_.FullName)\complete")} | Sort-Object Name -Descending | Select-Object -Skip $keep | ForEach-Object {
 $target=(Resolve-Path $_.FullName).Path
 if((Split-Path $target -Parent) -eq "$root\backups" -and (Get-Content "$target\complete") -eq $_.Name){Remove-Item -LiteralPath $target -Recurse -Force}
}
Write-EventLine "Verified backup $stamp"
