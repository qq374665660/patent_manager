# app.py

import os
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for, session, 
                   flash, g, send_from_directory, cli, make_response)
import config
import database
import scheduler
from payment_calculator import calculate_payment
from datetime import date, datetime, timedelta
from import_export import generate_template, import_patents_from_excel

# --- Flask应用初始化 ---
app = Flask(__name__)
app.config.from_object(config)
app.config.setdefault('SCHEDULER_ENABLED', os.environ.get('SCHEDULER_ENABLED', '1') == '1')
app.config.setdefault('MAX_UPLOAD_SIZE', 16 * 1024 * 1024)
app.config.setdefault('TEMPLATES_AUTO_RELOAD', True)
app.config.setdefault('SEND_FILE_MAX_AGE_DEFAULT', 0)
app.jinja_env.auto_reload = True

# 添加模板全局函数
@app.template_global()
def now():
    return datetime.now()

# 确保上传目录存在
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# --- 命令行支持 ---
@app.cli.command('init-db')
def init_db_command():
    """自定义命令行命令 'flask init-db' 来初始化数据库。"""
    database.init_db()

# --- 装饰器与钩子 ---
def login_required(f):
    """
    一个登录验证装饰器。
    所有需要用户登录才能访问的视图函数都应加上 @login_required。
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin'):
            flash('请先登录。', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def allowed_file(filename: str) -> bool:
    """Validate upload file extension against ALLOWED_EXTENSIONS."""
    if not filename:
        return False
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in app.config.get('ALLOWED_EXTENSIONS', set())


def is_file_too_large(file, max_bytes: int) -> bool:
    """Check upload size if stream is seekable."""
    if not file:
        return False
    try:
        file.stream.seek(0, os.SEEK_END)
        size = file.stream.tell()
        file.stream.seek(0)
        return size > max_bytes
    except Exception:
        return False


def is_file_signature_valid(file, filename: str) -> bool:
    """Validate file signature (magic bytes) for common formats."""
    if not file or not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    signatures = {
        'pdf': [b'%PDF-'],
        'zip': [b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08'],
        'docx': [b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08'],
        'xlsx': [b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08'],
        'rar': [b'Rar!\x1a\x07\x00', b'Rar!\x1a\x07\x01\x00'],
        'doc': [b'\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1'],
        'xls': [b'\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1'],
    }
    allowed = signatures.get(ext)
    if not allowed:
        return False
    try:
        file.stream.seek(0)
        header = file.stream.read(8)
        file.stream.seek(0)
        return any(header.startswith(sig) for sig in allowed)
    except Exception:
        return False

# --- 路由和视图函数 ---
# Use before_request to start scheduler once
@app.before_request
def before_request():
    if not app.config.get('SCHEDULER_ENABLED', True):
        return
    if not getattr(app, 'scheduler_started', False):
        scheduler.setup_scheduler()
        app.scheduler_started = True

@app.after_request
def add_no_cache_headers(response):
    if response.mimetype == 'text/html':
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

@app.route('/')
def index():
    """根目录，已登录则跳转到仪表盘，否则跳转到登录页。"""
    if session.get('admin'):
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        creds = app.config['ADMIN_CREDENTIALS']
        if username == creds['username'] and password == creds['password']:
            session['admin'] = True
            session.permanent = True  # 使会话持久
            flash('登录成功！', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('用户名或密码错误。', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    """登出"""
    session.pop('admin', None)
    flash('您已成功登出。', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    """仪表盘页面"""
    stats = {
        'total': database.get_patent_count(),
        'due_soon_30': database.get_due_patents(30), # 30天内到期
        'award_candidates': database.get_award_candidates()
    }
    
    # 统计各类型专利数量
    conn = database.get_db_connection()
    status_stats = {}
    status_types = ['申请', '授权', '驳回', '失效']
    for status in status_types:
        count = conn.execute("SELECT COUNT(id) FROM patents WHERE legal_status = ?", 
                           (status,)).fetchone()[0]
        status_stats[status] = count
    conn.close()
    
    return render_template('dashboard.html', stats=stats, status_stats=status_stats)

@app.route('/patents')
@login_required
def patents_list():
    """专利列表页面"""
    # 获取所有专利
    all_patents = database.get_all_patents()
    
    # 计算即将到期的专利
    soon_due_patents = []
    today = date.today()
    future_date = today + timedelta(days=30)
    print(f"专利列表页面 - 计算30天内到期专利，今天={today}，未来日期={future_date}")
    
    for patent in all_patents:
        if patent['next_due']:
            try:
                next_due_date = datetime.strptime(patent['next_due'], '%Y-%m-%d').date()
                days_until_due = (next_due_date - today).days
                if 0 <= days_until_due <= 30:
                    soon_due_patents.append(patent['next_due'])
                    print(f"专利列表 - 找到到期专利，ID: {patent['id']}, 到期日: {patent['next_due']}, 剩余天数: {days_until_due}")
            except (ValueError, TypeError) as e:
                # 打印日期解析错误，便于调试
                print(f"专利列表 - 日期解析错误，ID: {patent['id']}, 值: {patent['next_due']}, 错误: {str(e)}")
                pass
    
    return render_template('patents.html', 
                          patents=all_patents,
                          soon_due_patents=soon_due_patents)

@app.route('/patent/edit/<int:patent_id>', methods=['GET', 'POST'])
@login_required
def edit_patent(patent_id):
    """编辑专利页面"""
    patent = database.get_patent_by_id(patent_id)
    if not patent:
        flash('未找到该专利。', 'danger')
        return redirect(url_for('patents_list'))

    if request.method == 'POST':
        data = request.form.to_dict()
        file = request.files.get('file')
        
        # Validate upload type
        if file and file.filename and not allowed_file(file.filename):
            allowed = ', '.join(sorted(app.config.get('ALLOWED_EXTENSIONS', [])))
            flash(f'Unsupported attachment type. Allowed: {allowed}', 'danger')
            return render_template('edit_patent.html', patent=patent)

        max_bytes = app.config.get('MAX_UPLOAD_SIZE', 16 * 1024 * 1024)
        if file and file.filename and is_file_too_large(file, max_bytes):
            flash(f'File too large. Max {max_bytes // (1024 * 1024)}MB', 'danger')
            return render_template('edit_patent.html', patent=patent)

        if file and file.filename and not is_file_signature_valid(file, file.filename):
            flash('File content does not match extension.', 'danger')
            return render_template('edit_patent.html', patent=patent)
        
        # 检查是否修改了奖项信息
        old_award_status = patent['award_status'] if 'award_status' in patent.keys() and patent['award_status'] else ''
        new_award_status = data.get('award_status', '')
        award_status_changed = old_award_status != new_award_status
        
        # 使用缴费计算器更新缴费信息
        if data.get('application_date'):
            payment_info = calculate_payment(data.get('application_date'))
            data['next_due'] = payment_info['next_due']
            data['due_amount'] = payment_info['amount']
            
            # 如果专利已过期，更新法律状态
            if payment_info.get('status') in ['已过期', '即将过期']:
                data['legal_status'] = '失效'
                
            print(f"更新专利缴费信息 - ID: {patent_id}, 申请日: {data.get('application_date')}, 下次缴费日: {data['next_due']}, 金额: {data['due_amount']}")
        
        database.update_patent(patent_id, data, file)
        flash('专利信息更新成功！', 'success')
        
        # 如果奖项信息发生变化，更新仪表盘数据
        if award_status_changed:
            # 重新计算仪表盘数据
            stats = {
                'total': database.get_patent_count(),
                'due_soon_30': database.get_due_patents(30),
                'award_candidates': database.get_award_candidates()
            }
            print(f"奖项信息已更新，仪表盘数据刷新: 已报奖专利数 = {stats['award_candidates']}")
            
        return redirect(url_for('patents_list'))
        
    return render_template('edit_patent.html', patent=patent)

@app.route('/patent/new', methods=['GET', 'POST'])
@login_required
def new_patent():
    """新增专利页面"""
    if request.method == 'POST':
        data = request.form.to_dict()
        file = request.files.get('file')
        
        # Validate upload type
        if file and file.filename and not allowed_file(file.filename):
            allowed = ', '.join(sorted(app.config.get('ALLOWED_EXTENSIONS', [])))
            flash(f'Unsupported attachment type. Allowed: {allowed}', 'danger')
            return render_template('edit_patent.html', patent=data)

        max_bytes = app.config.get('MAX_UPLOAD_SIZE', 16 * 1024 * 1024)
        if file and file.filename and is_file_too_large(file, max_bytes):
            flash(f'File too large. Max {max_bytes // (1024 * 1024)}MB', 'danger')
            return render_template('edit_patent.html', patent=data)

        if file and file.filename and not is_file_signature_valid(file, file.filename):
            flash('File content does not match extension.', 'danger')
            return render_template('edit_patent.html', patent=data)
        
        # 检查申请号是否唯一
        if database.get_patent_by_application_number(data['application_number']):
            flash('申请号已存在，请勿重复添加。', 'danger')
            return render_template('edit_patent.html', patent=data)

        # 使用缴费计算器计算初始缴费信息
        if data.get('application_date'):
            payment_info = calculate_payment(data.get('application_date'))
            data['next_due'] = payment_info['next_due']
            data['due_amount'] = payment_info['amount']
            
            # 如果专利已过期，更新法律状态
            if payment_info.get('status') in ['已过期', '即将过期']:
                data['legal_status'] = '失效'
                
            print(f"新专利缴费信息 - 申请号: {data.get('application_number')}, 申请日: {data.get('application_date')}, 下次缴费日: {data['next_due']}, 金额: {data['due_amount']}")

        database.create_patent(data, file)
        flash('新专利添加成功！', 'success')
        return redirect(url_for('patents_list'))

    return render_template('edit_patent.html', patent=None)

@app.route('/patent/delete/<int:patent_id>', methods=['POST'])
@login_required
def delete_patent(patent_id):
    """删除专利"""
    database.delete_patent(patent_id)
    flash('专利删除成功。', 'info')
    return redirect(url_for('patents_list'))

@app.route('/patents/bulk-delete', methods=['POST'])
@login_required
def bulk_delete_patents():
    """批量删除专利"""
    raw_ids = request.form.get('patent_ids', '')
    ids = []
    for part in raw_ids.split(','):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    if not ids:
        flash('请先选择需要删除的专利。', 'warning')
        return redirect(url_for('patents_list'))

    deleted = database.delete_patents(ids)
    flash(f'已批量删除 {deleted} 条专利记录。', 'info')
    return redirect(url_for('patents_list'))


    deleted = database.delete_patents(ids)
    flash(f'????? {deleted} ??????', 'info')
    return redirect(url_for('patents_list'))


@app.route('/export')
@login_required
def export_patents():
    """导出所有专利数据到Excel文件"""
    import pandas as pd
    import io
    from flask import make_response

    conn = database.get_db_connection()
    df = pd.read_sql_query("SELECT * FROM patents", conn)
    conn.close()
    
    # 定义中文列名映射
    chinese_columns = {
        'id': 'ID',
        'public_number': '公开号',
        'application_number': '申请号',
        'title': '专利名称',
        'original_applicant': '原始申请人',
        'current_applicant': '当前申请人',
        'inventor': '发明人',
        'agency': '代理机构',
        'application_date': '申请日',
        'authorization_date': '授权日',
        'ipc_class': 'IPC分类号',
        'strategic_industry': '战略性产业',
        'legal_status': '法律状态',
        'simple_status': '简要状态',
        'patent_type': '专利类型',
        'suggested_maintainer': '建议维护人',
        'reminder_email': '提醒邮箱',
        'award_status': '奖项状态',
        'file_path': '文件路径',
        'next_due': '下次缴费日',
        'due_amount': '应缴金额',
        'last_reminder': '最后提醒日期'
    }
    
    # 重命名列名为中文
    df.rename(columns=chinese_columns, inplace=True)
    
    # 创建一个内存中的字节流
    output = io.BytesIO()
    # 将DataFrame写入Excel格式的字节流中
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='专利数据')
    output.seek(0)
    
    # 创建响应
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=patents_export.xlsx"
    response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    
    return response

@app.route('/import', methods=['GET', 'POST'])
@login_required
def import_patents():
    """批量导入专利页面和处理"""
    if request.method == 'POST':
        # 检查是否有文件上传
        if 'file' not in request.files:
            flash('未选择文件', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        if not file.filename:
            flash('未选择文件', 'danger')
            return redirect(request.url)
            
        # 更健壮的文件扩展名检查
        filename = file.filename.lower() if file.filename else ''
        if not (filename.endswith('.xlsx') or filename.endswith('.xls')):
            flash('请上传.xlsx或.xls格式的Excel文件', 'danger')
            return redirect(request.url)
        
        # 获取是否跳过重复选项
        skip_duplicates = 'skip_duplicates' in request.form
        
        # 处理文件导入
        import_results = import_patents_from_excel(file, skip_duplicates)
        
        # 显示导入结果
        if import_results['success'] > 0:
            flash(f'成功导入 {import_results["success"]} 条专利记录', 'success')
        
        if import_results['duplicates'] > 0:
            flash(f'发现 {import_results["duplicates"]} 条重复专利记录', 'warning')
        
        if import_results['errors']:
            flash(f'导入过程中遇到 {len(import_results["errors"])} 个错误', 'danger')
        
        return render_template('import_patents.html', import_results=import_results)
    
    return render_template('import_patents.html')

@app.route('/download-template')
@login_required
def download_template():
    """下载Excel导入模板"""
    output = generate_template()
    
    # 创建响应
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=patent_import_template.xlsx"
    response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    
    return response

@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    """提供对上传文件的访问"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/patents/due-soon')
@login_required
def due_soon_patents():
    """显示30天内到期的专利列表"""
    # 获取所有专利
    all_patents = database.get_all_patents()
    
    # 筛选30天内到期的专利
    due_soon_patents = []
    due_days_info = []  # 存储专利ID和剩余天数的列表
    today = date.today()
    future_date = today + timedelta(days=30)
    print(f"30天内到期专利页面 - 计算日期范围，今天={today}，未来日期={future_date}")
    
    for patent in all_patents:
        if patent['next_due']:
            try:
                next_due_date = datetime.strptime(patent['next_due'], '%Y-%m-%d').date()
                days_until_due = (next_due_date - today).days
                if 0 <= days_until_due <= 30:
                    due_soon_patents.append(patent)
                    # 保存专利ID和剩余天数
                    due_days_info.append({
                        'id': patent['id'],
                        'days_left': days_until_due
                    })
                    print(f"找到到期专利，ID: {patent['id']}, 到期日: {patent['next_due']}, 剩余天数: {days_until_due}")
            except (ValueError, TypeError) as e:
                print(f"日期解析错误，ID: {patent['id']}, 值: {patent['next_due']}, 错误: {str(e)}")
    
    # 按到期日期排序
    due_soon_patents.sort(key=lambda x: x['next_due'] if x['next_due'] else '9999-12-31')
    
    return render_template('due_soon_patents.html', 
                          patents=due_soon_patents,
                          due_days_info=due_days_info,
                          today=today.strftime('%Y-%m-%d'))

@app.route('/patents/award-candidates')
@login_required
def award_candidates():
    """显示已报奖的专利列表"""
    # 获取所有专利
    all_patents = database.get_all_patents()
    
    # 筛选已报奖的专利
    awarded_patents = []
    for patent in all_patents:
        if patent['award_status'] and patent['award_status'] not in ['', '无']:
            awarded_patents.append(patent)
            print(f"找到已报奖专利，ID: {patent['id']}, 标题: {patent['title']}, 奖项: {patent['award_status']}")
    
    # 按奖项状态排序
    awarded_patents.sort(key=lambda x: x['award_status'] if x['award_status'] else '')
    
    return render_template('award_candidates.html', patents=awarded_patents)


if __name__ == '__main__':
    # 这样可以直接通过 'python app.py' 运行，便于开发调试
    app.run(host='0.0.0.0', port=5000, debug=True)
