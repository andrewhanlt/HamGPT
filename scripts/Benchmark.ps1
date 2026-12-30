. "$PSScriptRoot\common.ps1"
$stamp=Get-Date -Format yyyyMMdd-HHmmss
function Sample-Usage($label){
 $gpu=nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits
 $os=Get-CimInstance Win32_OperatingSystem
 $cpu=(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average
 [pscustomobject]@{phase=$label;time=(Get-Date -Format o);gpuMiB_percent=$gpu;cpuPercent=$cpu;usedRamMiB=[math]::Round(($os.TotalVisibleMemorySize-$os.FreePhysicalMemory)/1024)} | Export-Csv "logs\usage-$stamp.csv" -Append -NoTypeInformation
}
Sample-Usage baseline
docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}' | Set-Content "logs\containers-$stamp.txt"
foreach($model in 'qwen3:4b','nomic-embed-text','qwen2.5vl:7b','gpt-oss:20b'){
 ollama stop $model
 foreach($phase in 'cold','warm'){
  $path='generate'
  $data=@{model=$model;prompt='Describe the water cycle in 50 words.';stream=$false;options=@{num_ctx=4096;num_predict=256;temperature=0}}
  if($model -like 'gpt*'){$data.think='low'}
  if($model -like 'qwen3*'){$data.think=$false}
  if($model -like 'qwen2*'){$data.images=@('iVBORw0KGgoAAAANSUhEUgAAAIAAAACACAIAAABMXPacAAABLElEQVR4nO3RQREAIAzAMIZ/zyAjjzUKetd5J9LVAds1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgDcAagDUAawDWAKwBWAOwBmANwBqANQBrANYArAFYA7AGYA3AGoA1AGsA1gCsAVgDsAZgH8/hAf+bYtS1AAAAAElFTkSuQmCC');$data.prompt='Name the dominant color.'}
  if($model -like 'nomic*'){$path='embed';$data=@{model=$model;input='search_document: Synthetic test of water cycle retrieval.'}}
  $job=Start-Job -ArgumentList $path,($data | ConvertTo-Json -Depth 5 -Compress) -ScriptBlock {param($path,$json)
   $timer=[Diagnostics.Stopwatch]::StartNew()
   $r=Invoke-RestMethod "http://127.0.0.1:11434/api/$path" -Method Post -ContentType application/json -Body $json -TimeoutSec 450
   $r | Add-Member wall $timer.ElapsedMilliseconds -PassThru
  }
  try{
   while($job.State -in 'Running','NotStarted'){Sample-Usage "$model-$phase";Start-Sleep 1}
   $r=Receive-Job $job -ErrorAction Stop
   $proc=(Invoke-RestMethod http://localhost:11434/api/ps).models | Where-Object name -like "$model*"
   [pscustomobject]@{model=$model;phase=$phase;wallMs=$r.wall;loadMs=$r.load_duration/1e6;vramMiB=$proc.size_vram/1MB;gpuResident=($proc.size_vram -gt 0);valid=[bool]($r.response -or $r.embeddings);promptTPS=$(if($r.prompt_eval_duration){$r.prompt_eval_count*1e9/$r.prompt_eval_duration});outputTPS=$(if($r.eval_duration){$r.eval_count*1e9/$r.eval_duration})} | Export-Csv "logs\benchmark-$stamp.csv" -Append -NoTypeInformation
  }finally{Remove-Job $job -Force}
 }
 ollama stop $model
}
Sample-Usage unloaded
