-- 企業財務會計系統 - 資料庫初始化腳本
-- 建立資料庫和基本資料表

-- 建立資料庫（如果不存在）
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'Finance')
BEGIN
    CREATE DATABASE Finance;
END
GO

USE Finance;
GO

-- 建立用戶表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='users' AND xtype='U')
BEGIN
    CREATE TABLE users (
        id INT IDENTITY(1,1) PRIMARY KEY,
        username NVARCHAR(80) UNIQUE NOT NULL,
        email NVARCHAR(120) UNIQUE NOT NULL,
        password_hash NVARCHAR(120) NOT NULL,
        role NVARCHAR(20) DEFAULT 'user',
        department NVARCHAR(50),
        is_active BIT DEFAULT 1,
        created_at DATETIME DEFAULT GETDATE(),
        last_login DATETIME
    );
END
GO

-- ================================
-- FI 財務會計模組
-- ================================

-- 會計科目表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='accounts' AND xtype='U')
BEGIN
    CREATE TABLE accounts (
        AccountID INT PRIMARY KEY,
        AccountName NVARCHAR(100) NOT NULL,
        AccountType NVARCHAR(20) NOT NULL,
        ParentAccountID INT,
        IsActive BIT DEFAULT 1,
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE(),
        FOREIGN KEY (ParentAccountID) REFERENCES accounts(AccountID)
    );
END
GO

-- 傳票主檔
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='journal_entries' AND xtype='U')
BEGIN
    CREATE TABLE journal_entries (
        JournalID INT IDENTITY(1,1) PRIMARY KEY,
        JournalDate DATE NOT NULL,
        Description NVARCHAR(200),
        CreatedBy NVARCHAR(50) NOT NULL,
        ApprovedBy NVARCHAR(50),
        Status NVARCHAR(20) DEFAULT 'draft',
        TotalDebit DECIMAL(18,2) DEFAULT 0,
        TotalCredit DECIMAL(18,2) DEFAULT 0,
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- 傳票明細
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='journal_details' AND xtype='U')
BEGIN
    CREATE TABLE journal_details (
        DetailID INT IDENTITY(1,1) PRIMARY KEY,
        JournalID INT NOT NULL,
        AccountID INT NOT NULL,
        Debit DECIMAL(18,2) DEFAULT 0,
        Credit DECIMAL(18,2) DEFAULT 0,
        ProjectID INT,
        Description NVARCHAR(200),
        CreatedAt DATETIME DEFAULT GETDATE(),
        FOREIGN KEY (JournalID) REFERENCES journal_entries(JournalID),
        FOREIGN KEY (AccountID) REFERENCES accounts(AccountID)
    );
END
GO

-- 報表結構表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='report_structure' AND xtype='U')
BEGIN
    CREATE TABLE report_structure (
        ReportID INT IDENTITY(1,1) PRIMARY KEY,
        ReportName NVARCHAR(100) NOT NULL,
        ReportType NVARCHAR(50) NOT NULL,
        RowID INT NOT NULL,
        RowTitle NVARCHAR(100) NOT NULL,
        FormulaType NVARCHAR(20) DEFAULT 'SUM',
        OrderNo INT NOT NULL,
        Level INT DEFAULT 0,
        IsActive BIT DEFAULT 1
    );
END
GO

-- 報表公式對應表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='report_mapping' AND xtype='U')
BEGIN
    CREATE TABLE report_mapping (
        MappingID INT IDENTITY(1,1) PRIMARY KEY,
        ReportID INT NOT NULL,
        RowID INT NOT NULL,
        AccountID INT,
        Side NVARCHAR(5) NOT NULL,
        Multiplier DECIMAL(5,2) DEFAULT 1,
        FormulaExpression NVARCHAR(MAX),
        FOREIGN KEY (ReportID) REFERENCES report_structure(ReportID),
        FOREIGN KEY (AccountID) REFERENCES accounts(AccountID)
    );
END
GO

-- 月結狀態表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='lock_table' AND xtype='U')
BEGIN
    CREATE TABLE lock_table (
        LockID INT IDENTITY(1,1) PRIMARY KEY,
        YearMonth NVARCHAR(7) NOT NULL,
        Status NVARCHAR(20) DEFAULT 'open',
        LockedBy NVARCHAR(50),
        LockedAt DATETIME,
        CreatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- ================================
-- PO 採購管理模組
-- ================================

-- 廠商資料表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='suppliers' AND xtype='U')
BEGIN
    CREATE TABLE suppliers (
        SupplierID INT IDENTITY(1,1) PRIMARY KEY,
        SupplierName NVARCHAR(100) NOT NULL,
        TaxID NVARCHAR(20),
        Contact NVARCHAR(50),
        Phone NVARCHAR(30),
        BankAccount NVARCHAR(50),
        Address NVARCHAR(200),
        IsActive BIT DEFAULT 1,
        CreatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- 請購單表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='purchase_request' AND xtype='U')
BEGIN
    CREATE TABLE purchase_request (
        RequestID INT IDENTITY(1,1) PRIMARY KEY,
        RequestDate DATE NOT NULL,
        Department NVARCHAR(50) NOT NULL,
        RequestBy NVARCHAR(50) NOT NULL,
        Purpose NVARCHAR(200),
        Status NVARCHAR(20) DEFAULT 'draft',
        TotalAmount DECIMAL(18,2) DEFAULT 0,
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- 採購單表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='purchase_order' AND xtype='U')
BEGIN
    CREATE TABLE purchase_order (
        POID INT IDENTITY(1,1) PRIMARY KEY,
        SupplierID INT NOT NULL,
        RequestID INT,
        PODate DATE NOT NULL,
        TotalAmount DECIMAL(18,2) DEFAULT 0,
        ApprovedBy NVARCHAR(50),
        Status NVARCHAR(20) DEFAULT 'pending',
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE(),
        FOREIGN KEY (SupplierID) REFERENCES suppliers(SupplierID),
        FOREIGN KEY (RequestID) REFERENCES purchase_request(RequestID)
    );
END
GO

-- ================================
-- PM 專案管理模組
-- ================================

-- 專案主檔
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='projects' AND xtype='U')
BEGIN
    CREATE TABLE projects (
        ProjectID INT IDENTITY(1,1) PRIMARY KEY,
        ProjectName NVARCHAR(100) NOT NULL,
        ClientName NVARCHAR(100),
        Budget DECIMAL(18,2),
        StartDate DATE,
        EndDate DATE,
        Manager NVARCHAR(50),
        Status NVARCHAR(20) DEFAULT 'active',
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- 專案成本表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='project_costs' AND xtype='U')
BEGIN
    CREATE TABLE project_costs (
        CostID INT IDENTITY(1,1) PRIMARY KEY,
        ProjectID INT NOT NULL,
        CostType NVARCHAR(50) NOT NULL,
        Amount DECIMAL(18,2) NOT NULL,
        SourceType NVARCHAR(30),
        SourceID INT,
        Description NVARCHAR(200),
        CostDate DATE NOT NULL,
        CreatedAt DATETIME DEFAULT GETDATE(),
        FOREIGN KEY (ProjectID) REFERENCES projects(ProjectID)
    );
END
GO

-- ================================
-- INV 倉儲模組
-- ================================

-- 庫存項目表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='inventory' AND xtype='U')
BEGIN
    CREATE TABLE inventory (
        ItemID INT IDENTITY(1,1) PRIMARY KEY,
        ItemName NVARCHAR(100) NOT NULL,
        Unit NVARCHAR(10),
        Quantity DECIMAL(18,2) DEFAULT 0,
        Location NVARCHAR(50),
        ReorderLevel DECIMAL(18,2) DEFAULT 0,
        UnitPrice DECIMAL(10,2),
        Category NVARCHAR(50),
        IsActive BIT DEFAULT 1,
        CreatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- 庫存異動表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='stock_movement' AND xtype='U')
BEGIN
    CREATE TABLE stock_movement (
        MovementID INT IDENTITY(1,1) PRIMARY KEY,
        ItemID INT NOT NULL,
        Type NVARCHAR(10) NOT NULL,
        Quantity DECIMAL(18,2) NOT NULL,
        Date DATE NOT NULL,
        ProjectID INT,
        ReferenceNo NVARCHAR(50),
        UnitPrice DECIMAL(10,2),
        TotalAmount DECIMAL(18,2),
        CreatedBy NVARCHAR(50),
        CreatedAt DATETIME DEFAULT GETDATE(),
        FOREIGN KEY (ItemID) REFERENCES inventory(ItemID),
        FOREIGN KEY (ProjectID) REFERENCES projects(ProjectID)
    );
END
GO

-- ================================
-- HR 人事薪資模組
-- ================================

-- 員工資料表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='employees' AND xtype='U')
BEGIN
    CREATE TABLE employees (
        EmployeeID INT IDENTITY(1,1) PRIMARY KEY,
        FullName NVARCHAR(100) NOT NULL,
        Department NVARCHAR(50),
        Position NVARCHAR(50),
        HireDate DATE,
        Salary DECIMAL(18,2),
        Status NVARCHAR(20) DEFAULT 'active',
        Email NVARCHAR(120),
        Phone NVARCHAR(30),
        CreatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- 出勤記錄表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='attendance' AND xtype='U')
BEGIN
    CREATE TABLE attendance (
        RecordID INT IDENTITY(1,1) PRIMARY KEY,
        EmployeeID INT NOT NULL,
        Date DATE NOT NULL,
        CheckIn TIME,
        CheckOut TIME,
        WorkHours DECIMAL(5,2),
        OvertimeHours DECIMAL(5,2) DEFAULT 0,
        CreatedAt DATETIME DEFAULT GETDATE(),
        FOREIGN KEY (EmployeeID) REFERENCES employees(EmployeeID)
    );
END
GO

-- 薪資發放表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='payroll' AND xtype='U')
BEGIN
    CREATE TABLE payroll (
        PayrollID INT IDENTITY(1,1) PRIMARY KEY,
        EmployeeID INT NOT NULL,
        Month NVARCHAR(7) NOT NULL,
        BaseSalary DECIMAL(18,2),
        Overtime DECIMAL(18,2) DEFAULT 0,
        Deductions DECIMAL(18,2) DEFAULT 0,
        TotalPay DECIMAL(18,2),
        ApprovedBy NVARCHAR(50),
        Status NVARCHAR(20) DEFAULT 'pending',
        PaidDate DATE,
        CreatedAt DATETIME DEFAULT GETDATE(),
        FOREIGN KEY (EmployeeID) REFERENCES employees(EmployeeID)
    );
END
GO

-- ================================
-- AUD 稽核與內控模組
-- ================================

-- 異常追蹤表
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='audit_issues' AND xtype='U')
BEGIN
    CREATE TABLE audit_issues (
        IssueID INT IDENTITY(1,1) PRIMARY KEY,
        Module NVARCHAR(50) NOT NULL,
        Description NVARCHAR(200) NOT NULL,
        ReportedBy NVARCHAR(50) NOT NULL,
        ReportDate DATE NOT NULL,
        Severity NVARCHAR(20) NOT NULL,
        Status NVARCHAR(20) DEFAULT 'open',
        VerifiedBy NVARCHAR(50),
        ClosedDate DATE,
        Resolution NVARCHAR(MAX),
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE()
    );
END
GO

-- ================================
-- 建立索引
-- ================================

-- 會計科目索引
CREATE NONCLUSTERED INDEX IX_accounts_type ON accounts(AccountType);
CREATE NONCLUSTERED INDEX IX_accounts_parent ON accounts(ParentAccountID);

-- 傳票索引
CREATE NONCLUSTERED INDEX IX_journal_entries_date ON journal_entries(JournalDate);
CREATE NONCLUSTERED INDEX IX_journal_entries_status ON journal_entries(Status);
CREATE NONCLUSTERED INDEX IX_journal_details_account ON journal_details(AccountID);
CREATE NONCLUSTERED INDEX IX_journal_details_project ON journal_details(ProjectID);

-- 採購索引
CREATE NONCLUSTERED INDEX IX_purchase_request_date ON purchase_request(RequestDate);
CREATE NONCLUSTERED INDEX IX_purchase_request_status ON purchase_request(Status);
CREATE NONCLUSTERED INDEX IX_purchase_order_date ON purchase_order(PODate);
CREATE NONCLUSTERED INDEX IX_purchase_order_status ON purchase_order(Status);

-- 專案索引
CREATE NONCLUSTERED INDEX IX_projects_status ON projects(Status);
CREATE NONCLUSTERED INDEX IX_projects_manager ON projects(Manager);
CREATE NONCLUSTERED INDEX IX_project_costs_date ON project_costs(CostDate);

-- 庫存索引
CREATE NONCLUSTERED INDEX IX_inventory_category ON inventory(Category);
CREATE NONCLUSTERED INDEX IX_inventory_location ON inventory(Location);
CREATE NONCLUSTERED INDEX IX_stock_movement_date ON stock_movement(Date);
CREATE NONCLUSTERED INDEX IX_stock_movement_type ON stock_movement(Type);

-- 人事索引
CREATE NONCLUSTERED INDEX IX_employees_department ON employees(Department);
CREATE NONCLUSTERED INDEX IX_employees_status ON employees(Status);
CREATE NONCLUSTERED INDEX IX_attendance_date ON attendance(Date);
CREATE NONCLUSTERED INDEX IX_payroll_month ON payroll(Month);

-- 稽核索引
CREATE NONCLUSTERED INDEX IX_audit_issues_module ON audit_issues(Module);
CREATE NONCLUSTERED INDEX IX_audit_issues_status ON audit_issues(Status);
CREATE NONCLUSTERED INDEX IX_audit_issues_severity ON audit_issues(Severity);

PRINT '資料庫初始化完成！';
GO
