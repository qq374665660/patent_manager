# import_export.py

import os
import re
from datetime import datetime
from io import BytesIO

import pandas as pd

from config import UPLOAD_FOLDER
import database
from payment_calculator import calculate_payment

# 定义最少必填字段（放宽要求）
REQUIRED_FIELDS = ['application_number']
DEFAULT_REMINDER_EMAIL = 'default@company.com'


def _normalize_col(col) -> str:
    s = str(col).strip().lower()
    # 保留中英文和数字，去掉其他符号
    s = re.sub(r'[^0-9a-zA-Z\u4e00-\u9fff]+', '', s)
    return s


def _normalize_value(value):
    if value is None or pd.isna(value):
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value)).strip()
    return str(value).strip()


def _normalize_legal_status(value):
    """将导入的法律状态归一化为系统支持的值。"""
    if not value:
        return None
    v = str(value).strip()
    if not v:
        return None
    # 常见写法归一化
    if '授权' in v:
        return '授权'
    if '申请' in v:
        return '申请'
    if '驳回' in v or '拒绝' in v:
        return '驳回'
    if '失效' in v or '无效' in v or '过期' in v:
        return '失效'
    # 不识别则原样返回，避免误判
    return v


def _parse_date(value):
    if value is None or pd.isna(value):
        return None
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d')
    try:
        parsed = pd.to_datetime(value, errors='coerce')
        if pd.isna(parsed):
            return None
        return parsed.strftime('%Y-%m-%d')
    except Exception:
        return None


# Excel模板生成

def generate_template():
    """生成Excel导入模板"""
    df = pd.DataFrame(columns=[
        'application_number', 'public_number', 'title',
        'original_applicant', 'current_applicant', 'inventor',
        'agency', 'application_date', 'authorization_date',
        'ipc_class', 'strategic_industry', 'legal_status',
        'simple_status', 'patent_type', 'suggested_maintainer',
        'reminder_email', 'award_status'
    ])

    # 示例数据行（仅示例，可删除）
    df.loc[0] = [
        'CN202110123456.X',  # application_number - 必填
        'CN113456789A',      # public_number
        '一种示例专利名称',      # title
        '原始申请人',           # original_applicant
        '当前申请人',           # current_applicant
        '张三;李四;王五',        # inventor
        '代理机构',             # agency
        '2021-01-01',         # application_date
        '2022-01-01',         # authorization_date
        'G06F 9/00',          # ipc_class
        '信息技术',             # strategic_industry
        '授权',                # legal_status
        '有效',                # simple_status
        '发明',                # patent_type
        '张工',                # suggested_maintainer
        'example@company.com',# reminder_email
        '已报奖'               # award_status
    ]

    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='专利导入模板')
        worksheet = writer.sheets['专利导入模板']
        for i, col in enumerate(df.columns):
            column_width = max(len(col) * 2, 15)
            worksheet.column_dimensions[chr(65 + i)].width = column_width

    output.seek(0)
    return output


# 批量导入功能

def import_patents_from_excel(file, skip_duplicates=True):
    """从Excel导入专利（尽量宽松地匹配字段）"""
    results = {
        'total': 0,
        'success': 0,
        'duplicates': 0,
        'errors': []
    }

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    try:
        try:
            df = pd.read_excel(file, engine='openpyxl')
        except Exception as e1:
            try:
                file.seek(0)
                df = pd.read_excel(file, engine='xlrd')
            except Exception as e2:
                error_msg = f"openpyxl读取失败: {str(e1)}, xlrd读取失败: {str(e2)}"
                results['errors'].append({
                    'row': 0,
                    'message': f'无法读取Excel文件: {error_msg}'
                })
                return results

        df = df.dropna(how='all')
        results['total'] = len(df)

        column_aliases = {
            'application_number': [
                'application_number', 'applicationnumber', '申请号', '专利申请号', '申请编号'
            ],
            'title': [
                'title', '专利名称', '名称', '标题', '标题(中文)', '中文标题', '标题中文'
            ],
            'inventor': ['inventor', '发明人', '发明人列表'],
            'agency': ['agency', '代理机构', '代理'],
            'application_date': ['application_date', '申请日', '申请日期', 'filingdate'],
            'authorization_date': ['authorization_date', '授权公告日', '授权日', '授权公告日期'],
            'public_number': ['public_number', '公开(公告)号', '公开公告号', '公开号', '公告号', '公开公告编号'],
            'patent_type': ['patent_type', '专利类型', '专利种类', '类型'],
            'current_applicant': ['current_applicant', '当前权利人', '当前申请人', '权利人', '现权利人'],
            'original_applicant': ['original_applicant', '申请人', '原始申请人'],
            'legal_status': ['legal_status', '当前法律状态', '法律状态', '专利状态'],
            'simple_status': ['simple_status', '专利有效性', '有效性', '简要状态'],
            'authorization_notice_number': ['授权公告号', '授权号', '授权公告编号'],
            'ipc_class': ['ipc_class', 'IPC分类', '国际分类号', 'IPC'],
            'strategic_industry': ['strategic_industry', '战略性新兴产业', '战略产业'],
            'suggested_maintainer': ['suggested_maintainer', '建议维护人', '维护人', '负责人'],
            'reminder_email': ['reminder_email', '提醒邮箱', '提醒邮件', '邮箱'],
            'award_status': ['award_status', '奖项', '奖项状态', '获奖状态']
        }

        normalized_aliases = {}
        for std_col, aliases in column_aliases.items():
            alias_set = set(_normalize_col(a) for a in aliases)
            alias_set.add(_normalize_col(std_col))
            normalized_aliases[std_col] = alias_set

        column_mapping = {}
        for col in df.columns:
            norm = _normalize_col(col)
            for std_col, alias_set in normalized_aliases.items():
                if norm in alias_set:
                    column_mapping[col] = std_col
                    break
            if col not in column_mapping:
                # 兜底：处理带括号/说明的列名
                if '法律状态' in norm or '专利状态' in norm:
                    column_mapping[col] = 'legal_status'
                elif '简要状态' in norm or '有效性' in norm:
                    column_mapping[col] = 'simple_status'
                elif '奖项' in norm or '报奖' in norm or '获奖' in norm:
                    column_mapping[col] = 'award_status'

        df.rename(columns=column_mapping, inplace=True)

        for index, row in df.iterrows():
            try:
                data = {k: _normalize_value(v) for k, v in row.to_dict().items()}

                app_num = data.get('application_number')
                if not app_num:
                    app_num = data.get('public_number') or data.get('authorization_notice_number')
                    data['application_number'] = app_num

                if not app_num:
                    results['errors'].append({
                        'row': index + 2,
                        'message': '缺少申请号（application_number）'
                    })
                    continue

                data['application_number'] = app_num

                if not data.get('title'):
                    data['title'] = app_num

                if not data.get('public_number') and data.get('authorization_notice_number'):
                    data['public_number'] = data.get('authorization_notice_number')

                existing_patent = database.get_patent_by_application_number(app_num)
                if existing_patent:
                    results['duplicates'] += 1
                    if not skip_duplicates:
                        results['errors'].append({
                            'row': index + 2,
                            'message': f'申请号重复: {app_num}'
                        })
                    continue

                for date_field in ['application_date', 'authorization_date']:
                    if date_field in data and data[date_field]:
                        data[date_field] = _parse_date(data[date_field])

                if not data.get('reminder_email'):
                    data['reminder_email'] = DEFAULT_REMINDER_EMAIL
                
                if 'legal_status' in data:
                    data['legal_status'] = _normalize_legal_status(data.get('legal_status'))

                if data.get('application_date'):
                    payment_info = calculate_payment(data['application_date'])
                    data['next_due'] = payment_info.get('next_due')
                    data['due_amount'] = payment_info.get('amount')
                    status = payment_info.get('status')
                    if status == '正常' and not data.get('simple_status'):
                        data['simple_status'] = '有效'

                database.create_patent(data)
                results['success'] += 1

            except Exception as e:
                results['errors'].append({
                    'row': index + 2,
                    'message': f'导入失败: {str(e)}'
                })

    except Exception as e:
        results['errors'].append({
            'row': 0,
            'message': f'导入过程异常: {str(e)}'
        })

    return results
