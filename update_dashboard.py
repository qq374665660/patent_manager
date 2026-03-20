#!/usr/bin/env python
# update_dashboard.py

"""
更新仪表盘数据的工具，特别是奖项信息
这个脚本可以在修改专利奖项信息后运行，确保仪表盘数据正确刷新
"""

import sqlite3
from config import DATABASE_PATH

def get_db_connection():
    """建立数据库连接，并设置返回行为字典形式"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def update_award_stats():
    """更新奖项统计信息"""
    conn = get_db_connection()
    
    # 获取所有有奖项信息的专利
    patents_with_awards = conn.execute(
        "SELECT id, title, award_status FROM patents WHERE award_status IS NOT NULL AND award_status != '' AND award_status != '无'"
    ).fetchall()
    
    print(f"找到 {len(patents_with_awards)} 条有奖项信息的专利记录")
    
    # 打印详细信息
    for patent in patents_with_awards:
        print(f"ID: {patent['id']}, 标题: {patent['title']}, 奖项状态: {patent['award_status']}")
    
    conn.close()
    return len(patents_with_awards)

def update_all_dashboard_stats():
    """更新所有仪表盘统计信息"""
    conn = get_db_connection()
    
    # 1. 更新专利总数
    total_patents = conn.execute("SELECT COUNT(id) FROM patents").fetchone()[0]
    print(f"专利总数: {total_patents}")
    
    # 2. 更新30天内到期专利数
    from datetime import date, timedelta
    today = date.today()
    future_date = today + timedelta(days=30)
    today_str = today.strftime('%Y-%m-%d')
    future_date_str = future_date.strftime('%Y-%m-%d')
    
    due_patents = conn.execute(
        "SELECT COUNT(id) FROM patents WHERE next_due BETWEEN ? AND ?", 
        (today_str, future_date_str)
    ).fetchone()[0]
    print(f"30天内到期专利数: {due_patents}")
    
    # 3. 更新奖项统计
    award_count = update_award_stats()
    print(f"已报奖专利数: {award_count}")
    
    # 4. 更新法律状态统计
    status_types = ['申请', '授权', '驳回', '失效']
    status_stats = {}
    for status in status_types:
        count = conn.execute("SELECT COUNT(id) FROM patents WHERE legal_status = ?", 
                           (status,)).fetchone()[0]
        status_stats[status] = count
        print(f"法律状态 '{status}': {count}")
    
    conn.close()
    
    return {
        'total': total_patents,
        'due_soon_30': due_patents,
        'award_candidates': award_count,
        'status_stats': status_stats
    }

if __name__ == "__main__":
    print("开始更新仪表盘数据...")
    stats = update_all_dashboard_stats()
    print("\n仪表盘数据更新完成！")
    print(f"总结: 总专利数 {stats['total']}, 30天内到期 {stats['due_soon_30']}, 已报奖 {stats['award_candidates']}") 