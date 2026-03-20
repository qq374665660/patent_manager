import os

# 基础路径
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# 数据库配置
DATABASE_PATH = os.path.join(BASE_DIR, "patents.db")

# 上传目录配置
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx", "xls", "xlsx", "zip", "rar"}

# 管理员认证
ADMIN_CREDENTIALS = {
    "username": "admin",
    "password": "change_this_password",
}

# Flask 会话密钥
SECRET_KEY = "change-this-secret-key"

# 邮件服务配置
EMAIL_CONFIG = {
    "server": "smtp.example.com",
    "port": 465,
    "username": "your_email@example.com",
    "password": "your_email_app_password",
    "sender_name": "专利管理系统提醒",
}
