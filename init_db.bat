@echo off
setlocal
echo Initializing the database...
:: 设置Flask环境变量
set FLASK_APP=app.py
:: 执行数据库初始化命令
flask init-db
echo.
echo Database initialization complete.
echo You can now run 'start.bat' to launch the application.
pause
endlocal