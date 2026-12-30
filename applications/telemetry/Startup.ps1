param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$name = 'HamGPT Telemetry v1'
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$task = Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue
if ($Remove) {
    if ($task -and $task.Actions[0].Execute -eq $py) {
        Stop-ScheduledTask -InputObject $task
        Unregister-ScheduledTask -InputObject $task -Confirm:$false
    }
    return
}
if ($task) { throw 'A task with this name exists. No changes made.' }
if (!(Test-Path $py)) { throw 'Install first.' }
if (Get-NetTCPConnection -LocalPort 8081 -State Listen -ErrorAction SilentlyContinue) { throw 'Stop the foreground server with Ctrl+C first.' }
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $py -WorkingDirectory $PSScriptRoot -Argument 'launch.py --background'
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal | Out-Null
Start-ScheduledTask -TaskName $name
Write-Host 'Task registered. Check http://127.0.0.1:8081 and data\service.log.'
