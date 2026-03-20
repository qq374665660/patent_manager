# email_service.py

import smtplib
from email.mime.text import MIMEText
from email.header import Header
from email.utils import formataddr
from datetime import datetime, timedelta, date

from config import EMAIL_CONFIG
import database


def send_email(to_email: str, subject: str, body: str):
    """
    核心邮件发送函数。
    
    Args:
        to_email (str): 收件人邮箱地址。
        subject (str): 邮件主题。
        body (str): 邮件正文 (HTML格式)。
        
    Returns:
        bool: True表示发送成功, False表示失败。
    """
    try:
        # 检查邮箱配置是否完整
        if (not EMAIL_CONFIG['server'] or 
            EMAIL_CONFIG['server'] == 'smtp.example.com' or
            not EMAIL_CONFIG['username'] or
            not EMAIL_CONFIG['password']):
            print("邮箱配置不完整，请在config.py中设置正确的EMAIL_CONFIG")
            return False

        # 创建邮件内容
        msg = MIMEText(body, 'html', 'utf-8')
        sender_name = EMAIL_CONFIG.get('sender_name') or EMAIL_CONFIG.get('username')
        sender_addr = EMAIL_CONFIG.get('username')
        try:
            msg['From'] = formataddr((str(Header(sender_name, 'utf-8')), sender_addr))
        except Exception:
            msg['From'] = sender_addr
        msg['To'] = to_email
        msg['Subject'] = Header(subject, 'utf-8')

        # 连接SMTP服务器并发送
        use_ssl = EMAIL_CONFIG.get('use_ssl', False) or EMAIL_CONFIG.get('port') == 465
        if use_ssl:
            with smtplib.SMTP_SSL(EMAIL_CONFIG['server'], EMAIL_CONFIG['port']) as server:
                server.login(EMAIL_CONFIG['username'], EMAIL_CONFIG['password'])
                server.sendmail(EMAIL_CONFIG['username'], [to_email], msg.as_string())
        else:
            with smtplib.SMTP(EMAIL_CONFIG['server'], EMAIL_CONFIG['port']) as server:
                if EMAIL_CONFIG.get('use_tls', False):
                    server.starttls()
                server.login(EMAIL_CONFIG['username'], EMAIL_CONFIG['password'])
                server.sendmail(EMAIL_CONFIG['username'], [to_email], msg.as_string())
        
        print(f"邮件成功发送至: {to_email}, 主题: {subject}")
        return True
    except Exception as e:
        print(f"邮件发送失败: {e}")
        return False

def check_and_send_reminders(days_before_list: list):
    """
    检查所有专利并发送缴费提醒的核心逻辑。
    此函数由定时任务调用。
    
    Args:
        days_before_list (list): 一个包含需要提醒的提前天数列表, 例如 [30, 7, 0]。
    """
    print(f"[{datetime.now()}] 开始执行缴费提醒检查，提前天数: {days_before_list}...")
    
    patents = database.get_patents_for_reminder()
    today = date.today()
    today_str = today.strftime('%Y-%m-%d')
    database.cleanup_reminder_logs(12)
    emails_sent = 0
    emails_skipped = 0

    for patent in patents:
        patent_id = patent['id']
        next_due_str = patent['next_due']
        
        if not next_due_str:
            continue
            
        try:
            next_due_date = datetime.strptime(next_due_str, '%Y-%m-%d').date()
            days_diff = (next_due_date - today).days

            # 检查是否满足任一提醒条件
            for days_before in days_before_list:
                # 条件: 剩余天数等于设定的提前天数
                if days_diff == days_before:
                    # --- Duplicate send protection ---
                    if database.reminder_sent_on_date(patent_id, today_str):
                        print(f"patent {patent_id}: already sent today, skipping.")
                        emails_skipped += 1
                        continue

                    if database.reminder_sent_for_days_before(patent_id, days_before):
                        print(f"patent {patent_id}: already sent {days_before} days reminder, skipping.")
                        emails_skipped += 1
                        continue

                    last_reminder_str = patent['last_reminder']
                    if last_reminder_str:
                        last_reminder_date = datetime.strptime(last_reminder_str, '%Y-%m-%d').date()
                        days_since_last = (today - last_reminder_date).days
                        if days_since_last < 7 and days_before != 0 and days_before != 7:
                            print(f"patent {patent_id}: sent {days_since_last} days ago, skipping non-critical reminder.")
                            emails_skipped += 1
                            continue

# --- 构造并发送邮件 ---
                    subject = f"【重要】专利缴费提醒 - {patent['title']}"
                    days_text = "今天" if days_before == 0 else f"{days_before}天后"
                    urgency = "非常紧急，今天是最后期限！" if days_before == 0 else ("紧急" if days_before <= 7 else "提前提醒")
                    
                    body = f"""
                    <h2>专利缴费提醒 - {urgency}</h2>
                    <h3>尊敬的用户，您好！</h3>
                    <p>您管理的专利 <strong>《{patent['title']}》</strong> (申请号: {patent['application_number']}) 将在{days_text}到期，请及时处理。</p>
                    <table border="1" cellpadding="5" style="border-collapse: collapse; width: 100%;">
                        <tr>
                            <th style="background-color: #f2f2f2;">专利信息</th>
                            <th style="background-color: #f2f2f2;">详情</th>
                        </tr>
                        <tr>
                            <td><strong>专利标题</strong></td>
                            <td>{patent['title']}</td>
                        </tr>
                        <tr>
                            <td><strong>申请号</strong></td>
                            <td>{patent['application_number']}</td>
                        </tr>
                        <tr>
                            <td><strong>应缴金额</strong></td>
                            <td>{patent['due_amount']} 元</td>
                        </tr>
                        <tr>
                            <td><strong>缴费截止日期</strong></td>
                            <td><span style="color: red; font-weight: bold;">{patent['next_due']}</span></td>
                        </tr>
                        <tr>
                            <td><strong>剩余时间</strong></td>
                            <td><span style="color: red; font-weight: bold;">{days_diff} 天</span></td>
                        </tr>
                    </table>
                    <p style="margin-top: 20px;">请尽快登录国家知识产权局缴费平台进行缴费，以免专利失效。</p>
                    <hr>
                    <p><small><em>此邮件由轻量化专利管理系统自动发送，请勿直接回复。</em></small></p>
                    """
                    
                    success = send_email(patent['reminder_email'], subject, body)
                    # --- Update reminder status ---
                    if success:
                        database.update_reminder_status(patent_id)
                        database.log_reminder_sent(patent_id, today_str, days_before)
                        emails_sent += 1

                    # One email per patent per day
                    break
        except Exception as e:
            print(f"处理专利ID {patent_id}时出错: {e}")
    
    print(f"提醒检查执行完毕。共发送: {emails_sent} 封邮件，跳过: {emails_skipped} 封邮件。")
    return {'sent': emails_sent, 'skipped': emails_skipped}
