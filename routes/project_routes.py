from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from decimal import Decimal
from app import db
from models import *

project_bp = Blueprint('project', __name__)

# ================================
# 專案管理
# ================================

@project_bp.route('/')
@login_required
def project_list():
    """專案列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    status = request.args.get('status')
    manager = request.args.get('manager')
    client_name = request.args.get('client_name')
    
    query = Projects.query
    
    if status:
        query = query.filter(Projects.Status == status)
    
    if manager:
        query = query.filter(Projects.Manager == manager)
    
    if client_name:
        query = query.filter(Projects.ClientName.contains(client_name))
    
    projects = query.order_by(Projects.CreatedAt.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('project/project_list.html', projects=projects)

@project_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new_project():
    """新增專案"""
    if request.method == 'POST':
        project_name = request.form.get('project_name')
        client_name = request.form.get('client_name')
        budget = Decimal(request.form.get('budget', '0'))
        start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date() if request.form.get('start_date') else None
        end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date() if request.form.get('end_date') else None
        manager = request.form.get('manager')
        status = request.form.get('status', 'active')
        
        # 建立專案
        project = Projects(
            ProjectName=project_name,
            ClientName=client_name,
            Budget=budget,
            StartDate=start_date,
            EndDate=end_date,
            Manager=manager,
            Status=status
        )
        
        db.session.add(project)
        db.session.commit()
        
        flash('專案建立成功', 'success')
        return redirect(url_for('project.project_list'))
    
    return render_template('project/new_project.html')

@project_bp.route('/edit/<int:project_id>', methods=['GET', 'POST'])
@login_required
def edit_project(project_id):
    """編輯專案"""
    project = Projects.query.get_or_404(project_id)
    
    if request.method == 'POST':
        project.ProjectName = request.form.get('project_name')
        project.ClientName = request.form.get('client_name')
        project.Budget = Decimal(request.form.get('budget', '0'))
        project.StartDate = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date() if request.form.get('start_date') else None
        project.EndDate = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date() if request.form.get('end_date') else None
        project.Manager = request.form.get('manager')
        project.Status = request.form.get('status')
        project.UpdatedAt = datetime.utcnow()
        
        db.session.commit()
        flash('專案更新成功', 'success')
        return redirect(url_for('project.project_list'))
    
    return render_template('project/edit_project.html', project=project)

@project_bp.route('/view/<int:project_id>')
@login_required
def view_project(project_id):
    """查看專案詳情"""
    project = Projects.query.get_or_404(project_id)
    costs = ProjectCosts.query.filter_by(ProjectID=project_id).order_by(ProjectCosts.CostDate.desc()).all()
    
    # 計算總成本
    total_cost = sum(cost.Amount for cost in costs)
    
    # 計算各類別成本
    cost_by_type = {}
    for cost in costs:
        if cost.CostType not in cost_by_type:
            cost_by_type[cost.CostType] = 0
        cost_by_type[cost.CostType] += cost.Amount
    
    return render_template('project/view_project.html', 
                         project=project, 
                         costs=costs, 
                         total_cost=total_cost,
                         cost_by_type=cost_by_type)

# ================================
# 專案成本管理
# ================================

@project_bp.route('/<int:project_id>/costs')
@login_required
def project_costs(project_id):
    """專案成本列表"""
    project = Projects.query.get_or_404(project_id)
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    cost_type = request.args.get('cost_type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = ProjectCosts.query.filter_by(ProjectID=project_id)
    
    if cost_type:
        query = query.filter(ProjectCosts.CostType == cost_type)
    
    if start_date:
        query = query.filter(ProjectCosts.CostDate >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(ProjectCosts.CostDate <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    costs = query.order_by(ProjectCosts.CostDate.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('project/project_costs.html', project=project, costs=costs)

@project_bp.route('/<int:project_id>/costs/new', methods=['GET', 'POST'])
@login_required
def new_project_cost(project_id):
    """新增專案成本"""
    project = Projects.query.get_or_404(project_id)
    
    if request.method == 'POST':
        cost_type = request.form.get('cost_type')
        amount = Decimal(request.form.get('amount', '0'))
        source_type = request.form.get('source_type')
        source_id = request.form.get('source_id')
        description = request.form.get('description')
        cost_date = datetime.strptime(request.form.get('cost_date'), '%Y-%m-%d').date()
        
        # 建立專案成本
        cost = ProjectCosts(
            ProjectID=project_id,
            CostType=cost_type,
            Amount=amount,
            SourceType=source_type,
            SourceID=source_id,
            Description=description,
            CostDate=cost_date
        )
        
        db.session.add(cost)
        db.session.commit()
        
        flash('專案成本新增成功', 'success')
        return redirect(url_for('project.project_costs', project_id=project_id))
    
    return render_template('project/new_project_cost.html', project=project)

@project_bp.route('/<int:project_id>/costs/edit/<int:cost_id>', methods=['GET', 'POST'])
@login_required
def edit_project_cost(project_id, cost_id):
    """編輯專案成本"""
    project = Projects.query.get_or_404(project_id)
    cost = ProjectCosts.query.get_or_404(cost_id)
    
    if request.method == 'POST':
        cost.CostType = request.form.get('cost_type')
        cost.Amount = Decimal(request.form.get('amount', '0'))
        cost.SourceType = request.form.get('source_type')
        cost.SourceID = request.form.get('source_id')
        cost.Description = request.form.get('description')
        cost.CostDate = datetime.strptime(request.form.get('cost_date'), '%Y-%m-%d').date()
        
        db.session.commit()
        flash('專案成本更新成功', 'success')
        return redirect(url_for('project.project_costs', project_id=project_id))
    
    return render_template('project/edit_project_cost.html', project=project, cost=cost)

# ================================
# 專案報表
# ================================

@project_bp.route('/reports')
@login_required
def project_reports():
    """專案報表主頁"""
    return render_template('project/project_reports.html')

@project_bp.route('/reports/profit-analysis')
@login_required
def profit_analysis():
    """專案損益分析表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 獲取所有專案的損益資料
    projects = Projects.query.filter_by(Status='active').all()
    
    profit_data = []
    for project in projects:
        # 計算專案收入（從傳票中計算）
        revenue = calculate_project_revenue(project.ProjectID, year_month)
        
        # 計算專案成本
        costs = ProjectCosts.query.filter_by(ProjectID=project.ProjectID).all()
        total_cost = sum(cost.Amount for cost in costs)
        
        # 計算毛利
        gross_profit = revenue - total_cost
        gross_profit_rate = (gross_profit / revenue * 100) if revenue > 0 else 0
        
        profit_data.append({
            'project': project,
            'revenue': revenue,
            'total_cost': total_cost,
            'gross_profit': gross_profit,
            'gross_profit_rate': gross_profit_rate
        })
    
    return render_template('project/profit_analysis.html', profit_data=profit_data, year_month=year_month)

@project_bp.route('/reports/budget-tracking')
@login_required
def budget_tracking():
    """預算執行追蹤表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 獲取所有專案的預算執行情況
    projects = Projects.query.all()
    
    budget_data = []
    for project in projects:
        # 計算實際支出
        costs = ProjectCosts.query.filter_by(ProjectID=project.ProjectID).all()
        actual_cost = sum(cost.Amount for cost in costs)
        
        # 計算預算差異
        budget_variance = actual_cost - (project.Budget or 0)
        budget_variance_rate = (budget_variance / (project.Budget or 1) * 100) if project.Budget else 0
        
        budget_data.append({
            'project': project,
            'budget': project.Budget or 0,
            'actual_cost': actual_cost,
            'budget_variance': budget_variance,
            'budget_variance_rate': budget_variance_rate
        })
    
    return render_template('project/budget_tracking.html', budget_data=budget_data, year_month=year_month)

# ================================
# 輔助函數
# ================================

def calculate_project_revenue(project_id, year_month):
    """計算專案收入"""
    year, month = year_month.split('-')
    start_date = date(int(year), int(month), 1)
    if month == '12':
        end_date = date(int(year) + 1, 1, 1)
    else:
        end_date = date(int(year), int(month) + 1, 1)
    
    # 從傳票明細中計算專案收入
    revenue = db.session.query(db.func.sum(JournalDetails.Credit)).join(JournalEntries).filter(
        JournalDetails.ProjectID == project_id,
        JournalEntries.JournalDate >= start_date,
        JournalEntries.JournalDate < end_date,
        JournalEntries.Status == 'approved'
    ).scalar() or Decimal('0')
    
    return revenue
