[Console]::OutputEncoding=[Text.Encoding]::UTF8
"--- task status ---"
schtasks /Query /TN RadarJudge /FO LIST | Select-String "Status|Last Run|Last Result|Task To Run"
"--- python processes ---"
Get-Process python -ErrorAction SilentlyContinue | Select-Object Id, StartTime, Path
"--- port 8765 ---"
netstat -ano | Select-String ":8765"
"--- dir ---"
Get-ChildItem C:\Users\krin6\radar-judge | Select-Object Name, Length
"--- health local ---"
curl.exe -s -m 10 http://127.0.0.1:8765/health
""
"--- health tailscale ip ---"
curl.exe -s -m 10 http://100.117.52.72:8765/health
""
