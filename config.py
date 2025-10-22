import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """企業級財務會計系統配置"""
    
    # 基本配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'enterprise-finance-system-2024'
    
    # MSSQL 資料庫配置
    SQLALCHEMY_DATABASE_URI = 'mssql+pyodbc://HYX:0804@(localdb)\\MSSQLLocalDB/Finance?driver=ODBC+Driver+17+for+SQL+Server'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'connect_args': {'timeout': 20}
    }
    
    # 檔案上傳配置
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # 分頁配置
    POSTS_PER_PAGE = 20
    
    # 報表配置
    REPORT_TEMPLATES_FOLDER = 'templates/reports'
    
    # 系統配置
    SYSTEM_NAME = '企業財務會計系統'
    VERSION = '1.0.0'
    
    # 會計期間配置
    FISCAL_YEAR_START_MONTH = 1  # 會計年度起始月份
    
    # 稽核配置
    AUDIT_LOG_ENABLED = True
    AUDIT_RETENTION_DAYS = 365
    
    @staticmethod
    def init_app(app):
        pass

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
