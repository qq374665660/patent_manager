#!/usr/bin/env python
# update_fees.py - 更新所有专利的缴费信息

import os
import sqlite3
from datetime import datetime
from payment_calculator import calculate_payment

# 数据库路径
DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'patents.db')

def get_db_connection():
    """建立数据库连接，并设置返回行为字典形式"""
    conn = sqlite3.connect(DATABASE_PATH)
    # 让查询结果可以通过列名访问
    conn.row_factory = sqlite3.Row
    return conn

def update_all_patent_fees():
    """更新所有专利的缴费信息"""
    conn = get_db_connection()
    
    # 获取所有专利
    patents = conn.execute('SELECT * FROM patents').fetchall()
    print(f"找到 {len(patents)} 条专利记录")
    
    updated_count = 0
    error_count = 0
    
    for patent in patents:
        try:
            patent_id = patent['id']
            application_date = patent['application_date']
            
            if not application_date:
                print(f"专利 ID {patent_id} 缺少申请日期，跳过")
                continue
                
            # 计算缴费信息
            payment_info = calculate_payment(application_date)
            
            # 更新数据库
            conn.execute(
                'UPDATE patents SET next_due = ?, due_amount = ? WHERE id = ?',
                (payment_info['next_due'], payment_info['amount'], patent_id)
            )
            
            # 如果专利已过期，更新法律状态
            if payment_info.get('status') in ['已过期', '即将过期']:
                conn.execute(
                    'UPDATE patents SET legal_status = ? WHERE id = ?',
                    ('失效', patent_id)
                )
                print(f"专利 ID {patent_id} 已标记为失效 (状态: {payment_info.get('status')})")
            
            updated_count += 1
            
            print(f"已更新专利 ID {patent_id}, 申请日: {application_date}, 下次缴费日: {payment_info['next_due']}, 金额: {payment_info['amount']}")
            
        except Exception as e:
            print(f"更新专利 ID {patent.get('id')} 时出错: {str(e)}")
            error_count += 1
    
    # 提交更改
    conn.commit()
    conn.close()
    
    print(f"\n更新完成: 成功 {updated_count} 条, 失败 {error_count} 条")
    return updated_count, error_count

if __name__ == "__main__":
    print("开始更新所有专利的缴费信息...")
    update_all_patent_fees()
    print("更新完成!") 