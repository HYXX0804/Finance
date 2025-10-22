from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_migrate import Migrate
from datetime import datetime
import os
from config import config

# 初始化 Flask 應用程式
app = Flask(__name__)

# 載入配置
config_name = os.environ.get('FLASK_CONFIG') or 'default'
app.config.from_object(config[config_name])

# 初始化擴展
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# 初始化登入管理
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = '請先登入以存取此頁面'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))

# 導入模型
from models import *

# 導入路由
from routes.finance_routes import finance_bp
from routes.purchase_routes import purchase_bp
from routes.project_routes import project_bp
from routes.inventory_routes import inventory_bp
from routes.hr_routes import hr_bp
from routes.audit_routes import audit_bp
from routes.auth_routes import auth_bp

# 註冊藍圖
app.register_blueprint(finance_bp, url_prefix='/finance')
app.register_blueprint(purchase_bp, url_prefix='/purchase')
app.register_blueprint(project_bp, url_prefix='/project')
app.register_blueprint(inventory_bp, url_prefix='/inventory')
app.register_blueprint(hr_bp, url_prefix='/hr')
app.register_blueprint(audit_bp, url_prefix='/audit')
app.register_blueprint(auth_bp, url_prefix='/auth')

# 主頁路由
@app.route('/')
@login_required
def index():
    """企業財務會計系統主頁"""
    # 獲取系統統計資料
    stats = {
        'total_vouchers': JournalEntries.query.count(),
        'pending_vouchers': JournalEntries.query.filter_by(Status='submitted').count(),
        'total_projects': Projects.query.count(),
        'active_projects': Projects.query.filter_by(Status='active').count(),
        'total_suppliers': Suppliers.query.count(),
        'total_employees': Employees.query.count(),
        'pending_issues': AuditIssues.query.filter_by(Status='open').count()
    }
    
    return render_template('index.html', stats=stats)

# 錯誤處理
@app.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('errors/500.html'), 500

# 上下文處理器
@app.context_processor
def inject_user():
    """注入用戶資訊到模板"""
    return dict(current_user=current_user)

@app.context_processor
def inject_system_info():
    """注入系統資訊到模板"""
    return dict(
        system_name=app.config['SYSTEM_NAME'],
        version=app.config['VERSION']
    )

if __name__ == '__main__':
    with app.app_context():
        # 建立資料表
        db.create_all()
        
        # 初始化基本資料
        init_basic_data()
    
    app.run(debug=True, host='0.0.0.0', port=5000)

def init_basic_data():
    """初始化基本資料"""
    # 檢查是否已有管理員用戶
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        # 建立管理員用戶
        admin_user = User(
            username='admin',
            email='admin@finance.com',
            password_hash='admin123',  # 實際應用中應使用加密
            role='admin',
            department='管理部'
        )
        db.session.add(admin_user)
        db.session.commit()
        print("管理員用戶已建立: admin / admin123")
    
    # 初始化會計科目
    init_chart_of_accounts()
    
    # 初始化報表結構
    init_report_structure()

def init_chart_of_accounts():
    """初始化會計科目表"""
    if Accounts.query.count() == 0:
        # 資產類科目
        assets = [
            (1001, '現金及約當現金', '資產'),
            (1002, '銀行存款', '資產'),
            (1101, '應收帳款', '資產'),
            (1201, '存貨', '資產'),
            (1301, '預付費用', '資產'),
            (1401, '建築物', '資產'),
            (1402, '機器設備', '資產'),
            (1403, '累計折舊-建築物', '資產'),
            (1404, '累計折舊-機器設備', '資產')
        ]
        
        # 負債類科目
        liabilities = [
            (2001, '應付帳款', '負債'),
            (2002, '應付票據', '負債'),
            (2003, '應付薪資', '負債'),
            (2004, '預收收入', '負債'),
            (2005, '長期借款', '負債')
        ]
        
        # 權益類科目
        equity = [
            (3001, '股本', '權益'),
            (3002, '保留盈餘', '權益'),
            (3003, '本期損益', '權益')
        ]
        
        # 收入類科目
        revenue = [
            (4001, '營業收入', '收入'),
            (4002, '其他收入', '收入')
        ]
        
        # 費用類科目
        expenses = [
            (5001, '營業成本', '費用'),
            (5002, '薪資費用', '費用'),
            (5003, '租金費用', '費用'),
            (5004, '水電費用', '費用'),
            (5005, '折舊費用', '費用'),
            (5006, '其他費用', '費用')
        ]
        
        all_accounts = assets + liabilities + equity + revenue + expenses
        
        for account_id, account_name, account_type in all_accounts:
            account = Accounts(
                AccountID=account_id,
                AccountName=account_name,
                AccountType=account_type
            )
            db.session.add(account)
        
        db.session.commit()
        print("會計科目表已初始化")

def init_report_structure():
    """初始化報表結構"""
    if ReportStructure.query.count() == 0:
        # 資產負債表結構
        balance_sheet_structure = [
            (1, 1, '流動資產', 'GROUP', 1, 0),
            (1, 2, '現金及約當現金', 'SUM', 2, 1),
            (1, 3, '銀行存款', 'SUM', 3, 1),
            (1, 4, '應收帳款', 'SUM', 4, 1),
            (1, 5, '存貨', 'SUM', 5, 1),
            (1, 6, '預付費用', 'SUM', 6, 1),
            (1, 7, '流動資產合計', 'SUBTOTAL', 7, 0),
            (1, 8, '固定資產', 'GROUP', 8, 0),
            (1, 9, '建築物', 'SUM', 9, 1),
            (1, 10, '機器設備', 'SUM', 10, 1),
            (1, 11, '累計折舊-建築物', 'SUM', 11, 1),
            (1, 12, '累計折舊-機器設備', 'SUM', 12, 1),
            (1, 13, '固定資產合計', 'SUBTOTAL', 13, 0),
            (1, 14, '資產總計', 'SUBTOTAL', 14, 0)
        ]
        
        for report_id, row_id, row_title, formula_type, order_no, level in balance_sheet_structure:
            structure = ReportStructure(
                ReportID=report_id,
                ReportName='資產負債表',
                ReportType='balance_sheet',
                RowID=row_id,
                RowTitle=row_title,
                FormulaType=formula_type,
                OrderNo=order_no,
                Level=level
            )
            db.session.add(structure)
        
        db.session.commit()
        print("報表結構已初始化")
