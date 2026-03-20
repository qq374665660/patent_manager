# Patent Manager

一个基于 Flask + SQLite 的轻量专利管理系统，支持专利台账维护、年费计算、到期提醒、Excel 导入导出和附件管理。

## 功能

- 专利列表、编辑、新增、删除
- 年费与下次缴费日期自动计算
- 即将到期专利提醒
- Excel 模板下载、批量导入、批量导出
- 邮件提醒与定时任务
- 附件上传与基础文件校验

## 目录

```text
app.py
database.py
import_export.py
payment_calculator.py
email_service.py
scheduler.py
templates/
static/
tests/
```

## 环境要求

- Python 3.9+
- Windows 或其他可运行 Flask 的环境

## 安装

```bash
pip install -r requirements.txt
```

## 配置

1. 将 `config.example.py` 复制为 `config.py`
2. 按实际环境修改管理员账号、`SECRET_KEY` 和邮箱配置

示例：

```python
ADMIN_CREDENTIALS = {
    "username": "admin",
    "password": "your_password",
}
```

## 初始化数据库

Windows:

```bash
init_db.bat
```

命令行:

```bash
flask init-db
```

## 启动

Windows:

```bash
start.bat
```

命令行:

```bash
flask run --host=0.0.0.0 --port=5000
```

## 测试

```bash
pytest
```

## 仓库说明

为避免泄露敏感信息，本仓库不包含以下内容：

- 本地数据库文件
- 上传附件
- 日志目录
- 虚拟环境
- 私有配置文件 `config.py`

请使用 `config.example.py` 创建本地配置。
