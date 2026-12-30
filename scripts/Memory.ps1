param([ValidateSet('list','export','correct','delete')][string]$Mode='list',[long]$Id,[string]$Text,[switch]$ConfirmDelete)
. "$PSScriptRoot\common.ps1"
if($Mode -in 'correct','delete' -and $Id -lt 1){throw 'Specify a positive Id'}
switch($Mode){
 list {Invoke-Stack exec -T db psql -U memory -d personal -c 'SELECT id,body,category,created FROM facts ORDER BY id'}
 export {
  Invoke-Stack exec -T db psql -U memory -d personal -c '\copy (SELECT id,body,category,created FROM facts ORDER BY id) TO /tmp/notes.csv CSV HEADER'
  Invoke-Stack cp db:/tmp/notes.csv "private/notes-$(Get-Date -Format yyyyMMddHHmmss).csv"
  Invoke-Stack exec -T db rm -f /tmp/notes.csv
 }
 delete {if(!$ConfirmDelete){throw 'Review the row and use -ConfirmDelete to delete it'};Invoke-Stack exec -T db psql -U memory -d personal -c "DELETE FROM facts WHERE id=$Id"}
 correct {
  if(!$Text -or $Text.Length -gt 2000){throw 'Supply replacement text up to 2000 characters'}
  $b64=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Text))
  $b64 | docker compose --env-file private/live.env -f compose/compose.yaml exec -T api python -c "import sys,server,base64; t=base64.b64decode(sys.stdin.read()).decode(); c=server.db(); r=c.execute('UPDATE facts SET body=%s,embedding=%s::vector WHERE id=%s',(t,server.vector(t),$Id)); assert r.rowcount==1; c.commit()"
  Require-Success
 }
}
