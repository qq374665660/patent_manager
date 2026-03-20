@echo off
setlocal
set "SCRIPT=%~dp0stop_server.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
echo.
echo Done. Log: %~dp0logs\stop_server.log
pause
endlocal
