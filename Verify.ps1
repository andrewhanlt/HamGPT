param([switch]$OnlineSearch,[switch]$ImageAndSearchOnly,[switch]$NotificationsOnly)
if($NotificationsOnly -and ($OnlineSearch -or $ImageAndSearchOnly)){throw 'Use -NotificationsOnly by itself.'}
. "$PSScriptRoot\common.ps1"
$keys=Read-Keys
$stamp=Get-Date -Format yyyyMMdd-HHmmss
$report="logs\checks-$stamp.txt"
function Check-Step($name,[scriptblock]$test){
 if($NotificationsOnly -and $name -notlike 'ntfy *'){return}
 if($ImageAndSearchOnly -and $name -notin 'Workflow image','Search citations'){return}
 try{& $test | Out-Null; $state='PASS'}catch{
  $state="FAIL at line $($_.InvocationInfo.ScriptLineNumber) $($_.Exception.GetType().Name)"
  if($_.Exception.Response){$state+=" HTTP $([int]$_.Exception.Response.StatusCode)"}
  elseif($_.Exception.Status){$state+=" $($_.Exception.Status)"}
 }
 "$name $state" | Tee-Object -FilePath $report -Append
}
function Ask-Flow($task,$body){
 $payload=[Text.Encoding]::UTF8.GetBytes(($body | ConvertTo-Json -Compress))
 $r=Invoke-RestMethod "http://127.0.0.1:8787/v1/$task" -Method Post -Headers @{Authorization="Bearer $($keys.PHONE)"} -ContentType application/json -Body $payload -TimeoutSec 330
 if(!$r.answer){throw 'Empty answer'}
 return $r
}
Check-Step 'Loopback bindings' {
 foreach($port in 11434,3000,5678,8787,8888){
  $listeners=Get-NetTCPConnection -LocalPort $port -State Listen
  if(!$listeners -or ($listeners | Where-Object LocalAddress -notin '127.0.0.1','::1')){throw 'Check listeners'}
 }
}
Check-Step 'Ollama from Windows' {Invoke-RestMethod http://127.0.0.1:11434/api/tags}
Check-Step 'WebUI to Ollama' {Invoke-Stack exec -T web python -c "import urllib.request; urllib.request.urlopen('http://host.docker.internal:11434/api/tags',timeout=6)"}
Check-Step 'WebUI protected' {
 try{Invoke-RestMethod http://localhost:3000/api/models;throw 'Anonymous allowed'}catch{if([int]$_.Exception.Response.StatusCode -notin 401,403){throw}}
}
foreach($endpoint in 'http://localhost:8787/v1/ask','http://localhost:5678/webhook/local-ask'){
 Check-Step "Unauthorized $endpoint" {
  try{Invoke-RestMethod $endpoint -Method Post -ContentType application/json -Body '{}';throw 'Accepted'}catch{if([int]$_.Exception.Response.StatusCode -notin 401,403){throw}}
 }
}
Check-Step 'Scheduled health route' {
 $s=Ask-Flow health @{}
 $s.services | ConvertTo-Json | Set-Content logs/health.json
 if($s.services.PSObject.Properties.Value -contains $false){throw 'Dependency unavailable'}
}
Check-Step 'Synthetic database recovery' {
 $n='test'+(New-Key).Substring(0,10)
 $m=$n+'copy'
 Invoke-Stack exec -T db createdb -U postgres $n
 try{
  Invoke-Stack exec -T db psql -U postgres -d $n -v ON_ERROR_STOP=1 -c "CREATE EXTENSION vector; CREATE TABLE note AS SELECT '[1,2]'::vector AS v;"
  Invoke-Stack exec -T db pg_dump -U postgres -Fc -f "/tmp/$n.dump" $n
  Invoke-Stack exec -T db createdb -U postgres $m
  try{
   Invoke-Stack exec -T db pg_restore -U postgres --exit-on-error -d $m "/tmp/$n.dump"
   $result=Invoke-Stack exec -T db psql -U postgres -d $m -Atc "SELECT v <-> '[1,2]'::vector FROM note"
   if($result -ne '0'){throw 'Mismatch'}
  }finally{Invoke-Stack exec -T db dropdb -U postgres $m}
 }finally{Invoke-Stack exec -T db dropdb -U postgres $n;Invoke-Stack exec -T db rm -f "/tmp/$n.dump"}
}
function Read-AlertTopic {
 $a=[Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("owner:$($keys.ALERTPW)"))
 $r=Invoke-WebRequest -UseBasicParsing -Headers @{Authorization="Basic $a"} -Uri 'http://127.0.0.1:8888/ai-health/json?poll=1&since=1m' -TimeoutSec 8
 if($r.Content -is [byte[]]){return [Text.Encoding]::UTF8.GetString($r.Content)}
 return $r.Content
}
if($NotificationsOnly){Check-Step 'ntfy topic read' {Read-AlertTopic}}
Check-Step 'ntfy publication and poll' {
 $started=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
 Ask-Flow notify @{}
 $found=$false
 for($attempt=0;$attempt -lt 6;$attempt++){
  foreach($line in ((Read-AlertTopic) -split '\n')){
   if(!$line.Trim()){continue}
   $eventData=$line | ConvertFrom-Json
   if($eventData.time -ge $started -and $eventData.message -eq 'Synthetic AI infrastructure check'){$found=$true;break}
  }
  if($found){break}
  Start-Sleep -Seconds 1
 }
 if(!$found){throw 'Missing'}
}
Check-Step 'Semantic recall through GPT' {
 $tag='Synthetic'+(New-Key).Substring(0,6)
 $note=Ask-Flow store @{text="$tag locker color is turquoise."}
 $id=[long]$note.id
 if($id -lt 1){throw 'No id'}
 try{
  $r=Ask-Flow recall @{text="What shade is the locker for $tag?"}
  if($id -notin $r.notes -or $r.answer -notmatch 'turquoise'){throw 'Check retrieval'}
 }finally{Invoke-Stack exec -T db psql -U postgres -d personal -c "DELETE FROM facts WHERE id=$id AND body LIKE '$tag%'"}
}
foreach($task in 'ask','summary','reply','classify','route','extract','tasks','events','image'){
 Check-Step "Workflow $task" {
  $data=@{text='Classify this as a meeting. Maya meets Ben on Friday at noon. Bring paper.'}
  if($task -eq 'image'){$data=@{text='What is the dominant color?';image='iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAIAAABMXPacAAABLElEQVR4nO3RQREAIAzAMIZ/zyAjjzUKetd5J9LVAds1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgH8/hAf+bYtS1AAAAAElFTkSuQmCC'}}
  if($task -eq 'image'){$data.text='Name the dominant color of this image in one English word.'}
  $r=Ask-Flow $task $data
  if($task -eq 'image'){
   Write-Host "Synthetic image answer: $($r.answer)"
   if($r.answer -notmatch '\bred\b'){throw 'Incorrect color'}
  }
  if($task -in 'tasks','events','extract'){$r.answer | ConvertFrom-Json}
  if($task -eq 'route' -and $r.model -ne 'qwen3:4b'){throw 'Route'}
  "$task $($r.model) $($r.ms) ms" | Add-Content logs/workflow-times.txt
 }
}
if($OnlineSearch -or $ImageAndSearchOnly){Check-Step 'Search citations' {
 $result=Ask-Flow search @{text='Which organization develops Python?'}
 if(!$result.sources){throw 'No sources'}
 Write-Host $result.answer
}}
elseif(!$NotificationsOnly){'Search answer NOT TESTED (use -OnlineSearch)' | Add-Content $report}
if(Select-String -Path $report -Pattern ' FAIL '){Write-Warning "Review $report and logs/health.json before relying on the stack."}
