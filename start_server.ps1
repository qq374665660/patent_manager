$ErrorActionPreference = "Stop"

$proj = "D:\patent_manager"
$port = $env:PATENT_PORT
if (-not $port) { $port = 1028 }
$logDir = Join-Path $proj "logs"
$logFile = Join-Path $logDir "start_server.log"

function Find-CondaPython {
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
    return $null
}

New-Item -ItemType Directory -Force $logDir | Out-Null

Start-Transcript -Path $logFile -Append
try {
    if (!(Test-Path $proj)) { throw "Project dir not found: $proj" }
    $stopScript = Join-Path $proj "stop_server.ps1"
    $existing = netstat -ano | findstr ":$port" | findstr "LISTENING"
    if ($existing) {
        Write-Host "Port $port already in use. Stopping existing server..."
        & $stopScript
        Start-Sleep -Seconds 1
    }
    $py = Find-CondaPython
    if (-not $py) {
        $py = (Get-Command python -ErrorAction SilentlyContinue).Source
    }
    if (-not $py) {
        throw "Python not found. Install Anaconda/Miniconda or Python and re-run."
    }
    Write-Host "Using python: $py"
    Start-Process -FilePath $py -ArgumentList "$proj\run_server.py" -WorkingDirectory $proj
    Start-Sleep -Seconds 2
    netstat -ano | findstr ":$port" | findstr "LISTENING"
} finally {
    Stop-Transcript | Out-Null
}
