[Console]::OutputEncoding=[Text.Encoding]::UTF8
# RadarJudge を常駐タスクとして登録し、起動する。
# 配置先: C:\Users\krin6\radar-judge (server.py が置かれている前提)
# 登録方法は OllamaServer / LocalLLMWorker で実証済みの Register-ScheduledTask 方式。

$dir = "C:\Users\krin6\radar-judge"
$py = "C:\Users\krin6\AppData\Local\Programs\Python\Python311\python.exe"

# --- ファイアウォール規則 (Tailscale 帯域のみ許可) を試す ---
# 管理者権限がないと失敗する。その場合はその旨を出して続行する。
try {
  $existing = Get-NetFirewallRule -DisplayName "RadarJudgeTailscale" -ErrorAction SilentlyContinue
  if (-not $existing) {
    New-NetFirewallRule -DisplayName "RadarJudgeTailscale" -Direction Inbound `
      -Protocol TCP -LocalPort 8765 -RemoteAddress 100.64.0.0/10 `
      -Action Allow -Profile Any -ErrorAction Stop | Out-Null
    "firewall rule added"
  } else {
    "firewall rule already exists"
  }
} catch {
  "firewall rule FAILED: $($_.Exception.Message)"
}

# --- 常駐タスク RadarJudge (旧 schtasks 定義があれば上書き) ---
schtasks /Delete /TN RadarJudge /F 2>$null | Out-Null
$action  = New-ScheduledTaskAction -Execute $py -Argument ('-u "' + $dir + '\server.py"') -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'RadarJudge' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force -ErrorAction Stop | Out-Null
"task registered"

Start-ScheduledTask -TaskName 'RadarJudge'
"task started"
"DONE"
