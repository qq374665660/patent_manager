@echo off
setlocal
set "SCRIPT=%~dp0run_tests.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
echo.
echo Done. Log: %~dp0logs\run_tests.log
pause
endlocal
