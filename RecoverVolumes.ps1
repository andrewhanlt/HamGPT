param([Parameter(Mandatory)][ValidatePattern('^\d{8}-\d{6}$')]$Snapshot)
. "$PSScriptRoot\common.ps1"
& "$PSScriptRoot\Restore.ps1" -Snapshot $Snapshot
$src="$root\backups\$Snapshot"
$name='recovery'+(New-Key).Substring(0,12)
$image=docker inspect --format '{{.Image}}' (Invoke-Stack ps -q db)
Require-Success
foreach($v in 'web','flows','alerts'){
 docker volume create "$($name)_$v"
 Require-Success
 docker run --rm --network none -v "$($name)_$($v):/target" -v "$($src):/save:ro" $image tar -xf "/save/$v.tar" -C /target
 Require-Success
}
docker volume create "$($name)_db"
Require-Success
$env:POSTGRES_PASSWORD=New-Key
try{
 docker run -d --name $name --network none -e POSTGRES_PASSWORD -v "$($name)_db:/var/lib/postgresql/data" -v "$($src):/save:ro" $image
 Require-Success
}finally{Remove-Item Env:POSTGRES_PASSWORD}
try{
 for($i=0;$i -lt 60;$i++){docker exec $name pg_isready -h 127.0.0.1 -U postgres | Out-Null;if($LASTEXITCODE -eq 0){break};Start-Sleep 2}
 foreach($db in 'personal','flows'){
  docker exec $name createdb -U postgres $db
  Require-Success
  docker exec $name pg_restore -U postgres --exit-on-error --no-owner --no-acl -d $db "/save/$db.dump"
  Require-Success
  docker exec $name psql -U postgres -d $db -c 'SELECT count(*) FROM information_schema.tables WHERE table_schema=current_schema()'
  Require-Success
 }
 Write-EventLine "Isolated recovery $name succeeded. Retained offline for inspection."
}finally{docker stop $name}
