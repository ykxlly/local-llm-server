$codeExe = "$env:LOCALAPPDATA\Programs\Microsoft VS Code\Code.exe"
$folder = "C:\Users\krin6\radar-judge"
$action = New-ScheduledTaskAction -Execute $codeExe -Argument "`"$folder`""
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
$task = New-ScheduledTask -Action $action -Principal $principal
Register-ScheduledTask -TaskName "OpenRadarJudgeVSCode" -InputObject $task -Force | Out-Null
Start-ScheduledTask -TaskName "OpenRadarJudgeVSCode"
Start-Sleep -Seconds 10
$info = Get-ScheduledTaskInfo -TaskName "OpenRadarJudgeVSCode"
Write-Output ("LAST_RESULT=" + $info.LastTaskResult)
$count = (Get-Process Code -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Output "CODE_PROCESS_COUNT=$count"
