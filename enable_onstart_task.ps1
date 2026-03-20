$ErrorActionPreference = "Stop"

$proj = $PSScriptRoot
if (-not $proj) { $proj = "D:\patent_manager" }
$logDir = Join-Path $proj "logs"
$logFile = Join-Path $logDir "enable_onstart_task.log"
$taskName = "PatentManager"

function Find-Python {
    $candidates = @()
    $conda = Get-Command conda -ErrorAction SilentlyContinue
    if ($conda) {
        try {
            $base = & $conda.Source info --base 2>$null
            if ($base) {
                $candidates += (Join-Path $base "pythonw.exe")
                $candidates += (Join-Path $base "python.exe")
            }
        } catch {}
    }
    $candidates += "C:\ProgramData\anaconda3\pythonw.exe"
    $candidates += "C:\ProgramData\anaconda3\python.exe"
    $candidates += "C:\Users\oldfan\Anaconda3\pythonw.exe"
    $candidates += "C:\Users\oldfan\Anaconda3\python.exe"
    $candidates += "C:\Users\oldfan\anaconda3\pythonw.exe"
    $candidates += "C:\Users\oldfan\anaconda3\python.exe"
    $candidates += "C:\Users\oldfan\Miniconda3\pythonw.exe"
    $candidates += "C:\Users\oldfan\Miniconda3\python.exe"
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

New-Item -ItemType Directory -Force $logDir | Out-Null

Start-Transcript -Path $logFile -Append
try {
    if (!(Test-Path $proj)) { throw "Project dir not found: $proj" }
    $py = Find-Python
    if (-not $py) { throw "Python not found. Install Python/Conda and re-run." }
    Write-Host "Using python: $py"
    $taskCmd = "`"$py`" `"$proj\run_server.py`""
    Write-Host "Creating ONSTART task: $taskName"
    schtasks /Create /TN $taskName /SC ONSTART /RU SYSTEM /RL HIGHEST /TR $taskCmd /F
    schtasks /Query /TN $taskName
} finally {
    Stop-Transcript | Out-Null
}
