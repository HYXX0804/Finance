from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_required, current_user
from datetime import datetime, date
from decimal import Decimal
from app import db
from models import *

finance_bp = Blueprint('finance', __name__)

# ================================
# 科目管理
# ================================

@finance_bp.route('/accounts')
@login_required
def accounts():
    """科目管理頁面"""
    accounts = Accounts.query.filter_by(IsActive=True).order_by(Accounts.AccountID).all()
    return render_template('finance/accounts.html', accounts=accounts)

@finance_bp.route('/accounts/new', methods=['GET', 'POST'])
@login_required
def new_account():
    """新增科目"""
    if request.method == 'POST':
        account_id = request.form.get('account_id')
        account_name = request.form.get('account_name')
        account_type = request.form.get('account_type')
        parent_account_id = request.form.get('parent_account_id') or None
        
        # 檢查科目代號是否重複
        existing_account = Accounts.query.filter_by(AccountID=account_id).first()
        if existing_account:
            flash('科目代號已存在', 'error')
            return redirect(url_for('finance.new_account'))
        
        account = Accounts(
            AccountID=account_id,
            AccountName=account_name,
            AccountType=account_type,
            ParentAccountID=parent_account_id
        )
        
        db.session.add(account)
        db.session.commit()
        
        flash('科目新增成功', 'success')
        return redirect(url_for('finance.accounts'))
    
    # GET 請求，顯示表單
    parent_accounts = Accounts.query.filter_by(IsActive=True).all()
    return render_template('finance/new_account.html', parent_accounts=parent_accounts)

@finance_bp.route('/accounts/edit/<int:account_id>', methods=['GET', 'POST'])
@login_required
def edit_account(account_id):
    """編輯科目"""
    account = Accounts.query.get_or_404(account_id)
    
    if request.method == 'POST':
        account.AccountName = request.form.get('account_name')
        account.AccountType = request.form.get('account_type')
        account.ParentAccountID = request.form.get('parent_account_id') or None
        account.UpdatedAt = datetime.utcnow()
        
        db.session.commit()
        flash('科目更新成功', 'success')
        return redirect(url_for('finance.accounts'))
    
    parent_accounts = Accounts.query.filter_by(IsActive=True).all()
    return render_template('finance/edit_account.html', account=account, parent_accounts=parent_accounts)

@finance_bp.route('/accounts/deactivate/<int:account_id>')
@login_required
def deactivate_account(account_id):
    """停用科目"""
    account = Accounts.query.get_or_404(account_id)
    account.IsActive = False
    account.UpdatedAt = datetime.utcnow()
    
    db.session.commit()
    flash('科目已停用', 'success')
    return redirect(url_for('finance.accounts'))

# ================================
# 傳票登錄
# ================================

@finance_bp.route('/journal/new', methods=['GET', 'POST'])
@login_required
def new_journal():
    """傳票登錄"""
    if request.method == 'POST':
        journal_date = datetime.strptime(request.form.get('journal_date'), '%Y-%m-%d').date()
        description = request.form.get('description')
        status = request.form.get('status', 'draft')
        
        # 建立傳票主檔
        journal = JournalEntries(
            JournalDate=journal_date,
            Description=description,
            CreatedBy=current_user.username,
            Status=status
        )
        
        db.session.add(journal)
        db.session.flush()  # 取得 JournalID
        
        # 處理傳票明細
        total_debit = Decimal('0')
        total_credit = Decimal('0')
        
        # 獲取表單中的明細資料
        account_ids = request.form.getlist('account_id')
        debits = request.form.getlist('debit')
        credits = request.form.getlist('credit')
        descriptions = request.form.getlist('detail_description')
        project_ids = request.form.getlist('project_id')
        
        for i, account_id in enumerate(account_ids):
            if account_id:  # 確保有選擇科目
                debit_amount = Decimal(debits[i]) if debits[i] else Decimal('0')
                credit_amount = Decimal(credits[i]) if credits[i] else Decimal('0')
                
                # 檢查借貸金額
                if debit_amount > 0 and credit_amount > 0:
                    flash('每筆明細只能有借方或貸方金額', 'error')
                    return redirect(url_for('finance.new_journal'))
                
                if debit_amount == 0 and credit_amount == 0:
                    continue  # 跳過空白明細
                
                detail = JournalDetails(
                    JournalID=journal.JournalID,
                    AccountID=account_id,
                    Debit=debit_amount,
                    Credit=credit_amount,
                    Description=descriptions[i],
                    ProjectID=project_ids[i] if project_ids[i] else None
                )
                
                db.session.add(detail)
                total_debit += debit_amount
                total_credit += credit_amount
        
        # 檢查借貸平衡
        if total_debit != total_credit:
            flash('借方總額與貸方總額不平衡', 'error')
            db.session.rollback()
            return redirect(url_for('finance.new_journal'))
        
        # 更新傳票總額
        journal.TotalDebit = total_debit
        journal.TotalCredit = total_credit
        
        db.session.commit()
        
        flash('傳票建立成功', 'success')
        return redirect(url_for('finance.journal_list'))
    
    # GET 請求，顯示表單
    accounts = Accounts.query.filter_by(IsActive=True).order_by(Accounts.AccountID).all()
    projects = Projects.query.filter_by(Status='active').all()
    return render_template('finance/new_journal.html', accounts=accounts, projects=projects)

# ================================
# 傳票查詢與列印
# ================================

@finance_bp.route('/journal/list')
@login_required
def journal_list():
    """傳票查詢列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    status = request.args.get('status')
    search = request.args.get('search')
    
    query = JournalEntries.query
    
    if start_date:
        query = query.filter(JournalEntries.JournalDate >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(JournalEntries.JournalDate <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    if status:
        query = query.filter(JournalEntries.Status == status)
    
    if search:
        query = query.filter(JournalEntries.Description.contains(search))
    
    journals = query.order_by(JournalEntries.JournalDate.desc(), JournalEntries.JournalID.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('finance/journal_list.html', journals=journals)

@finance_bp.route('/journal/view/<int:journal_id>')
@login_required
def view_journal(journal_id):
    """查看傳票詳情"""
    journal = JournalEntries.query.get_or_404(journal_id)
    details = JournalDetails.query.filter_by(JournalID=journal_id).all()
    
    return render_template('finance/view_journal.html', journal=journal, details=details)

@finance_bp.route('/journal/approve/<int:journal_id>')
@login_required
def approve_journal(journal_id):
    """核准傳票"""
    journal = JournalEntries.query.get_or_404(journal_id)
    
    if journal.Status != 'submitted':
        flash('只能核准已送審的傳票', 'error')
        return redirect(url_for('finance.view_journal', journal_id=journal_id))
    
    journal.Status = 'approved'
    journal.ApprovedBy = current_user.username
    journal.UpdatedAt = datetime.utcnow()
    
    db.session.commit()
    flash('傳票核准成功', 'success')
    return redirect(url_for('finance.view_journal', journal_id=journal_id))

@finance_bp.route('/journal/print/<int:journal_id>')
@login_required
def print_journal(journal_id):
    """列印傳票"""
    journal = JournalEntries.query.get_or_404(journal_id)
    details = JournalDetails.query.filter_by(JournalID=journal_id).all()
    
    return render_template('finance/print_journal.html', journal=journal, details=details)

# ================================
# 月結作業
# ================================

@finance_bp.route('/monthly-close')
@login_required
def monthly_close():
    """月結作業頁面"""
    # 獲取已鎖定的月份
    locked_months = LockTable.query.filter_by(Status='locked').order_by(LockTable.YearMonth.desc()).all()
    
    # 獲取未結帳的傳票
    pending_journals = JournalEntries.query.filter_by(Status='approved').all()
    
    return render_template('finance/monthly_close.html', locked_months=locked_months, pending_journals=pending_journals)

@finance_bp.route('/monthly-close/lock', methods=['POST'])
@login_required
def lock_month():
    """鎖定月份"""
    year_month = request.form.get('year_month')
    
    # 檢查是否已經鎖定
    existing_lock = LockTable.query.filter_by(YearMonth=year_month).first()
    if existing_lock and existing_lock.Status == 'locked':
        flash('該月份已經鎖定', 'error')
        return redirect(url_for('finance.monthly_close'))
    
    # 檢查是否有未核准的傳票
    year, month = year_month.split('-')
    start_date = date(int(year), int(month), 1)
    if month == '12':
        end_date = date(int(year) + 1, 1, 1)
    else:
        end_date = date(int(year), int(month) + 1, 1)
    
    pending_journals = JournalEntries.query.filter(
        JournalEntries.JournalDate >= start_date,
        JournalEntries.JournalDate < end_date,
        JournalEntries.Status != 'approved'
    ).count()
    
    if pending_journals > 0:
        flash(f'該月份尚有 {pending_journals} 筆未核准的傳票', 'error')
        return redirect(url_for('finance.monthly_close'))
    
    # 建立鎖定記錄
    lock_record = LockTable(
        YearMonth=year_month,
        Status='locked',
        LockedBy=current_user.username,
        LockedAt=datetime.utcnow()
    )
    
    db.session.add(lock_record)
    db.session.commit()
    
    flash(f'{year_month} 月份已成功鎖定', 'success')
    return redirect(url_for('finance.monthly_close'))

# ================================
# 財務報表
# ================================

@finance_bp.route('/reports')
@login_required
def reports():
    """財務報表主頁"""
    return render_template('finance/reports.html')

@finance_bp.route('/reports/balance-sheet')
@login_required
def balance_sheet():
    """資產負債表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 獲取報表結構
    report_structure = ReportStructure.query.filter_by(
        ReportType='balance_sheet'
    ).order_by(ReportStructure.OrderNo).all()
    
    # 計算各科目餘額
    report_data = []
    for row in report_structure:
        if row.FormulaType == 'SUM':
            # 計算科目餘額
            balance = calculate_account_balance(row.RowID, year_month)
            report_data.append({
                'row_id': row.RowID,
                'title': row.RowTitle,
                'amount': balance,
                'level': row.Level
            })
        else:
            report_data.append({
                'row_id': row.RowID,
                'title': row.RowTitle,
                'amount': 0,
                'level': row.Level
            })
    
    return render_template('finance/balance_sheet.html', report_data=report_data, year_month=year_month)

@finance_bp.route('/reports/income-statement')
@login_required
def income_statement():
    """損益表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 計算損益表資料
    # 這裡需要根據實際的報表結構來計算
    return render_template('finance/income_statement.html', year_month=year_month)

@finance_bp.route('/reports/cash-flow')
@login_required
def cash_flow():
    """現金流量表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    return render_template('finance/cash_flow.html', year_month=year_month)

# ================================
# 系統設定
# ================================

@finance_bp.route('/settings')
@login_required
def settings():
    """系統設定"""
    return render_template('finance/settings.html')

# ================================
# 輔助函數
# ================================

def calculate_account_balance(account_id, year_month):
    """計算科目餘額"""
    year, month = year_month.split('-')
    start_date = date(int(year), int(month), 1)
    if month == '12':
        end_date = date(int(year) + 1, 1, 1)
    else:
        end_date = date(int(year), int(month) + 1, 1)
    
    # 計算借方總額
    debit_total = db.session.query(db.func.sum(JournalDetails.Debit)).join(JournalEntries).filter(
        JournalDetails.AccountID == account_id,
        JournalEntries.JournalDate >= start_date,
        JournalEntries.JournalDate < end_date,
        JournalEntries.Status == 'approved'
    ).scalar() or Decimal('0')
    
    # 計算貸方總額
    credit_total = db.session.query(db.func.sum(JournalDetails.Credit)).join(JournalEntries).filter(
        JournalDetails.AccountID == account_id,
        JournalEntries.JournalDate >= start_date,
        JournalEntries.JournalDate < end_date,
        JournalEntries.Status == 'approved'
    ).scalar() or Decimal('0')
    
    # 根據科目類型決定餘額計算方式
    account = Accounts.query.get(account_id)
    if account and account.AccountType in ['資產', '費用']:
        return debit_total - credit_total
    else:
        return credit_total - debit_total
