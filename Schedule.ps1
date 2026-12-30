. "$PSScriptRoot\common.ps1"
$name='HamGPT-local-backup'
$action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ('-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File "'+$root+'\scripts\Backup.ps1"')
$prior=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if(!$prior){
 Register-ScheduledTask -TaskName $name -Action $action -Trigger (New-ScheduledTaskTrigger -Daily -At '3:30am') -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 15)) -Description 'Local AI backup while signed in' | Out-Null
}elseif($prior.Actions.Arguments -ne $action.Arguments){throw 'Task name already used elsewhere'}
