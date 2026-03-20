1#!/usr/bin/env python
# test_email.py

"""
邮件提醒功能测试脚本
可以用来测试邮件配置是否正确，以及手动触发邮件提醒
"""

import sys
import os
from datetime import datetime, date, timedelta

# 确保能够导入项目模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import email_service
from config import EMAIL_CONFIG
import database

def test_simple_email():
    """测试基本邮件发送功能"""
    print("测试基本邮件发送功能...")
    
    # 检查邮箱配置
    if EMAIL_CONFIG['server'] == 'smtp.example.com' or not EMAIL_CONFIG['username'] or not EMAIL_CONFIG['password']:
        print("错误: 邮箱配置不完整，请先在config.py中设置正确的EMAIL_CONFIG")
        return False
    
    # 输入测试邮箱
    to_email = input("请输入接收测试邮件的邮箱地址: ")
    if not to_email or '@' not in to_email:
        print("错误: 无效的邮箱地址")
        return False
    
    # 发送测试邮件
    subject = "专利管理系统邮件测试"
    body = f"""
    <h2>专利管理系统邮件测试</h2>
    <p>这是一封测试邮件，用于验证邮件发送功能是否正常工作。</p>
    <p>当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    <p>如果您收到这封邮件，说明邮件配置正确！</p>
    """
    
    success = email_service.send_email(to_email, subject, body)
    if success:
        print(f"测试邮件已成功发送至 {to_email}，请查收！")
    else:
        print("邮件发送失败，请检查邮箱配置和网络连接。")
    
    return success

def test_reminder_email():
    """测试专利缴费提醒邮件"""
    print("\n测试专利缴费提醒功能...")
    
    # 获取所有专利
    patents = database.get_all_patents()
    if not patents:
        print("错误: 数据库中没有专利记录")
        return False
    
    # 显示专利列表
    print("\n可用专利列表:")
    for i, patent in enumerate(patents[:10], 1):  # 只显示前10个
        print(f"{i}. ID: {patent['id']} - {patent['title']} (申请号: {patent['application_number']})")
    
    if len(patents) > 10:
        print(f"... 还有 {len(patents) - 10} 条记录未显示")
    
    # 选择专利
    try:
        choice = int(input("\n请选择要测试的专利编号(1-10): "))
        if choice < 1 or choice > min(10, len(patents)):
            print("错误: 无效的选择")
            return False
        
        patent = patents[choice - 1]
    except ValueError:
        print("错误: 请输入有效的数字")
        return False
    
    # 输入测试邮箱
    to_email = input("请输入接收测试邮件的邮箱地址: ")
    if not to_email or '@' not in to_email:
        print("错误: 无效的邮箱地址")
        return False
    
    # 选择提醒类型
    print("\n提醒类型:")
    print("1. 提前30天提醒")
    print("2. 提前7天提醒")
    print("3. 当天到期提醒")
    
    try:
        reminder_type = int(input("请选择提醒类型(1-3): "))
        if reminder_type < 1 or reminder_type > 3:
            print("错误: 无效的选择")
            return False
        
        days_before = [30, 7, 0][reminder_type - 1]
    except ValueError:
        print("错误: 请输入有效的数字")
        return False
    
    # 构造并发送邮件
    subject = f"【测试】专利缴费提醒 - {patent['title']}"
    days_text = "今天" if days_before == 0 else f"{days_before}天后"
    urgency = "非常紧急，今天是最后期限！" if days_before == 0 else ("紧急" if days_before <= 7 else "提前提醒")
    
    body = f"""
    <h2>专利缴费提醒 - {urgency} [测试邮件]</h2>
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
            <td><strong>测试说明</strong></td>
            <td><span style="color: blue; font-weight: bold;">这是一封测试邮件，用于验证提醒功能</span></td>
        </tr>
    </table>
    <p style="margin-top: 20px;">请尽快登录国家知识产权局缴费平台进行缴费，以免专利失效。</p>
    <hr>
    <p><small><em>此邮件由轻量化专利管理系统自动发送，请勿直接回复。</em></small></p>
    """
    
    success = email_service.send_email(to_email, subject, body)
    if success:
        print(f"测试提醒邮件已成功发送至 {to_email}，请查收！")
    else:
        print("邮件发送失败，请检查邮箱配置和网络连接。")
    
    return success

def test_scheduled_reminders():
    """测试定时提醒功能"""
    print("\n测试定时提醒功能...")
    print("这将触发系统检查所有专利，并根据到期日发送提醒邮件")
    
    choice = input("请选择提醒类型:\n1. 全部提醒(30天、7天和当天)\n2. 只发送当天到期提醒\n3. 只发送7天提醒\n4. 只发送30天提醒\n请选择(1-4): ")
    
    days_before_list = []
    if choice == '1':
        days_before_list = [30, 7, 0]
    elif choice == '2':
        days_before_list = [0]
    elif choice == '3':
        days_before_list = [7]
    elif choice == '4':
        days_before_list = [30]
    else:
        print("错误: 无效的选择")
        return False
    
    print(f"开始检查并发送提醒邮件，提前天数: {days_before_list}...")
    result = email_service.check_and_send_reminders(days_before_list)
    
    print(f"提醒检查执行完毕。共发送: {result['sent']} 封邮件，跳过: {result['skipped']} 封邮件。")
    return True

def test_force_reminder():
    """强制发送提醒邮件（忽略日期检查）"""
    print("\n强制发送提醒邮件（忽略日期检查）...")
    
    # 获取所有专利
    patents = database.get_patents_for_reminder()
    if not patents:
        print("错误: 没有可提醒的专利记录")
        return False
    
    # 显示专利列表
    print("\n可用专利列表:")
    for i, patent in enumerate(patents[:10], 1):  # 只显示前10个
        print(f"{i}. ID: {patent['id']} - {patent['title']} (申请号: {patent['application_number']})")
        print(f"   下次缴费日: {patent['next_due']}, 提醒邮箱: {patent['reminder_email']}")
    
    if len(patents) > 10:
        print(f"... 还有 {len(patents) - 10} 条记录未显示")
    
    # 选择专利
    try:
        choice = int(input("\n请选择要发送提醒的专利编号(1-10): "))
        if choice < 1 or choice > min(10, len(patents)):
            print("错误: 无效的选择")
            return False
        
        patent = patents[choice - 1]
    except ValueError:
        print("错误: 请输入有效的数字")
        return False
    
    # 确认邮箱
    email = patent['reminder_email']
    if not email:
        email = input("专利没有设置提醒邮箱，请输入接收提醒的邮箱: ")
    else:
        change = input(f"当前提醒邮箱为 {email}，是否使用此邮箱? (y/n): ")
        if change.lower() != 'y':
            email = input("请输入新的接收邮箱: ")
    
    if not email or '@' not in email:
        print("错误: 无效的邮箱地址")
        return False
    
    # 构造并发送邮件
    subject = f"【强制测试】专利缴费提醒 - {patent['title']}"
    
    # 计算实际剩余天数
    try:
        next_due_date = datetime.strptime(patent['next_due'], '%Y-%m-%d').date()
        days_diff = (next_due_date - date.today()).days
        days_text = f"{days_diff}天后"
        if days_diff <= 0:
            days_text = "今天" if days_diff == 0 else f"已逾期{abs(days_diff)}天"
    except:
        days_diff = 0
        days_text = "未知"
    
    urgency = "非常紧急！" if days_diff <= 0 else ("紧急" if days_diff <= 7 else "提前提醒")
    
    body = f"""
    <h2>专利缴费提醒 - {urgency} [强制测试邮件]</h2>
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
            <td><span style="color: red; font-weight: bold;">{days_text}</span></td>
        </tr>
        <tr>
            <td><strong>测试说明</strong></td>
            <td><span style="color: blue; font-weight: bold;">这是一封强制测试邮件，用于验证提醒功能</span></td>
        </tr>
    </table>
    <p style="margin-top: 20px;">请尽快登录国家知识产权局缴费平台进行缴费，以免专利失效。</p>
    <hr>
    <p><small><em>此邮件由轻量化专利管理系统自动发送，请勿直接回复。</em></small></p>
    """
    
    success = email_service.send_email(email, subject, body)
    if success:
        print(f"强制测试提醒邮件已成功发送至 {email}，请查收！")
        # 更新提醒状态
        database.update_reminder_status(patent['id'])
        print(f"已更新专利ID {patent['id']}的最后提醒日期")
    else:
        print("邮件发送失败，请检查邮箱配置和网络连接。")
    
    return success

if __name__ == "__main__":
    print("=" * 60)
    print("专利管理系统 - 邮件提醒功能测试工具")
    print("=" * 60)
    
    while True:
        print("\n请选择测试类型:")
        print("1. 测试基本邮件发送功能")
        print("2. 测试专利缴费提醒邮件")
        print("3. 测试定时提醒功能")
        print("4. 强制发送提醒邮件（忽略日期检查）")
        print("0. 退出")
        
        choice = input("\n请输入选项(0-4): ")
        
        if choice == '1':
            test_simple_email()
        elif choice == '2':
            test_reminder_email()
        elif choice == '3':
            test_scheduled_reminders()
        elif choice == '4':
            test_force_reminder()
        elif choice == '0':
            print("测试结束，再见！")
            break
        else:
            print("无效的选项，请重新选择")
        
        input("\n按Enter键继续...") 