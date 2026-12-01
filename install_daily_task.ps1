param(
    [string]$TaskName = "GeoShortsDailyAutopilot",
    [string]$RunTime = "09:00",
    [string]$ProjectDir = "E:\fullpipe"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $ProjectDir)) {
    throw "Project directory not found: $ProjectDir"
}

$Action = New-ScheduledTaskAction `
    -Execute "py" `
    -Argument "daily_scheduler.py --run-now" `
    -WorkingDirectory $ProjectDir

$Trigger = New-ScheduledTaskTrigger -Daily -At $RunTime
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "Daily autonomous geography documentary video generation and YouTube publishing (GeoShorts Studio v3)" `
    -Force

Write-Host "Registered Windows Scheduled Task '$TaskName' to run daily at $RunTime in $ProjectDir" -ForegroundColor Green
