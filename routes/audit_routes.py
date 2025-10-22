from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from app import db
from models import *

audit_bp = Blueprint('audit', __name__)

# ================================
# 異常通報與追蹤
# ================================

@audit_bp.route('/')
@login_required
def audit_dashboard():
    """稽核儀表板"""
    # 獲取異常統計
    total_issues = AuditIssues.query.count()
    open_issues = AuditIssues.query.filter_by(Status='open').count()
    investigating_issues = AuditIssues.query.filter_by(Status='investigating').count()
    resolved_issues = AuditIssues.query.filter_by(Status='resolved').count()
    closed_issues = AuditIssues.query.filter_by(Status='closed').count()
    
    # 按嚴重程度統計
    critical_issues = AuditIssues.query.filter_by(Severity='重大').count()
    major_issues = AuditIssues.query.filter_by(Severity='一般').count()
    minor_issues = AuditIssues.query.filter_by(Severity='輕微').count()
    
    # 按模組統計
    module_stats = db.session.query(
        AuditIssues.Module,
        db.func.count(AuditIssues.IssueID)
    ).group_by(AuditIssues.Module).all()
    
    # 獲取最近的異常記錄
    recent_issues = AuditIssues.query.order_by(
        AuditIssues.ReportDate.desc()
    ).limit(10).all()
    
    stats = {
        'total_issues': total_issues,
        'open_issues': open_issues,
        'investigating_issues': investigating_issues,
        'resolved_issues': resolved_issues,
        'closed_issues': closed_issues,
        'critical_issues': critical_issues,
        'major_issues': major_issues,
        'minor_issues': minor_issues,
        'module_stats': module_stats,
        'recent_issues': recent_issues
    }
    
    return render_template('audit/dashboard.html', stats=stats)

@audit_bp.route('/issues')
@login_required
def issue_list():
    """異常追蹤列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    module = request.args.get('module')
    severity = request.args.get('severity')
    status = request.args.get('status')
    reported_by = request.args.get('reported_by')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = AuditIssues.query
    
    if module:
        query = query.filter(AuditIssues.Module == module)
    
    if severity:
        query = query.filter(AuditIssues.Severity == severity)
    
    if status:
        query = query.filter(AuditIssues.Status == status)
    
    if reported_by:
        query = query.filter(AuditIssues.ReportedBy == reported_by)
    
    if start_date:
        query = query.filter(AuditIssues.ReportDate >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(AuditIssues.ReportDate <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    issues = query.order_by(AuditIssues.ReportDate.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('audit/issue_list.html', issues=issues)

@audit_bp.route('/issues/new', methods=['GET', 'POST'])
@login_required
def new_issue():
    """新增異常通報"""
    if request.method == 'POST':
        module = request.form.get('module')
        description = request.form.get('description')
        severity = request.form.get('severity')
        report_date = datetime.strptime(request.form.get('report_date'), '%Y-%m-%d').date()
        
        # 建立異常記錄
        issue = AuditIssues(
            Module=module,
            Description=description,
            ReportedBy=current_user.username,
            ReportDate=report_date,
            Severity=severity,
            Status='open'
        )
        
        db.session.add(issue)
        db.session.commit()
        
        flash('異常通報新增成功', 'success')
        return redirect(url_for('audit.issue_list'))
    
    return render_template('audit/new_issue.html')

@audit_bp.route('/issues/edit/<int:issue_id>', methods=['GET', 'POST'])
@login_required
def edit_issue(issue_id):
    """編輯異常記錄"""
    issue = AuditIssues.query.get_or_404(issue_id)
    
    if request.method == 'POST':
        issue.Module = request.form.get('module')
        issue.Description = request.form.get('description')
        issue.Severity = request.form.get('severity')
        issue.Status = request.form.get('status')
        issue.Resolution = request.form.get('resolution')
        issue.UpdatedAt = datetime.utcnow()
        
        # 如果狀態變更為已結案，記錄結案日期
        if issue.Status == 'closed' and not issue.ClosedDate:
            issue.ClosedDate = date.today()
        
        db.session.commit()
        flash('異常記錄更新成功', 'success')
        return redirect(url_for('audit.issue_list'))
    
    return render_template('audit/edit_issue.html', issue=issue)

@audit_bp.route('/issues/assign/<int:issue_id>', methods=['POST'])
@login_required
def assign_issue(issue_id):
    """指派異常處理人"""
    issue = AuditIssues.query.get_or_404(issue_id)
    assigned_to = request.form.get('assigned_to')
    
    issue.VerifiedBy = assigned_to
    issue.Status = 'investigating'
    issue.UpdatedAt = datetime.utcnow()
    
    db.session.commit()
    flash('異常已指派處理', 'success')
    return redirect(url_for('audit.view_issue', issue_id=issue_id))

@audit_bp.route('/issues/view/<int:issue_id>')
@login_required
def view_issue(issue_id):
    """查看異常詳情"""
    issue = AuditIssues.query.get_or_404(issue_id)
    return render_template('audit/view_issue.html', issue=issue)

@audit_bp.route('/issues/resolve/<int:issue_id>', methods=['POST'])
@login_required
def resolve_issue(issue_id):
    """解決異常"""
    issue = AuditIssues.query.get_or_404(issue_id)
    resolution = request.form.get('resolution')
    
    issue.Status = 'resolved'
    issue.Resolution = resolution
    issue.VerifiedBy = current_user.username
    issue.UpdatedAt = datetime.utcnow()
    
    db.session.commit()
    flash('異常已標記為已解決', 'success')
    return redirect(url_for('audit.view_issue', issue_id=issue_id))

@audit_bp.route('/issues/close/<int:issue_id>', methods=['POST'])
@login_required
def close_issue(issue_id):
    """結案異常"""
    issue = AuditIssues.query.get_or_404(issue_id)
    
    issue.Status = 'closed'
    issue.ClosedDate = date.today()
    issue.VerifiedBy = current_user.username
    issue.UpdatedAt = datetime.utcnow()
    
    db.session.commit()
    flash('異常已結案', 'success')
    return redirect(url_for('audit.view_issue', issue_id=issue_id))

# ================================
# 稽核報表
# ================================

@audit_bp.route('/reports')
@login_required
def audit_reports():
    """稽核報表主頁"""
    return render_template('audit/audit_reports.html')

@audit_bp.route('/reports/issue-summary')
@login_required
def issue_summary():
    """異常彙總報表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 計算該月份的異常統計
    year, month = year_month.split('-')
    start_date = date(int(year), int(month), 1)
    if month == '12':
        end_date = date(int(year) + 1, 1, 1)
    else:
        end_date = date(int(year), int(month) + 1, 1)
    
    # 獲取該期間的異常記錄
    issues = AuditIssues.query.filter(
        AuditIssues.ReportDate >= start_date,
        AuditIssues.ReportDate < end_date
    ).all()
    
    # 按模組統計
    module_stats = {}
    for issue in issues:
        module = issue.Module
        if module not in module_stats:
            module_stats[module] = {
                'total': 0,
                'open': 0,
                'investigating': 0,
                'resolved': 0,
                'closed': 0
            }
        
        module_stats[module]['total'] += 1
        module_stats[module][issue.Status] += 1
    
    # 按嚴重程度統計
    severity_stats = {
        '重大': len([i for i in issues if i.Severity == '重大']),
        '一般': len([i for i in issues if i.Severity == '一般']),
        '輕微': len([i for i in issues if i.Severity == '輕微'])
    }
    
    return render_template('audit/issue_summary.html', 
                         module_stats=module_stats, 
                         severity_stats=severity_stats,
                         year_month=year_month)

@audit_bp.route('/reports/response-time')
@login_required
def response_time_report():
    """異常回應時間報表"""
    # 計算已結案異常的處理時間
    closed_issues = AuditIssues.query.filter_by(Status='closed').all()
    
    response_data = []
    for issue in closed_issues:
        if issue.ClosedDate:
            response_days = (issue.ClosedDate - issue.ReportDate).days
            response_data.append({
                'issue': issue,
                'response_days': response_days
            })
    
    # 計算平均處理時間
    avg_response_days = sum(item['response_days'] for item in response_data) / len(response_data) if response_data else 0
    
    return render_template('audit/response_time_report.html', 
                         response_data=response_data, 
                         avg_response_days=avg_response_days)

# ================================
# 系統監控
# ================================

@audit_bp.route('/monitoring')
@login_required
def system_monitoring():
    """系統監控頁面"""
    # 檢查傳票借貸平衡
    unbalanced_journals = check_journal_balance()
    
    # 檢查逾期簽核
    overdue_approvals = check_overdue_approvals()
    
    # 檢查低庫存
    low_stock_items = check_low_stock()
    
    # 檢查異常交易
    suspicious_transactions = check_suspicious_transactions()
    
    monitoring_data = {
        'unbalanced_journals': unbalanced_journals,
        'overdue_approvals': overdue_approvals,
        'low_stock_items': low_stock_items,
        'suspicious_transactions': suspicious_transactions
    }
    
    return render_template('audit/system_monitoring.html', monitoring_data=monitoring_data)

# ================================
# 輔助函數
# ================================

def check_journal_balance():
    """檢查傳票借貸平衡"""
    # 查詢借貸不平衡的傳票
    unbalanced = db.session.query(JournalEntries).join(JournalDetails).group_by(
        JournalEntries.JournalID
    ).having(
        db.func.sum(JournalDetails.Debit) != db.func.sum(JournalDetails.Credit)
    ).all()
    
    return unbalanced

def check_overdue_approvals():
    """檢查逾期簽核"""
    # 查詢超過3天未簽核的傳票
    three_days_ago = date.today() - timedelta(days=3)
    overdue = JournalEntries.query.filter(
        JournalEntries.Status == 'submitted',
        JournalEntries.CreatedAt < three_days_ago
    ).all()
    
    return overdue

def check_low_stock():
    """檢查低庫存"""
    # 查詢庫存低於補貨下限的項目
    low_stock = Inventory.query.filter(
        Inventory.Quantity <= Inventory.ReorderLevel,
        Inventory.IsActive == True
    ).all()
    
    return low_stock

def check_suspicious_transactions():
    """檢查異常交易"""
    # 查詢金額過大的交易（例如超過100萬）
    suspicious = JournalDetails.query.filter(
        db.or_(
            JournalDetails.Debit > 1000000,
            JournalDetails.Credit > 1000000
        )
    ).all()
    
    return suspicious
