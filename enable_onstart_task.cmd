@echo off
setlocal
set "SCRIPT=%~dp0enable_onstart_task.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
echo.
echo Done. Log: %~dp0logs\enable_onstart_task.log
pause
endlocal
