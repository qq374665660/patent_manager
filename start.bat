@echo off
setlocal
pushd %~dp0
echo Starting Patent Management System...

set SCHEDULER_ENABLED=1
set PATENT_HOST=0.0.0.0
set PATENT_PORT=1028

echo Server is running on http://%PATENT_HOST%:%PATENT_PORT%
echo Press Ctrl+C to stop the server.

python run_server.py

popd
endlocal
