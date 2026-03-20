# database.py

import sqlite3
import os
import calendar
from datetime import datetime, date, timedelta
from uuid import uuid4
from werkzeug.utils import secure_filename
from config import DATABASE_PATH, UPLOAD_FOLDER

# 定义数据库中的所有字段，便于统一管理
FIELDS = [
    'id', 'public_number', 'application_number', 'title', 'original_applicant', 
    'current_applicant', 'inventor', 'agency', 'application_date', 'authorization_date',
    'ipc_class', 'strategic_industry', 'legal_status', 'simple_status', 'patent_type',
    'suggested_maintainer', 'reminder_email', 'award_status', 'file_path', 'next_due',
    'due_amount', 'last_reminder'
]

def _ensure_upload_folder():
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def _save_upload(file):
    if not file or not file.filename:
        return None
    _ensure_upload_folder()
    filename = secure_filename(file.filename)
    if not filename:
        return None
    ext = os.path.splitext(filename)[1].lower()
    unique_name = f"{uuid4().hex}{ext}"
    file.save(os.path.join(UPLOAD_FOLDER, unique_name))
    return unique_name

def _remove_upload(filename):
    if not filename:
        return
    path = os.path.join(UPLOAD_FOLDER, filename)
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception as e:
        print(f"Failed to remove upload {filename}: {e}")

def _ensure_reminder_logs_table(conn):
    conn.execute('''
    CREATE TABLE IF NOT EXISTS reminder_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patent_id INTEGER NOT NULL,
        sent_date DATE NOT NULL,
        days_before INTEGER NOT NULL,
        UNIQUE(patent_id, sent_date, days_before)
    );
    ''')

def _months_ago(from_date: date, months: int) -> date:
    year = from_date.year
    month = from_date.month - months
    while month <= 0:
        year -= 1
        month += 12
    day = min(from_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)

def get_db_connection():
    """建立数据库连接，并设置返回行为字典形式"""
    conn = sqlite3.connect(DATABASE_PATH)
    # 让查询结果可以通过列名访问，非常方便
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """初始化数据库，如果表不存在则创建它"""
    if os.path.exists(DATABASE_PATH):
        print("数据库已存在。")
        # 检查是否需要更新表结构
        check_and_update_schema()
        return
        
    print("正在创建新的数据库...")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 专利表创建SQL语句
    # 完全按照您的设计文档
    cursor.execute('''
    CREATE TABLE patents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        public_number TEXT,
        application_number TEXT UNIQUE,
        title TEXT NOT NULL,
        original_applicant TEXT,
        current_applicant TEXT,
        inventor TEXT,
        agency TEXT,
        application_date DATE,
        authorization_date DATE,
        ipc_class TEXT,
        strategic_industry TEXT,
        legal_status TEXT,
        simple_status TEXT,
        patent_type TEXT,
        suggested_maintainer TEXT,
        reminder_email TEXT NOT NULL,
        award_status TEXT,
        file_path TEXT,
        next_due DATE,
        due_amount REAL,
        last_reminder DATE
    );
    ''')
    _ensure_reminder_logs_table(conn)
    conn.commit()
    conn.close()
    print("数据库 'patents.db' 和 'patents' 表创建成功。")

def check_and_update_schema():
    """检查并更新表结构，以适应需求变化"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 获取表的当前结构
        table_info = cursor.execute("PRAGMA table_info(patents);").fetchall()
        current_columns = [column['name'] for column in table_info]
        
        # 检查是否缺少必要的列
        missing_columns = [field for field in FIELDS if field not in current_columns]
        
        # 添加缺失的列
        for column in missing_columns:
            if column == 'award_status':
                cursor.execute(f"ALTER TABLE patents ADD COLUMN {column} TEXT;")
                print(f"已添加 {column} 列到 patents 表。")
            # 可以根据需要添加其他列的处理逻辑
        
        _ensure_reminder_logs_table(conn)
        conn.commit()
        conn.close()
        
    except Exception as e:
        print(f"更新表结构时出错: {e}")
        
def create_patent(data: dict, file=None):
    """创建一条新的专利记录"""
    conn = get_db_connection()
    # Handle file upload
    if file and file.filename:
        data['file_path'] = _save_upload(file)
    else:
        data['file_path'] = None

    # 构建插入语句
    # 排除自增的 'id' 字段
    insert_fields = [f for f in FIELDS if f != 'id']
    placeholders = ', '.join(['?'] * len(insert_fields))
    values = [data.get(f) for f in insert_fields]
    
    query = f'INSERT INTO patents ({", ".join(insert_fields)}) VALUES ({placeholders})'
    
    conn.execute(query, values)
    conn.commit()
    conn.close()

def update_patent(patent_id: int, data: dict, file=None):
    """根据ID更新一条专利记录"""
    conn = get_db_connection()
    # Handle file upload
    if file and file.filename:
        old = conn.execute('SELECT file_path FROM patents WHERE id = ?', (patent_id,)).fetchone()
        if old and old['file_path']:
            _remove_upload(old['file_path'])
        data['file_path'] = _save_upload(file)
    
    # 构建更新语句
    update_fields = []
    values = []
    for key, value in data.items():
        if key in FIELDS and key != 'id':
            update_fields.append(f'{key} = ?')
            values.append(value)
    
    values.append(patent_id)
    query = f'UPDATE patents SET {", ".join(update_fields)} WHERE id = ?'
    
    conn.execute(query, values)
    conn.commit()
    conn.close()

def get_all_patents():
    """获取所有专利记录"""
    conn = get_db_connection()
    patents = conn.execute('SELECT * FROM patents ORDER BY application_date DESC').fetchall()
    conn.close()
    return patents

def get_patent_by_id(patent_id: int):
    """根据ID获取单条专利记录"""
    conn = get_db_connection()
    patent = conn.execute('SELECT * FROM patents WHERE id = ?', (patent_id,)).fetchone()
    conn.close()
    return patent

def delete_patent(patent_id: int):
    """根据ID删除一条专利记录"""
    conn = get_db_connection()
    row = conn.execute('SELECT file_path FROM patents WHERE id = ?', (patent_id,)).fetchone()
    if row and row['file_path']:
        _remove_upload(row['file_path'])
    conn.execute('DELETE FROM patents WHERE id = ?', (patent_id,))
    conn.commit()
    conn.close()

def delete_patents(patent_ids):
    """批量删除专利记录"""
    if not patent_ids:
        return 0
    conn = get_db_connection()
    placeholders = ','.join(['?'] * len(patent_ids))
    rows = conn.execute(
        f'SELECT file_path FROM patents WHERE id IN ({placeholders})',
        patent_ids
    ).fetchall()
    for row in rows:
        if row and row['file_path']:
            _remove_upload(row['file_path'])
    cur = conn.execute(
        f'DELETE FROM patents WHERE id IN ({placeholders})',
        patent_ids
    )
    conn.commit()
    conn.close()
    return cur.rowcount if cur is not None else 0


# --- 仪表盘和提醒所需的数据查询 ---

def get_patent_count():
    """获取专利总数"""
    conn = get_db_connection()
    count = conn.execute('SELECT COUNT(id) FROM patents').fetchone()[0]
    conn.close()
    return count

def get_due_patents(days_in_future: int):
    """获取在未来指定天数内到期的专利数量"""
    conn = get_db_connection()
    
    # 使用更可靠的方式计算日期范围
    today = date.today()
    today_str = today.strftime('%Y-%m-%d')
    future_date = today + timedelta(days=days_in_future)
    future_date_str = future_date.strftime('%Y-%m-%d')
    
    # 调试信息，打印查询参数
    print(f"查询{days_in_future}天内到期专利，参数：今天={today_str}，未来日期={future_date_str}")
    
    # 获取所有专利
    all_patents = conn.execute('SELECT id, next_due FROM patents').fetchall()
    
    # 手动筛选日期范围内的专利
    due_patents = []
    for patent in all_patents:
        if patent['next_due']:
            try:
                next_due_date = datetime.strptime(patent['next_due'], '%Y-%m-%d').date()
                if today <= next_due_date <= future_date:
                    due_patents.append(patent)
                    print(f"找到到期专利 - ID: {patent['id']}, 到期日: {patent['next_due']}")
            except (ValueError, TypeError) as e:
                print(f"日期解析错误 - ID: {patent['id']}, 值: {patent['next_due']}, 错误: {str(e)}")
    
    # 打印找到的专利
    print(f"找到的专利数量: {len(due_patents)}")
    
    conn.close()
    return len(due_patents)

def get_award_candidates():
    """获取已报奖的专利数量"""
    conn = get_db_connection()
    count = conn.execute(
        "SELECT COUNT(id) FROM patents WHERE award_status IS NOT NULL AND award_status != '' AND award_status != '无'"
    ).fetchone()[0]
    conn.close()
    return count
    
def get_patents_for_reminder():
    """获取所有需要检查是否发送提醒的专利"""
    conn = get_db_connection()
    # 筛选出有缴费日期和提醒邮箱的专利
    patents = conn.execute(
        "SELECT * FROM patents WHERE next_due IS NOT NULL AND reminder_email IS NOT NULL AND reminder_email != ''"
    ).fetchall()
    conn.close()
    return patents

def update_reminder_status(patent_id: int):
    """更新专利的最后提醒日期为今天"""
    conn = get_db_connection()
    today = date.today().strftime('%Y-%m-%d')
    conn.execute('UPDATE patents SET last_reminder = ? WHERE id = ?', (today, patent_id))
    conn.commit()
    conn.close()



def log_reminder_sent(patent_id: int, sent_date: str, days_before: int):
    conn = get_db_connection()
    _ensure_reminder_logs_table(conn)
    conn.execute(
        'INSERT OR IGNORE INTO reminder_logs (patent_id, sent_date, days_before) VALUES (?, ?, ?)',
        (patent_id, sent_date, days_before)
    )
    conn.commit()
    conn.close()

def reminder_sent_on_date(patent_id: int, sent_date: str) -> bool:
    conn = get_db_connection()
    _ensure_reminder_logs_table(conn)
    row = conn.execute(
        'SELECT 1 FROM reminder_logs WHERE patent_id = ? AND sent_date = ? LIMIT 1',
        (patent_id, sent_date)
    ).fetchone()
    conn.close()
    return row is not None

def reminder_sent_for_days_before(patent_id: int, days_before: int) -> bool:
    conn = get_db_connection()
    _ensure_reminder_logs_table(conn)
    row = conn.execute(
        'SELECT 1 FROM reminder_logs WHERE patent_id = ? AND days_before = ? LIMIT 1',
        (patent_id, days_before)
    ).fetchone()
    conn.close()
    return row is not None

def cleanup_reminder_logs(retain_months: int = 12) -> int:
    """Delete reminder logs older than retain_months."""
    cutoff = _months_ago(date.today(), retain_months).strftime('%Y-%m-%d')
    conn = get_db_connection()
    _ensure_reminder_logs_table(conn)
    cur = conn.execute('DELETE FROM reminder_logs WHERE sent_date < ?', (cutoff,))
    conn.commit()
    conn.close()
    return cur.rowcount if cur is not None else 0
def get_patent_by_application_number(app_number: str):
    """根据申请号查询专利，用于查重"""
    conn = get_db_connection()
    patent = conn.execute('SELECT * FROM patents WHERE application_number = ?', (app_number,)).fetchone()
    conn.close()
    return patent
