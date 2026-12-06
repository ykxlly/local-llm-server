$url = "http://100.117.52.72:8765/health"
$action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c start $url"
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$task = New-ScheduledTask -Action $action -Principal $principal
Register-ScheduledTask -TaskName "OpenRadarLink" -InputObject $task -Force | Out-Null
Start-ScheduledTask -TaskName "OpenRadarLink"
Start-Sleep -Seconds 5
Unregister-ScheduledTask -TaskName "OpenRadarLink" -Confirm:$false
Write-Output "OPENED $url"
