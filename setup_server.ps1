[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'
$ollama = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
if (-not (Test-Path $ollama)) { $ollama = 'C:\Users\krin6\AppData\Local\Programs\Ollama\ollama.exe' }
'OLLAMA_EXE=' + $ollama

# 1) Environment: listen on all interfaces (firewall limits exposure), keep model warm 30 min
[Environment]::SetEnvironmentVariable('OLLAMA_HOST', '0.0.0.0:11434', 'User')
[Environment]::SetEnvironmentVariable('OLLAMA_KEEP_ALIVE', '30m', 'User')
$env:OLLAMA_HOST = '0.0.0.0:11434'
$env:OLLAMA_KEEP_ALIVE = '30m'
'ENV_SET OLLAMA_HOST=' + [Environment]::GetEnvironmentVariable('OLLAMA_HOST','User')

# 2) Power: never sleep / hibernate on AC (monitor may turn off)
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change monitor-timeout-ac 10
# Lid close action on AC = do nothing (0). SUB_BUTTONS / LIDACTION GUIDs
powercfg /setacvalueindex SCHEME_CURRENT 4f971e89-eebd-4455-a8de-9e59040e7347 5ca83367-6e45-459f-a27b-476b1d01c936 0
powercfg /setactive SCHEME_CURRENT
'POWER_SET done'

# 3) Firewall: allow 11434 only from Tailscale CGNAT range 100.64.0.0/10 (needs admin; report if it fails)
try {
  $existing = Get-NetFirewallRule -DisplayName 'Ollama Tailscale Only' -ErrorAction SilentlyContinue
  if (-not $existing) {
    New-NetFirewallRule -DisplayName 'Ollama Tailscale Only' -Direction Inbound -Protocol TCP -LocalPort 11434 -RemoteAddress 100.64.0.0/10 -Action Allow -Profile Any -ErrorAction Stop | Out-Null
  }
  'FIREWALL_OK'
} catch {
  'FIREWALL_FAILED: ' + $_.Exception.Message
}

# 4) Autostart: scheduled task at logon running `ollama serve`, restarting on failure.
#    Disable the Ollama tray app shortcut in the Startup folder (found there on
#    2026-12-05) so it does not race the task for port 11434 with old settings.
try {
  $startup = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'
  $lnk = Join-Path $startup 'Ollama.lnk'
  if (Test-Path $lnk) { Rename-Item $lnk 'Ollama.lnk.disabled' -Force; 'STARTUP_LNK_DISABLED' }
} catch { 'STARTUP_LNK_FAILED: ' + $_.Exception.Message }

try {
  $action  = New-ScheduledTaskAction -Execute $ollama -Argument 'serve'
  $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
  $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
  Register-ScheduledTask -TaskName 'OllamaServer' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force -ErrorAction Stop | Out-Null
  'TASK_OK'
} catch {
  'TASK_FAILED: ' + $_.Exception.Message
}

# 5) Restart the server now under the new settings (kill both serve and tray app)
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'ollama*' } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Hidden
Start-Sleep -Seconds 4
'LISTEN_NOW:'
Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess | Format-Table -AutoSize | Out-String
try {
  $tags = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 10
  'MODELS=' + (($tags.models | ForEach-Object { $_.name }) -join ', ')
} catch { 'LOCAL_API_FAILED: ' + $_.Exception.Message }
