# scheduler.py

from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import email_service

def setup_scheduler():
    """
    配置并启动后台定时任务调度器。
    """
    scheduler = BackgroundScheduler(daemon=True, timezone='Asia/Shanghai')
    
    # 任务1: 每天上午9:00执行，检查7天和当天到期的专利，发送提醒邮件
    scheduler.add_job(
        func=lambda: email_service.check_and_send_reminders([7, 0]),
        trigger='cron',
        hour=9,
        minute=0,
        id='daily_reminder_job',
        name='每日专利缴费提醒任务',
        replace_existing=True
    )
    
    # 任务2: 每周一上午10:00执行，检查30天内到期的专利，提前预警
    scheduler.add_job(
        func=lambda: email_service.check_and_send_reminders([30]),
        trigger='cron',
        day_of_week='mon',  # 每周一执行
        hour=10,
        minute=0,
        id='weekly_advance_reminder_job',
        name='每周提前预警任务',
        replace_existing=True
    )

    try:
        scheduler.start()
        print("定时任务调度器已成功启动。")
        print("当前任务列表:")
        scheduler.print_jobs()
        
        # 系统启动时立即执行一次紧急检查（只检查当天到期的）
        print("系统启动时执行紧急检查...")
        email_service.check_and_send_reminders([0])
    except Exception as e:
        print(f"启动定时任务调度器失败: {e}")