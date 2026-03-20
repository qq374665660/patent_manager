# payment_calculator.py

import json
import os
from datetime import datetime, timedelta

# 规则文件路径
RULE_FILE_PATH = os.path.join(os.path.dirname(__file__), 'rule.dm')

# 加载规则文件
def load_fee_rules():
    """加载专利费用规则文件"""
    try:
        with open(RULE_FILE_PATH, 'r', encoding='utf-8') as file:
            # 解析JSON格式的规则文件
            rules = json.loads(file.read())
            return rules
    except Exception as e:
        print(f"加载规则文件失败: {e}")
        return None

# 获取年费结构
def get_annual_fee_structure(rules):
    """从规则中提取年费结构"""
    if not rules or 'feeItems' not in rules:
        return None
    
    for item in rules['feeItems']:
        if item.get('feeClass') == 'annual' and 'feeTiers' in item:
            return item['feeTiers'].get('structure', {}).get('invention', [])
    
    return None

# 计算年费
def calculate_annual_fee(patent_year, fee_structure):
    """根据专利年度和费用结构计算年费"""
    if not fee_structure:
        # 使用默认年费表作为备份
        default_fee_table = {
            1: 900, 2: 900, 3: 900,          # 1-3年
            4: 1200, 5: 1200, 6: 1200,        # 4-6年
            7: 2000, 8: 2000, 9: 2000,        # 7-9年
            10: 4000, 11: 4000, 12: 4000,     # 10-12年
            13: 6000, 14: 6000, 15: 6000,     # 13-15年
            16: 8000, 17: 8000, 18: 8000, 19: 8000, 20: 8000 # 16-20年
        }
        return default_fee_table.get(patent_year, 0)
    
    # 根据规则文件中的年费结构计算
    for tier in fee_structure:
        year_range = tier.get('yearRange', {})
        start = year_range.get('start', 0)
        end = year_range.get('end', 0)
        
        if start <= patent_year <= end:
            return tier.get('fee', {}).get('value', 0)
    
    return 0  # 如果没有找到匹配的年费区间，返回0

def calculate_payment(application_date_str: str) -> dict:
    """
    根据申请日计算下一次缴费日期和金额。
    
    Args:
        application_date_str: 申请日期的字符串 (格式: 'YYYY-MM-DD')
        
    Returns:
        一个包含下次缴费日期 ('next_due')、金额 ('amount')、状态 ('status') 和年度 ('year') 的字典。
    """
    if not application_date_str:
        return {'next_due': None, 'amount': 0.0, 'status': '未知', 'year': 0}

    try:
        application_date = datetime.strptime(application_date_str, '%Y-%m-%d')
    except (ValueError, TypeError):
        return {'next_due': None, 'amount': 0.0, 'status': '日期格式错误', 'year': 0}

    # 加载规则文件
    rules = load_fee_rules()
    fee_structure = get_annual_fee_structure(rules)
    
    # 计算当前处于第几个专利年度
    current_year = datetime.now().year
    application_year = application_date.year
    patent_annuity_year = current_year - application_year + 1
    
    # 打印调试信息
    print(f"[缴费计算] 申请日: {application_date_str}, 申请年份: {application_year}, 当前年份: {current_year}, 专利年度: {patent_annuity_year}")
    
    # 检查专利是否已过期（超过20年）
    if patent_annuity_year > 20:
        return {
            'next_due': None,
            'amount': 0.0,
            'status': '已过期',
            'year': patent_annuity_year
        }

    # 计算缴费日期
    # 正确计算方式：申请日期的年份 + 专利年度 - 1
    # 例如：申请日期2000-01-01，当前是2023年，专利年度是24，则下次缴费日期是2023-01-01
    next_due_year = application_year + patent_annuity_year - 1
    
    # 如果专利年度超过20年，则已过期，无需缴费
    if patent_annuity_year > 20:
        return {
            'next_due': None,
            'amount': 0.0,
            'status': '已过期',
            'year': patent_annuity_year
        }
    
    # 设置下次缴费日期
    next_due_date = application_date.replace(year=next_due_year)
    print(f"[缴费计算] 下次缴费日期: {next_due_date.strftime('%Y-%m-%d')}, 计算年份: {next_due_year}")
    
    # 如果当前日期已经超过了计算出的缴费日，则计算下一年的费用
    if datetime.now().date() > next_due_date.date():
        patent_annuity_year += 1
        # 检查增加后是否超过20年
        if patent_annuity_year > 20:
            return {
                'next_due': None,
                'amount': 0.0,
                'status': '即将过期',
                'year': patent_annuity_year - 1
            }
        next_due_year = application_year + patent_annuity_year - 1
        next_due_date = application_date.replace(year=next_due_year)
    
    # 获取对应年度的费用
    amount = calculate_annual_fee(patent_annuity_year, fee_structure)
    
    # 检查是否有费用减免政策适用
    discount_factor = 1.0
    if rules and 'feeItems' in rules:
        for item in rules['feeItems']:
            if item.get('feeClass') == 'annual' and 'discountPolicy' in item:
                discount_rules = item['discountPolicy'].get('rules', [])
                # 这里可以添加更复杂的减免规则判断逻辑
                # 目前简单实现，假设所有专利都适用个人/小企业减免
                for rule in discount_rules:
                    if 'action' in rule and rule['action'].get('type') == 'multiply':
                        discount_factor = rule['action'].get('factor', 1.0)
                        break
    
    # 应用折扣
    amount = amount * discount_factor
    
    # 计算滞纳金（如果适用）
    late_payment = 0.0
    today = datetime.now().date()
    due_date = next_due_date.date()
    
    # 如果已经过了缴费日期但还在6个月宽限期内
    if today > due_date:
        grace_period_end = due_date + timedelta(days=6*30)  # 约6个月
        if today <= grace_period_end:
            delayed_days = (today - due_date).days
            
            # 应用滞纳金计算公式
            if rules and 'formulas' in rules and 'latePayment' in rules['formulas']:
                formula = rules['formulas']['latePayment']
                # 使用日万分之五的公式
                late_payment = amount * 0.0005 * delayed_days
                
                # 应用上限
                max_cap = amount * 1.0  # 不超过年费全额
                if late_payment > max_cap:
                    late_payment = max_cap
    
    total_amount = amount + late_payment
    
    return {
        'next_due': next_due_date.strftime('%Y-%m-%d'),
        'amount': float(total_amount),
        'status': '正常',
        'year': patent_annuity_year,
        'base_fee': float(amount),
        'late_payment': float(late_payment),
        'discount_applied': discount_factor < 1.0,
        'discount_factor': discount_factor
    }

# 测试函数
if __name__ == "__main__":
    test_dates = [
        "2000-01-01",  # 较早的专利，可能已过期
        "2010-06-15",  # 中期专利
        "2023-12-01"   # 新专利
    ]
    
    for date in test_dates:
        result = calculate_payment(date)
        print(f"申请日: {date}")
        print(f"  专利年度: {result.get('year')}")
        print(f"  下次缴费日: {result.get('next_due')}")
        print(f"  基础费用: {result.get('base_fee')}")
        print(f"  滞纳金: {result.get('late_payment')}")
        print(f"  总金额: {result.get('amount')}")
        print(f"  状态: {result.get('status')}")
        if result.get('discount_applied'):
            print(f"  已应用折扣: {result.get('discount_factor')}")
        print("---------------------")