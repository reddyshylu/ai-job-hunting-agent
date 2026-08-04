# Registers two Scheduled Tasks (run this once, as your normal user):
#   JobAgent-Daily    - runs the scrape/score/tailor pipeline at 7:00 AM daily
#                       (also fires as soon as you log on if the 7 AM run was missed)
#   JobAgent-Listener - starts the Telegram reply listener at logon
#
# Usage:  powershell -ExecutionPolicy Bypass -File scripts\setup_windows_tasks.ps1

$root   = Split-Path -Parent $PSScriptRoot
$python = (Get-Command python).Source

$daily = New-ScheduledTaskAction -Execute $python -Argument "src\main.py" -WorkingDirectory $root
$dailyTrigger = New-ScheduledTaskTrigger -Daily -At 7:00AM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 2)
Register-ScheduledTask -TaskName "JobAgent-Daily" -Action $daily -Trigger $dailyTrigger -Settings $settings -Force

$listener = New-ScheduledTaskAction -Execute $python -Argument "src\listener.py" -WorkingDirectory $root
$logonTrigger = New-ScheduledTaskTrigger -AtLogOn
$listenerSettings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Days 365) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "JobAgent-Listener" -Action $listener -Trigger $logonTrigger -Settings $listenerSettings -Force

Write-Host "Done. Tasks 'JobAgent-Daily' (7:00 AM) and 'JobAgent-Listener' (at logon) registered."
Write-Host "Test now with:  python src\main.py"
