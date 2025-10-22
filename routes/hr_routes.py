from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date, time
from decimal import Decimal
from app import db
from models import *

hr_bp = Blueprint('hr', __name__)

# ================================
# 員工管理
# ================================

@hr_bp.route('/employees')
@login_required
def employee_list():
    """員工列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    department = request.args.get('department')
    status = request.args.get('status')
    search = request.args.get('search')
    
    query = Employees.query
    
    if department:
        query = query.filter(Employees.Department == department)
    
    if status:
        query = query.filter(Employees.Status == status)
    
    if search:
        query = query.filter(Employees.FullName.contains(search))
    
    employees = query.order_by(Employees.FullName).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('hr/employee_list.html', employees=employees)

@hr_bp.route('/employees/new', methods=['GET', 'POST'])
@login_required
def new_employee():
    """新增員工"""
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        department = request.form.get('department')
        position = request.form.get('position')
        hire_date = datetime.strptime(request.form.get('hire_date'), '%Y-%m-%d').date() if request.form.get('hire_date') else None
        salary = Decimal(request.form.get('salary', '0'))
        email = request.form.get('email')
        phone = request.form.get('phone')
        status = request.form.get('status', 'active')
        
        # 建立員工
        employee = Employees(
            FullName=full_name,
            Department=department,
            Position=position,
            HireDate=hire_date,
            Salary=salary,
            Email=email,
            Phone=phone,
            Status=status
        )
        
        db.session.add(employee)
        db.session.commit()
        
        flash('員工新增成功', 'success')
        return redirect(url_for('hr.employee_list'))
    
    return render_template('hr/new_employee.html')

@hr_bp.route('/employees/edit/<int:employee_id>', methods=['GET', 'POST'])
@login_required
def edit_employee(employee_id):
    """編輯員工"""
    employee = Employees.query.get_or_404(employee_id)
    
    if request.method == 'POST':
        employee.FullName = request.form.get('full_name')
        employee.Department = request.form.get('department')
        employee.Position = request.form.get('position')
        employee.HireDate = datetime.strptime(request.form.get('hire_date'), '%Y-%m-%d').date() if request.form.get('hire_date') else None
        employee.Salary = Decimal(request.form.get('salary', '0'))
        employee.Email = request.form.get('email')
        employee.Phone = request.form.get('phone')
        employee.Status = request.form.get('status')
        
        db.session.commit()
        flash('員工更新成功', 'success')
        return redirect(url_for('hr.employee_list'))
    
    return render_template('hr/edit_employee.html', employee=employee)

@hr_bp.route('/employees/deactivate/<int:employee_id>')
@login_required
def deactivate_employee(employee_id):
    """停用員工"""
    employee = Employees.query.get_or_404(employee_id)
    employee.Status = 'inactive'
    
    db.session.commit()
    flash('員工已停用', 'success')
    return redirect(url_for('hr.employee_list'))

# ================================
# 出勤管理
# ================================

@hr_bp.route('/attendance')
@login_required
def attendance_list():
    """出勤記錄列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    employee_id = request.args.get('employee_id')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    department = request.args.get('department')
    
    query = Attendance.query
    
    if employee_id:
        query = query.filter(Attendance.EmployeeID == employee_id)
    
    if start_date:
        query = query.filter(Attendance.Date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    
    if end_date:
        query = query.filter(Attendance.Date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    if department:
        query = query.join(Employees).filter(Employees.Department == department)
    
    attendance_records = query.order_by(Attendance.Date.desc(), Attendance.EmployeeID).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('hr/attendance_list.html', attendance_records=attendance_records)

@hr_bp.route('/attendance/new', methods=['GET', 'POST'])
@login_required
def new_attendance():
    """新增出勤記錄"""
    if request.method == 'POST':
        employee_id = request.form.get('employee_id')
        attendance_date = datetime.strptime(request.form.get('attendance_date'), '%Y-%m-%d').date()
        check_in = datetime.strptime(request.form.get('check_in'), '%H:%M').time() if request.form.get('check_in') else None
        check_out = datetime.strptime(request.form.get('check_out'), '%H:%M').time() if request.form.get('check_out') else None
        overtime_hours = Decimal(request.form.get('overtime_hours', '0'))
        
        # 計算工時
        work_hours = 0
        if check_in and check_out:
            # 計算工作時間
            check_in_datetime = datetime.combine(attendance_date, check_in)
            check_out_datetime = datetime.combine(attendance_date, check_out)
            work_hours = (check_out_datetime - check_in_datetime).total_seconds() / 3600
        
        # 建立出勤記錄
        attendance = Attendance(
            EmployeeID=employee_id,
            Date=attendance_date,
            CheckIn=check_in,
            CheckOut=check_out,
            WorkHours=work_hours,
            OvertimeHours=overtime_hours
        )
        
        db.session.add(attendance)
        db.session.commit()
        
        flash('出勤記錄新增成功', 'success')
        return redirect(url_for('hr.attendance_list'))
    
    # GET 請求，顯示表單
    employees = Employees.query.filter_by(Status='active').order_by(Employees.FullName).all()
    return render_template('hr/new_attendance.html', employees=employees)

@hr_bp.route('/attendance/edit/<int:record_id>', methods=['GET', 'POST'])
@login_required
def edit_attendance(record_id):
    """編輯出勤記錄"""
    attendance = Attendance.query.get_or_404(record_id)
    
    if request.method == 'POST':
        attendance.EmployeeID = request.form.get('employee_id')
        attendance.Date = datetime.strptime(request.form.get('attendance_date'), '%Y-%m-%d').date()
        attendance.CheckIn = datetime.strptime(request.form.get('check_in'), '%H:%M').time() if request.form.get('check_in') else None
        attendance.CheckOut = datetime.strptime(request.form.get('check_out'), '%H:%M').time() if request.form.get('check_out') else None
        attendance.OvertimeHours = Decimal(request.form.get('overtime_hours', '0'))
        
        # 重新計算工時
        if attendance.CheckIn and attendance.CheckOut:
            check_in_datetime = datetime.combine(attendance.Date, attendance.CheckIn)
            check_out_datetime = datetime.combine(attendance.Date, attendance.CheckOut)
            attendance.WorkHours = (check_out_datetime - check_in_datetime).total_seconds() / 3600
        
        db.session.commit()
        flash('出勤記錄更新成功', 'success')
        return redirect(url_for('hr.attendance_list'))
    
    employees = Employees.query.filter_by(Status='active').order_by(Employees.FullName).all()
    return render_template('hr/edit_attendance.html', attendance=attendance, employees=employees)

# ================================
# 薪資管理
# ================================

@hr_bp.route('/payroll')
@login_required
def payroll_list():
    """薪資列表"""
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # 查詢條件
    employee_id = request.args.get('employee_id')
    month = request.args.get('month')
    status = request.args.get('status')
    department = request.args.get('department')
    
    query = Payroll.query
    
    if employee_id:
        query = query.filter(Payroll.EmployeeID == employee_id)
    
    if month:
        query = query.filter(Payroll.Month == month)
    
    if status:
        query = query.filter(Payroll.Status == status)
    
    if department:
        query = query.join(Employees).filter(Employees.Department == department)
    
    payroll_records = query.order_by(Payroll.Month.desc(), Payroll.EmployeeID).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('hr/payroll_list.html', payroll_records=payroll_records)

@hr_bp.route('/payroll/new', methods=['GET', 'POST'])
@login_required
def new_payroll():
    """新增薪資記錄"""
    if request.method == 'POST':
        employee_id = request.form.get('employee_id')
        month = request.form.get('month')
        base_salary = Decimal(request.form.get('base_salary', '0'))
        overtime = Decimal(request.form.get('overtime', '0'))
        deductions = Decimal(request.form.get('deductions', '0'))
        total_pay = base_salary + overtime - deductions
        status = request.form.get('status', 'pending')
        
        # 建立薪資記錄
        payroll = Payroll(
            EmployeeID=employee_id,
            Month=month,
            BaseSalary=base_salary,
            Overtime=overtime,
            Deductions=deductions,
            TotalPay=total_pay,
            Status=status
        )
        
        db.session.add(payroll)
        db.session.commit()
        
        flash('薪資記錄新增成功', 'success')
        return redirect(url_for('hr.payroll_list'))
    
    # GET 請求，顯示表單
    employees = Employees.query.filter_by(Status='active').order_by(Employees.FullName).all()
    return render_template('hr/new_payroll.html', employees=employees)

@hr_bp.route('/payroll/edit/<int:payroll_id>', methods=['GET', 'POST'])
@login_required
def edit_payroll(payroll_id):
    """編輯薪資記錄"""
    payroll = Payroll.query.get_or_404(payroll_id)
    
    if request.method == 'POST':
        payroll.EmployeeID = request.form.get('employee_id')
        payroll.Month = request.form.get('month')
        payroll.BaseSalary = Decimal(request.form.get('base_salary', '0'))
        payroll.Overtime = Decimal(request.form.get('overtime', '0'))
        payroll.Deductions = Decimal(request.form.get('deductions', '0'))
        payroll.TotalPay = payroll.BaseSalary + payroll.Overtime - payroll.Deductions
        payroll.Status = request.form.get('status')
        
        db.session.commit()
        flash('薪資記錄更新成功', 'success')
        return redirect(url_for('hr.payroll_list'))
    
    employees = Employees.query.filter_by(Status='active').order_by(Employees.FullName).all()
    return render_template('hr/edit_payroll.html', payroll=payroll, employees=employees)

@hr_bp.route('/payroll/approve/<int:payroll_id>')
@login_required
def approve_payroll(payroll_id):
    """核准薪資"""
    payroll = Payroll.query.get_or_404(payroll_id)
    
    if payroll.Status != 'pending':
        flash('只能核准待審的薪資記錄', 'error')
        return redirect(url_for('hr.payroll_list'))
    
    payroll.Status = 'approved'
    payroll.ApprovedBy = current_user.username
    
    db.session.commit()
    flash('薪資核准成功', 'success')
    return redirect(url_for('hr.payroll_list'))

@hr_bp.route('/payroll/pay/<int:payroll_id>')
@login_required
def pay_payroll(payroll_id):
    """發放薪資"""
    payroll = Payroll.query.get_or_404(payroll_id)
    
    if payroll.Status != 'approved':
        flash('只能發放已核准的薪資記錄', 'error')
        return redirect(url_for('hr.payroll_list'))
    
    payroll.Status = 'paid'
    payroll.PaidDate = date.today()
    
    db.session.commit()
    flash('薪資發放成功', 'success')
    return redirect(url_for('hr.payroll_list'))

# ================================
# 薪資報表
# ================================

@hr_bp.route('/reports')
@login_required
def hr_reports():
    """HR報表主頁"""
    return render_template('hr/hr_reports.html')

@hr_bp.route('/reports/payroll-summary')
@login_required
def payroll_summary():
    """薪資彙總表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 獲取該月份的薪資記錄
    payroll_records = Payroll.query.filter_by(Month=year_month).all()
    
    # 計算各部門薪資統計
    department_stats = {}
    total_payroll = 0
    
    for record in payroll_records:
        employee = Employees.query.get(record.EmployeeID)
        department = employee.Department if employee else '未知部門'
        
        if department not in department_stats:
            department_stats[department] = {
                'employee_count': 0,
                'total_base_salary': 0,
                'total_overtime': 0,
                'total_deductions': 0,
                'total_pay': 0
            }
        
        department_stats[department]['employee_count'] += 1
        department_stats[department]['total_base_salary'] += record.BaseSalary or 0
        department_stats[department]['total_overtime'] += record.Overtime or 0
        department_stats[department]['total_deductions'] += record.Deductions or 0
        department_stats[department]['total_pay'] += record.TotalPay or 0
        
        total_payroll += record.TotalPay or 0
    
    return render_template('hr/payroll_summary.html', 
                         department_stats=department_stats, 
                         total_payroll=total_payroll,
                         year_month=year_month)

@hr_bp.route('/reports/attendance-summary')
@login_required
def attendance_summary():
    """出勤彙總表"""
    year_month = request.args.get('year_month', datetime.now().strftime('%Y-%m'))
    
    # 計算該月份的出勤統計
    year, month = year_month.split('-')
    start_date = date(int(year), int(month), 1)
    if month == '12':
        end_date = date(int(year) + 1, 1, 1)
    else:
        end_date = date(int(year), int(month) + 1, 1)
    
    # 獲取該期間的出勤記錄
    attendance_records = Attendance.query.filter(
        Attendance.Date >= start_date,
        Attendance.Date < end_date
    ).all()
    
    # 按員工統計出勤
    employee_stats = {}
    for record in attendance_records:
        employee_id = record.EmployeeID
        if employee_id not in employee_stats:
            employee = Employees.query.get(employee_id)
            employee_stats[employee_id] = {
                'employee': employee,
                'work_days': 0,
                'total_work_hours': 0,
                'total_overtime_hours': 0
            }
        
        employee_stats[employee_id]['work_days'] += 1
        employee_stats[employee_id]['total_work_hours'] += record.WorkHours or 0
        employee_stats[employee_id]['total_overtime_hours'] += record.OvertimeHours or 0
    
    return render_template('hr/attendance_summary.html', 
                         employee_stats=employee_stats, 
                         year_month=year_month)
