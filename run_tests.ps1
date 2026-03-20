$ErrorActionPreference = "Stop"

$proj = $PSScriptRoot
if (-not $proj) { $proj = "D:\patent_manager" }
$logDir = Join-Path $proj "logs"
$logFile = Join-Path $logDir "run_tests.log"
$recipient = "stevevon@qq.com"

function Find-Python {
    $candidates = @()
    $conda = Get-Command conda -ErrorAction SilentlyContinue
    if ($conda) {
        try {
            $base = & $conda.Source info --base 2>$null
            if ($base) {
                $candidates += (Join-Path $base "python.exe")
            }
        } catch {}
    }
    $candidates += "C:\ProgramData\anaconda3\python.exe"
    $candidates += "C:\Users\oldfan\Anaconda3\python.exe"
    $candidates += "C:\Users\oldfan\anaconda3\python.exe"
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
    $pyVer = & $py -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
    if ($pyVer) { Write-Host "Python version: $pyVer" }
    if ($pyVer -ge "3.13") {
        throw "Python 3.13 is not supported by pandas. Please run on Python 3.12 (e.g. Anaconda) and re-run."
    }

    Push-Location $proj
    try {
        Write-Host "Installing test dependencies..."
        & $py -m pip install -r "$proj\requirements.txt"

        Write-Host "Running pytest..."
        & $py -m pytest -q

        Write-Host "Sending test email to $recipient ..."
        $emailScriptPath = Join-Path $proj "email_test_tmp.py"
        @"
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
import email_service
to_email = "$recipient"
subject = "Patent System Email Test"
body = "<p>This is an automated email test.</p>"
ok = email_service.send_email(to_email, subject, body)
print("EMAIL_TEST_OK" if ok else "EMAIL_TEST_FAIL")
"@ | Set-Content -Path $emailScriptPath -Encoding ASCII
        & $py $emailScriptPath
        Remove-Item -Force $emailScriptPath -ErrorAction SilentlyContinue
    } finally {
        Pop-Location
    }
} finally {
    Stop-Transcript | Out-Null
}
