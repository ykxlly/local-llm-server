$out = @()
$procs = Get-CimInstance Win32_Process -Filter "Name='Code.exe'"
$out += "CIM_CODE_COUNT=" + ($procs | Measure-Object).Count
$logs = Get-ChildItem "$env:APPDATA\Code\logs" -Directory -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 2
foreach ($l in $logs) { $out += "LOGDIR " + $l.Name + " " + $l.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss") }
$out += "NOW=" + (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
$storage = "$env:APPDATA\Code\User\globalStorage\storage.json"
if (Test-Path $storage) {
  $txt = Get-Content $storage -Raw
  if ($txt -match "radar-judge") { $out += "STORAGE_HAS_RADAR_JUDGE=YES" } else { $out += "STORAGE_HAS_RADAR_JUDGE=NO" }
}
$out | Set-Content "C:\Users\krin6\check_vscode_out.txt" -Encoding UTF8
$out | ForEach-Object { Write-Output $_ }
