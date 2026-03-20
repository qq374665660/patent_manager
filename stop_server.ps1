$ErrorActionPreference = "Stop"

$proj = $PSScriptRoot
if (-not $proj) { $proj = "D:\patent_manager" }
$port = $env:PATENT_PORT
if (-not $port) { $port = 1028 }
$logDir = Join-Path $proj "logs"
$logFile = Join-Path $logDir "stop_server.log"

New-Item -ItemType Directory -Force $logDir | Out-Null

Start-Transcript -Path $logFile -Append
try {
    $lines = netstat -ano | findstr ":$port" | findstr "LISTENING"
    if (-not $lines) {
        Write-Host "No process is listening on port $port."
        return
    }
    $pids = @()
    foreach ($line in $lines) {
        $parts = $line -split "\s+"
        if ($parts.Length -ge 5) {
            $procId = $parts[-1]
            if ($procId -match "^\d+$" -and $procId -ne "0") { $pids += $procId }
        }
    }
    try {
        $extra = Get-CimInstance Win32_Process | Where-Object {
            $_.CommandLine -and $_.CommandLine -match "run_server\.py" -and $_.CommandLine -match [regex]::Escape("$port")
        }
        if ($extra) { $pids += $extra.ProcessId }
    } catch {
        Write-Host "Warning: failed to query process list. $_"
    }
    $pids = $pids | Sort-Object -Unique
    if ($pids.Count -eq 0) {
        Write-Host "No PID found for port $port."
        return
    }
    foreach ($procId in $pids) {
        Write-Host "Stopping PID $procId ..."
        taskkill /PID $procId /F | Out-Null
    }
    Write-Host "Stopped: $($pids -join ', ')"
} finally {
    Stop-Transcript | Out-Null
}
