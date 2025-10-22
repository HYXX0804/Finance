from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from decimal import Decimal
from app import db
from models import *

inventory_bp = Blueprint('inventory', __name__)

# ================================
# 庫存管理
# ================================

@inventory_bp.route('/')
@login_required
def inventory_list():
    """庫存列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    category = request.args.get('category')
    location = request.args.get('location')
    low_stock = request.args.get('low_stock')
    search = request.args.get('search')
    
    query = Inventory.query.filter_by(IsActive=True)
    
    if category:
        query = query.filter(Inventory.Category == category)
    
    if location:
        query = query.filter(Inventory.Location == location)
    
    if low_stock == 'true':
        query = query.filter(Inventory.Quantity <= Inventory.ReorderLevel)
    
    if search:
        query = query.filter(Inventory.ItemName.contains(search))
    
    items = query.order_by(Inventory.ItemName).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('inventory/inventory_list.html', items=items)

@inventory_bp.route('/new', methods=['GET', 'POST'])
@login_required
def new_item():
    """新增庫存項目"""
    if request.method == 'POST':
        item_name = request.form.get('item_name')
        unit = request.form.get('unit')
        quantity = Decimal(request.form.get('quantity', '0'))
        location = request.form.get('location')
        reorder_level = Decimal(request.form.get('reorder_level', '0'))
        unit_price = Decimal(request.form.get('unit_price', '0'))
        category = request.form.get('category')
        
        # 建立庫存項目
        item = Inventory(
            ItemName=item_name,
            Unit=unit,
            Quantity=quantity,
            Location=location,
            ReorderLevel=reorder_level,
            UnitPrice=unit_price,
            Category=category
        )
        
        db.session.add(item)
        db.session.commit()
        
        flash('庫存項目新增成功', 'success')
        return redirect(url_for('inventory.inventory_list'))
    
    return render_template('inventory/new_item.html')

@inventory_bp.route('/edit/<int:item_id>', methods=['GET', 'POST'])
@login_required
def edit_item(item_id):
    """編輯庫存項目"""
    item = Inventory.query.get_or_404(item_id)
    
    if request.method == 'POST':
        item.ItemName = request.form.get('item_name')
        item.Unit = request.form.get('unit')
        item.Quantity = Decimal(request.form.get('quantity', '0'))
        item.Location = request.form.get('location')
        item.ReorderLevel = Decimal(request.form.get('reorder_level', '0'))
        item.UnitPrice = Decimal(request.form.get('unit_price', '0'))
        item.Category = request.form.get('category')
        
        db.session.commit()
        flash('庫存項目更新成功', 'success')
        return redirect(url_for('inventory.inventory_list'))
    
    return render_template('inventory/edit_item.html', item=item)

@inventory_bp.route('/deactivate/<int:item_id>')
@login_required
def deactivate_item(item_id):
    """停用庫存項目"""
    item = Inventory.query.get_or_404(item_id)
    item.IsActive = False
    
    db.session.commit()
    flash('庫存項目已停用', 'success')
    return redirect(url_for('inventory.inventory_list'))

# ================================
# 庫存異動
# ================================

@inventory_bp.route('/movement')
@login_required
def movement_list():
    """庫存異動列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    item_id = request.args.get('item_id')
    movement_type = request.args.get('type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    project_id = request.args.get('project_id')
    
    query = StockMovement.query
    
    if item_id:
        query = query.filter(StockMovement.ItemID == item_id)
    
    if movement_type:
        query = query.filter(StockMovement.Type == movement_type)
    
    if start_date:
        query = query.filter(StockMovement.Date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(StockMovement.Date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    if project_id:
        query = query.filter(StockMovement.ProjectID == project_id)
    
    movements = query.order_by(StockMovement.Date.desc(), StockMovement.CreatedAt.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('inventory/movement_list.html', movements=movements)

@inventory_bp.route('/movement/new', methods=['GET', 'POST'])
@login_required
def new_movement():
    """新增庫存異動"""
    if request.method == 'POST':
        item_id = request.form.get('item_id')
        movement_type = request.form.get('type')
        quantity = Decimal(request.form.get('quantity', '0'))
        movement_date = datetime.strptime(request.form.get('movement_date'), '%Y-%m-%d').date()
        project_id = request.form.get('project_id')
        reference_no = request.form.get('reference_no')
        unit_price = Decimal(request.form.get('unit_price', '0'))
        total_amount = quantity * unit_price
        
        # 檢查庫存是否足夠（出庫時）
        if movement_type == '出庫':
            item = Inventory.query.get_or_404(item_id)
            if item.Quantity < quantity:
                flash('庫存不足，無法出庫', 'error')
                return redirect(url_for('inventory.new_movement'))
        
        # 建立庫存異動記錄
        movement = StockMovement(
            ItemID=item_id,
            Type=movement_type,
            Quantity=quantity,
            Date=movement_date,
            ProjectID=project_id,
            ReferenceNo=reference_no,
            UnitPrice=unit_price,
            TotalAmount=total_amount,
            CreatedBy=current_user.username
        )
        
        db.session.add(movement)
        
        # 更新庫存數量
        item = Inventory.query.get_or_404(item_id)
        if movement_type == '入庫':
            item.Quantity += quantity
        else:  # 出庫
            item.Quantity -= quantity
        
        db.session.commit()
        
        flash('庫存異動記錄新增成功', 'success')
        return redirect(url_for('inventory.movement_list'))
    
    # GET 請求，顯示表單
    items = Inventory.query.filter_by(IsActive=True).order_by(Inventory.ItemName).all()
    projects = Projects.query.filter_by(Status='active').all()
    
    return render_template('inventory/new_movement.html', items=items, projects=projects)

@inventory_bp.route('/movement/edit/<int:movement_id>', methods=['GET', 'POST'])
@login_required
def edit_movement(movement_id):
    """編輯庫存異動"""
    movement = StockMovement.query.get_or_404(movement_id)
    
    if request.method == 'POST':
        # 先還原庫存
        item = Inventory.query.get_or_404(movement.ItemID)
        if movement.Type == '入庫':
            item.Quantity -= movement.Quantity
        else:  # 出庫
            item.Quantity += movement.Quantity
        
        # 更新異動記錄
        movement.ItemID = request.form.get('item_id')
        movement.Type = request.form.get('type')
        movement.Quantity = Decimal(request.form.get('quantity', '0'))
        movement.Date = datetime.strptime(request.form.get('movement_date'), '%Y-%m-%d').date()
        movement.ProjectID = request.form.get('project_id')
        movement.ReferenceNo = request.form.get('reference_no')
        movement.UnitPrice = Decimal(request.form.get('unit_price', '0'))
        movement.TotalAmount = movement.Quantity * movement.UnitPrice
        
        # 更新庫存
        if movement.Type == '入庫':
            item.Quantity += movement.Quantity
        else:  # 出庫
            item.Quantity -= movement.Quantity
        
        db.session.commit()
        flash('庫存異動記錄更新成功', 'success')
        return redirect(url_for('inventory.movement_list'))
    
    items = Inventory.query.filter_by(IsActive=True).order_by(Inventory.ItemName).all()
    projects = Projects.query.filter_by(Status='active').all()
    
    return render_template('inventory/edit_movement.html', movement=movement, items=items, projects=projects)

# ================================
# 庫存報表
# ================================

@inventory_bp.route('/reports')
@login_required
def inventory_reports():
    """庫存報表主頁"""
    return render_template('inventory/inventory_reports.html')

@inventory_bp.route('/reports/low-stock')
@login_required
def low_stock_report():
    """低庫存報表"""
    # 獲取庫存低於補貨下限的項目
    low_stock_items = Inventory.query.filter(
        Inventory.Quantity <= Inventory.ReorderLevel,
        Inventory.IsActive == True
    ).order_by(Inventory.ItemName).all()
    
    return render_template('inventory/low_stock_report.html', items=low_stock_items)

@inventory_bp.route('/reports/movement-summary')
@login_required
def movement_summary():
    """庫存異動彙總表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 計算各項目的異動統計
    year, month = year_month.split('-')
    start_date = date(int(year), int(month), 1)
    if month == '12':
        end_date = date(int(year) + 1, 1, 1)
    else:
        end_date = date(int(year), int(month) + 1, 1)
    
    # 獲取該期間的異動記錄
    movements = StockMovement.query.filter(
        StockMovement.Date >= start_date,
        StockMovement.Date < end_date
    ).all()
    
    # 按項目統計異動
    summary_data = {}
    for movement in movements:
        item_id = movement.ItemID
        if item_id not in summary_data:
            item = Inventory.query.get(item_id)
            summary_data[item_id] = {
                'item': item,
                'in_quantity': 0,
                'out_quantity': 0,
                'in_amount': 0,
                'out_amount': 0
            }
        
        if movement.Type == '入庫':
            summary_data[item_id]['in_quantity'] += movement.Quantity
            summary_data[item_id]['in_amount'] += movement.TotalAmount
        else:  # 出庫
            summary_data[item_id]['out_quantity'] += movement.Quantity
            summary_data[item_id]['out_amount'] += movement.TotalAmount
    
    return render_template('inventory/movement_summary.html', 
                         summary_data=summary_data, 
                         year_month=year_month)

@inventory_bp.route('/reports/stock-valuation')
@login_required
def stock_valuation():
    """庫存評價表"""
    # 獲取所有庫存項目及其評價
    items = Inventory.query.filter_by(IsActive=True).order_by(Inventory.ItemName).all()
    
    valuation_data = []
    total_value = 0
    
    for item in items:
        item_value = item.Quantity * (item.UnitPrice or 0)
        total_value += item_value
        
        valuation_data.append({
            'item': item,
            'quantity': item.Quantity,
            'unit_price': item.UnitPrice or 0,
            'total_value': item_value
        })
    
    return render_template('inventory/stock_valuation.html', 
                         valuation_data=valuation_data, 
                         total_value=total_value)
