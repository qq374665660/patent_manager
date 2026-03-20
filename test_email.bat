@echo off
echo 专利管理系统 - 邮件提醒功能测试工具
cd %~dp0

REM 激活虚拟环境（如果有的话）
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
    echo 已激活虚拟环境
) else (
    echo 未找到虚拟环境，使用系统Python
)

REM 运行测试脚本
python test_email.py

REM 暂停以查看结果
pause 