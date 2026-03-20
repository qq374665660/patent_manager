@echo off
echo 正在更新仪表盘数据...
cd %~dp0

REM 激活虚拟环境（如果有的话）
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
) else (
    echo 未找到虚拟环境，使用系统Python
)

REM 运行更新脚本
python update_dashboard.py

REM 暂停以查看结果
pause 