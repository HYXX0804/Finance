from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, date
from decimal import Decimal
from app import db

# 用戶模型
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='user')  # admin, manager, accountant, user
    department = db.Column(db.String(50))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

# ================================
# FI 財務會計模組
# ================================

class Accounts(db.Model):
    """會計科目主檔"""
    __tablename__ = 'accounts'
    AccountID = db.Column(db.Integer, primary_key=True)
    AccountName = db.Column(db.String(100), nullable=False)
    AccountType = db.Column(db.String(20), nullable=False)  # 資產、負債、收入、費用
    ParentAccountID = db.Column(db.Integer, db.ForeignKey('accounts.AccountID'))
    IsActive = db.Column(db.Boolean, default=True)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    UpdatedAt = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 關聯
    parent = db.relationship('Accounts', remote_side=[AccountID], backref='children')

class JournalEntries(db.Model):
    """傳票主檔"""
    __tablename__ = 'journal_entries'
    JournalID = db.Column(db.Integer, primary_key=True)
    JournalDate = db.Column(db.Date, nullable=False)
    Description = db.Column(db.String(200))
    CreatedBy = db.Column(db.String(50), nullable=False)
    ApprovedBy = db.Column(db.String(50))
    Status = db.Column(db.String(20), default='draft')  # draft, submitted, approved, posted
    TotalDebit = db.Column(db.Numeric(18, 2), default=0)
    TotalCredit = db.Column(db.Numeric(18, 2), default=0)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    UpdatedAt = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 關聯
    details = db.relationship('JournalDetails', backref='journal_entry', cascade='all, delete-orphan')

class JournalDetails(db.Model):
    """傳票明細"""
    __tablename__ = 'journal_details'
    DetailID = db.Column(db.Integer, primary_key=True)
    JournalID = db.Column(db.Integer, db.ForeignKey('journal_entries.JournalID'), nullable=False)
    AccountID = db.Column(db.Integer, db.ForeignKey('accounts.AccountID'), nullable=False)
    Debit = db.Column(db.Numeric(18, 2), default=0)
    Credit = db.Column(db.Numeric(18, 2), default=0)
    ProjectID = db.Column(db.Integer, db.ForeignKey('projects.ProjectID'))
    Description = db.Column(db.String(200))
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    account = db.relationship('Accounts', backref='journal_details')

# 報表結構表
class ReportStructure(db.Model):
    """報表結構定義"""
    __tablename__ = 'report_structure'
    ReportID = db.Column(db.Integer, primary_key=True)
    ReportName = db.Column(db.String(100), nullable=False)
    ReportType = db.Column(db.String(50), nullable=False)  # balance_sheet, income_statement, cash_flow
    RowID = db.Column(db.Integer, nullable=False)
    RowTitle = db.Column(db.String(100), nullable=False)
    FormulaType = db.Column(db.String(20), default='SUM')  # SUM, SUBTOTAL, GROUP
    OrderNo = db.Column(db.Integer, nullable=False)
    Level = db.Column(db.Integer, default=0)  # 階層深度
    IsActive = db.Column(db.Boolean, default=True)
    
    # 關聯
    mappings = db.relationship('ReportMapping', backref='report_structure')

class ReportMapping(db.Model):
    """報表公式對應"""
    __tablename__ = 'report_mapping'
    MappingID = db.Column(db.Integer, primary_key=True)
    ReportID = db.Column(db.Integer, db.ForeignKey('report_structure.ReportID'), nullable=False)
    RowID = db.Column(db.Integer, nullable=False)
    AccountID = db.Column(db.Integer, db.ForeignKey('accounts.AccountID'))
    Side = db.Column(db.String(5), nullable=False)  # Debit, Credit
    Multiplier = db.Column(db.Numeric(5, 2), default=1)
    FormulaExpression = db.Column(db.Text)  # 自訂公式

# ================================
# PO 採購管理模組
# ================================

class Suppliers(db.Model):
    """廠商資料"""
    __tablename__ = 'suppliers'
    SupplierID = db.Column(db.Integer, primary_key=True)
    SupplierName = db.Column(db.String(100), nullable=False)
    TaxID = db.Column(db.String(20))
    Contact = db.Column(db.String(50))
    Phone = db.Column(db.String(30))
    BankAccount = db.Column(db.String(50))
    Address = db.Column(db.String(200))
    IsActive = db.Column(db.Boolean, default=True)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)

class PurchaseRequest(db.Model):
    """請購單"""
    __tablename__ = 'purchase_request'
    RequestID = db.Column(db.Integer, primary_key=True)
    RequestDate = db.Column(db.Date, nullable=False)
    Department = db.Column(db.String(50), nullable=False)
    RequestBy = db.Column(db.String(50), nullable=False)
    Purpose = db.Column(db.String(200))
    Status = db.Column(db.String(20), default='draft')  # draft, submitted, approved, rejected
    TotalAmount = db.Column(db.Numeric(18, 2), default=0)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    UpdatedAt = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class PurchaseOrder(db.Model):
    """採購單"""
    __tablename__ = 'purchase_order'
    POID = db.Column(db.Integer, primary_key=True)
    SupplierID = db.Column(db.Integer, db.ForeignKey('suppliers.SupplierID'), nullable=False)
    RequestID = db.Column(db.Integer, db.ForeignKey('purchase_request.RequestID'))
    PODate = db.Column(db.Date, nullable=False)
    TotalAmount = db.Column(db.Numeric(18, 2), default=0)
    ApprovedBy = db.Column(db.String(50))
    Status = db.Column(db.String(20), default='pending')  # pending, sent, received, completed
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    UpdatedAt = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 關聯
    supplier = db.relationship('Suppliers', backref='purchase_orders')
    request = db.relationship('PurchaseRequest', backref='purchase_orders')

# ================================
# PM 專案管理模組
# ================================

class Projects(db.Model):
    """專案主檔"""
    __tablename__ = 'projects'
    ProjectID = db.Column(db.Integer, primary_key=True)
    ProjectName = db.Column(db.String(100), nullable=False)
    ClientName = db.Column(db.String(100))
    Budget = db.Column(db.Numeric(18, 2))
    StartDate = db.Column(db.Date)
    EndDate = db.Column(db.Date)
    Manager = db.Column(db.String(50))
    Status = db.Column(db.String(20), default='active')  # active, completed, suspended
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    UpdatedAt = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ProjectCosts(db.Model):
    """專案成本"""
    __tablename__ = 'project_costs'
    CostID = db.Column(db.Integer, primary_key=True)
    ProjectID = db.Column(db.Integer, db.ForeignKey('projects.ProjectID'), nullable=False)
    CostType = db.Column(db.String(50), nullable=False)  # 人工、材料、外包
    Amount = db.Column(db.Numeric(18, 2), nullable=False)
    SourceType = db.Column(db.String(30))  # 採購、薪資、入帳
    SourceID = db.Column(db.Integer)
    Description = db.Column(db.String(200))
    CostDate = db.Column(db.Date, nullable=False)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    project = db.relationship('Projects', backref='costs')

# ================================
# INV 倉儲模組
# ================================

class Inventory(db.Model):
    """庫存項目"""
    __tablename__ = 'inventory'
    ItemID = db.Column(db.Integer, primary_key=True)
    ItemName = db.Column(db.String(100), nullable=False)
    Unit = db.Column(db.String(10))
    Quantity = db.Column(db.Numeric(18, 2), default=0)
    Location = db.Column(db.String(50))
    ReorderLevel = db.Column(db.Numeric(18, 2), default=0)
    UnitPrice = db.Column(db.Numeric(10, 2))
    Category = db.Column(db.String(50))
    IsActive = db.Column(db.Boolean, default=True)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)

class StockMovement(db.Model):
    """庫存異動"""
    __tablename__ = 'stock_movement'
    MovementID = db.Column(db.Integer, primary_key=True)
    ItemID = db.Column(db.Integer, db.ForeignKey('inventory.ItemID'), nullable=False)
    Type = db.Column(db.String(10), nullable=False)  # 入庫、出庫
    Quantity = db.Column(db.Numeric(18, 2), nullable=False)
    Date = db.Column(db.Date, nullable=False)
    ProjectID = db.Column(db.Integer, db.ForeignKey('projects.ProjectID'))
    ReferenceNo = db.Column(db.String(50))
    UnitPrice = db.Column(db.Numeric(10, 2))
    TotalAmount = db.Column(db.Numeric(18, 2))
    CreatedBy = db.Column(db.String(50))
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    item = db.relationship('Inventory', backref='movements')
    project = db.relationship('Projects', backref='stock_movements')

# ================================
# HR 人事薪資模組
# ================================

class Employees(db.Model):
    """員工資料"""
    __tablename__ = 'employees'
    EmployeeID = db.Column(db.Integer, primary_key=True)
    FullName = db.Column(db.String(100), nullable=False)
    Department = db.Column(db.String(50))
    Position = db.Column(db.String(50))
    HireDate = db.Column(db.Date)
    Salary = db.Column(db.Numeric(18, 2))
    Status = db.Column(db.String(20), default='active')  # active, inactive
    Email = db.Column(db.String(120))
    Phone = db.Column(db.String(30))
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)

class Attendance(db.Model):
    """出勤記錄"""
    __tablename__ = 'attendance'
    RecordID = db.Column(db.Integer, primary_key=True)
    EmployeeID = db.Column(db.Integer, db.ForeignKey('employees.EmployeeID'), nullable=False)
    Date = db.Column(db.Date, nullable=False)
    CheckIn = db.Column(db.Time)
    CheckOut = db.Column(db.Time)
    WorkHours = db.Column(db.Numeric(5, 2))
    OvertimeHours = db.Column(db.Numeric(5, 2), default=0)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    employee = db.relationship('Employees', backref='attendance_records')

class Payroll(db.Model):
    """薪資發放"""
    __tablename__ = 'payroll'
    PayrollID = db.Column(db.Integer, primary_key=True)
    EmployeeID = db.Column(db.Integer, db.ForeignKey('employees.EmployeeID'), nullable=False)
    Month = db.Column(db.String(7), nullable=False)  # YYYY-MM
    BaseSalary = db.Column(db.Numeric(18, 2))
    Overtime = db.Column(db.Numeric(18, 2), default=0)
    Deductions = db.Column(db.Numeric(18, 2), default=0)
    TotalPay = db.Column(db.Numeric(18, 2))
    ApprovedBy = db.Column(db.String(50))
    Status = db.Column(db.String(20), default='pending')  # pending, approved, paid
    PaidDate = db.Column(db.Date)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 關聯
    employee = db.relationship('Employees', backref='payroll_records')

# ================================
# AUD 稽核與內控模組
# ================================

class AuditIssues(db.Model):
    """異常追蹤"""
    __tablename__ = 'audit_issues'
    IssueID = db.Column(db.Integer, primary_key=True)
    Module = db.Column(db.String(50), nullable=False)
    Description = db.Column(db.String(200), nullable=False)
    ReportedBy = db.Column(db.String(50), nullable=False)
    ReportDate = db.Column(db.Date, nullable=False)
    Severity = db.Column(db.String(20), nullable=False)  # 重大、一般、輕微
    Status = db.Column(db.String(20), default='open')  # open, investigating, resolved, closed
    VerifiedBy = db.Column(db.String(50))
    ClosedDate = db.Column(db.Date)
    Resolution = db.Column(db.Text)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
    UpdatedAt = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# 月結狀態表
class LockTable(db.Model):
    """月結狀態表"""
    __tablename__ = 'lock_table'
    LockID = db.Column(db.Integer, primary_key=True)
    YearMonth = db.Column(db.String(7), nullable=False)  # YYYY-MM
    Status = db.Column(db.String(20), default='open')  # open, locked
    LockedBy = db.Column(db.String(50))
    LockedAt = db.Column(db.DateTime)
    CreatedAt = db.Column(db.DateTime, default=datetime.utcnow)
