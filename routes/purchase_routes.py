from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from decimal import Decimal
from app import db
from models import *

purchase_bp = Blueprint('purchase', __name__)

# ================================
# 請購單管理
# ================================

@purchase_bp.route('/request')
@login_required
def request_list():
    """請購單列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    status = request.args.get('status')
    department = request.args.get('department')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = PurchaseRequest.query
    
    if status:
        query = query.filter(PurchaseRequest.Status == status)
    
    if department:
        query = query.filter(PurchaseRequest.Department == department)
    
    if start_date:
        query = query.filter(PurchaseRequest.RequestDate >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(PurchaseRequest.RequestDate <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    requests = query.order_by(PurchaseRequest.RequestDate.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('purchase/request_list.html', requests=requests)

@purchase_bp.route('/request/new', methods=['GET', 'POST'])
@login_required
def new_request():
    """新增請購單"""
    if request.method == 'POST':
        request_date = datetime.strptime(request.form.get('request_date'), '%Y-%m-%d').date()
        department = request.form.get('department')
        purpose = request.form.get('purpose')
        
        # 建立請購單
        purchase_request = PurchaseRequest(
            RequestDate=request_date,
            Department=department,
            RequestBy=current_user.username,
            Purpose=purpose,
            Status='draft'
        )
        
        db.session.add(purchase_request)
        db.session.commit()
        
        flash('請購單建立成功', 'success')
        return redirect(url_for('purchase.request_list'))
    
    return render_template('purchase/new_request.html')

@purchase_bp.route('/request/edit/<int:request_id>', methods=['GET', 'POST'])
@login_required
def edit_request(request_id):
    """編輯請購單"""
    purchase_request = PurchaseRequest.query.get_or_404(request_id)
    
    if request.method == 'POST':
        purchase_request.RequestDate = datetime.strptime(request.form.get('request_date'), '%Y-%m-%d').date()
        purchase_request.Department = request.form.get('department')
        purchase_request.Purpose = request.form.get('purpose')
        purchase_request.UpdatedAt = datetime.utcnow()
        
        db.session.commit()
        flash('請購單更新成功', 'success')
        return redirect(url_for('purchase.request_list'))
    
    return render_template('purchase/edit_request.html', request=purchase_request)

@purchase_bp.route('/request/approve/<int:request_id>')
@login_required
def approve_request(request_id):
    """核准請購單"""
    purchase_request = PurchaseRequest.query.get_or_404(request_id)
    
    if purchase_request.Status != 'submitted':
        flash('只能核准已送審的請購單', 'error')
        return redirect(url_for('purchase.request_list'))
    
    purchase_request.Status = 'approved'
    purchase_request.UpdatedAt = datetime.utcnow()
    
    db.session.commit()
    flash('請購單核准成功', 'success')
    return redirect(url_for('purchase.request_list'))

# ================================
# 採購單管理
# ================================

@purchase_bp.route('/order')
@login_required
def order_list():
    """採購單列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    status = request.args.get('status')
    supplier_id = request.args.get('supplier_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = PurchaseOrder.query
    
    if status:
        query = query.filter(PurchaseOrder.Status == status)
    
    if supplier_id:
        query = query.filter(PurchaseOrder.SupplierID == supplier_id)
    
    if start_date:
        query = query.filter(PurchaseOrder.PODate >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(PurchaseOrder.PODate <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    orders = query.order_by(PurchaseOrder.PODate.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('purchase/order_list.html', orders=orders)

@purchase_bp.route('/order/new', methods=['GET', 'POST'])
@login_required
def new_order():
    """新增採購單"""
    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id')
        request_id = request.form.get('request_id')
        po_date = datetime.strptime(request.form.get('po_date'), '%Y-%m-%d').date()
        total_amount = Decimal(request.form.get('total_amount', '0'))
        
        # 建立採購單
        purchase_order = PurchaseOrder(
            SupplierID=supplier_id,
            RequestID=request_id,
            PODate=po_date,
            TotalAmount=total_amount,
            Status='pending'
        )
        
        db.session.add(purchase_order)
        db.session.commit()
        
        flash('採購單建立成功', 'success')
        return redirect(url_for('purchase.order_list'))
    
    # GET 請求，顯示表單
    suppliers = Suppliers.query.filter_by(IsActive=True).all()
    approved_requests = PurchaseRequest.query.filter_by(Status='approved').all()
    
    return render_template('purchase/new_order.html', suppliers=suppliers, approved_requests=approved_requests)

@purchase_bp.route('/order/edit/<int:order_id>', methods=['GET', 'POST'])
@login_required
def edit_order(order_id):
    """編輯採購單"""
    purchase_order = PurchaseOrder.query.get_or_404(order_id)
    
    if request.method == 'POST':
        purchase_order.SupplierID = request.form.get('supplier_id')
        purchase_order.RequestID = request.form.get('request_id')
        purchase_order.PODate = datetime.strptime(request.form.get('po_date'), '%Y-%m-%d').date()
        purchase_order.TotalAmount = Decimal(request.form.get('total_amount', '0'))
        purchase_order.UpdatedAt = datetime.utcnow()
        
        db.session.commit()
        flash('採購單更新成功', 'success')
        return redirect(url_for('purchase.order_list'))
    
    suppliers = Suppliers.query.filter_by(IsActive=True).all()
    approved_requests = PurchaseRequest.query.filter_by(Status='approved').all()
    
    return render_template('purchase/edit_order.html', order=purchase_order, suppliers=suppliers, approved_requests=approved_requests)

@purchase_bp.route('/order/approve/<int:order_id>')
@login_required
def approve_order(order_id):
    """核准採購單"""
    purchase_order = PurchaseOrder.query.get_or_404(order_id)
    
    if purchase_order.Status != 'pending':
        flash('只能核准待審的採購單', 'error')
        return redirect(url_for('purchase.order_list'))
    
    purchase_order.Status = 'approved'
    purchase_order.ApprovedBy = current_user.username
    purchase_order.UpdatedAt = datetime.utcnow()
    
    db.session.commit()
    flash('採購單核准成功', 'success')
    return redirect(url_for('purchase.order_list'))

# ================================
# 廠商管理
# ================================

@purchase_bp.route('/suppliers')
@login_required
def suppliers():
    """廠商列表"""
    suppliers = Suppliers.query.filter_by(IsActive=True).order_by(Suppliers.SupplierName).all()
    return render_template('purchase/suppliers.html', suppliers=suppliers)

@purchase_bp.route('/suppliers/new', methods=['GET', 'POST'])
@login_required
def new_supplier():
    """新增廠商"""
    if request.method == 'POST':
        supplier_name = request.form.get('supplier_name')
        tax_id = request.form.get('tax_id')
        contact = request.form.get('contact')
        phone = request.form.get('phone')
        bank_account = request.form.get('bank_account')
        address = request.form.get('address')
        
        # 建立廠商
        supplier = Suppliers(
            SupplierName=supplier_name,
            TaxID=tax_id,
            Contact=contact,
            Phone=phone,
            BankAccount=bank_account,
            Address=address
        )
        
        db.session.add(supplier)
        db.session.commit()
        
        flash('廠商新增成功', 'success')
        return redirect(url_for('purchase.suppliers'))
    
    return render_template('purchase/new_supplier.html')

@purchase_bp.route('/suppliers/edit/<int:supplier_id>', methods=['GET', 'POST'])
@login_required
def edit_supplier(supplier_id):
    """編輯廠商"""
    supplier = Suppliers.query.get_or_404(supplier_id)
    
    if request.method == 'POST':
        supplier.SupplierName = request.form.get('supplier_name')
        supplier.TaxID = request.form.get('tax_id')
        supplier.Contact = request.form.get('contact')
        supplier.Phone = request.form.get('phone')
        supplier.BankAccount = request.form.get('bank_account')
        supplier.Address = request.form.get('address')
        
        db.session.commit()
        flash('廠商更新成功', 'success')
        return redirect(url_for('purchase.suppliers'))
    
    return render_template('purchase/edit_supplier.html', supplier=supplier)

@purchase_bp.route('/suppliers/deactivate/<int:supplier_id>')
@login_required
def deactivate_supplier(supplier_id):
    """停用廠商"""
    supplier = Suppliers.query.get_or_404(supplier_id)
    supplier.IsActive = False
    
    db.session.commit()
    flash('廠商已停用', 'success')
    return redirect(url_for('purchase.suppliers'))
