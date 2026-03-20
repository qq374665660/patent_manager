@echo off
setlocal
set "SCRIPT=%~dp0start_server.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
echo.
echo Done. Log: %~dp0logs\start_server.log
pause
endlocal
