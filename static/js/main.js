/**
 * 企業財務會計系統 - 主要JavaScript功能
 * 採用現代ES6+語法，支援所有主要功能
 */

// 全域變數
let currentUser = null;
let systemConfig = {};

// 初始化函數
document.addEventListener('DOMContentLoaded', function() {
    initializeSystem();
    bindGlobalEvents();
    initializeComponents();
});

/**
 * 初始化系統
 */
function initializeSystem() {
    // 設定全域配置
    systemConfig = {
        dateFormat: 'YYYY-MM-DD',
        currencySymbol: 'NT$',
        decimalPlaces: 2,
        maxFileSize: 10 * 1024 * 1024, // 10MB
        supportedFormats: ['pdf', 'xlsx', 'csv']
    };
    
    // 初始化工具提示
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // 初始化彈出視窗
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    console.log('系統初始化完成');
}

/**
 * 綁定全域事件
 */
function bindGlobalEvents() {
    // 全域鍵盤快捷鍵
    document.addEventListener('keydown', function(e) {
        // Ctrl + S: 儲存
        if (e.ctrlKey && e.key === 's') {
            e.preventDefault();
            const saveBtn = document.querySelector('[data-action="save"]');
            if (saveBtn) saveBtn.click();
        }
        
        // Ctrl + N: 新增
        if (e.ctrlKey && e.key === 'n') {
            e.preventDefault();
            const newBtn = document.querySelector('[data-action="new"]');
            if (newBtn) newBtn.click();
        }
        
        // Escape: 關閉模態框
        if (e.key === 'Escape') {
            const openModal = document.querySelector('.modal.show');
            if (openModal) {
                const modal = bootstrap.Modal.getInstance(openModal);
                if (modal) modal.hide();
            }
        }
    });
    
    // 表單驗證
    const forms = document.querySelectorAll('.needs-validation');
    Array.from(forms).forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
}

/**
 * 初始化組件
 */
function initializeComponents() {
    // 初始化日期選擇器
    initializeDatePickers();
    
    // 初始化數字格式化
    initializeNumberFormatting();
    
    // 初始化表格功能
    initializeTableFeatures();
    
    // 初始化搜尋功能
    initializeSearchFeatures();
}

/**
 * 初始化日期選擇器
 */
function initializeDatePickers() {
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(input => {
        if (!input.value) {
            input.value = new Date().toISOString().split('T')[0];
        }
    });
}

/**
 * 初始化數字格式化
 */
function initializeNumberFormatting() {
    const numberInputs = document.querySelectorAll('input[type="number"]');
    numberInputs.forEach(input => {
        input.addEventListener('blur', function() {
            if (this.value && !isNaN(this.value)) {
                this.value = parseFloat(this.value).toFixed(systemConfig.decimalPlaces);
            }
        });
    });
}

/**
 * 初始化表格功能
 */
function initializeTableFeatures() {
    // 表格排序
    const sortableHeaders = document.querySelectorAll('th[data-sort]');
    sortableHeaders.forEach(header => {
        header.style.cursor = 'pointer';
        header.addEventListener('click', function() {
            sortTable(this);
        });
    });
    
    // 表格行選擇
    const checkboxes = document.querySelectorAll('input[type="checkbox"][data-select-all]');
    checkboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            toggleAllRows(this);
        });
    });
}

/**
 * 初始化搜尋功能
 */
function initializeSearchFeatures() {
    const searchInputs = document.querySelectorAll('input[data-search]');
    searchInputs.forEach(input => {
        let searchTimeout;
        input.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                performSearch(this);
            }, 300);
        });
    });
}

/**
 * 格式化貨幣
 */
function formatCurrency(amount, currency = systemConfig.currencySymbol) {
    if (isNaN(amount)) return currency + '0.00';
    return currency + parseFloat(amount).toLocaleString('zh-TW', {
        minimumFractionDigits: systemConfig.decimalPlaces,
        maximumFractionDigits: systemConfig.decimalPlaces
    });
}

/**
 * 格式化日期
 */
function formatDate(date, format = systemConfig.dateFormat) {
    if (!date) return '';
    const d = new Date(date);
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    
    return format.replace('YYYY', year)
                 .replace('MM', month)
                 .replace('DD', day);
}

/**
 * 顯示載入狀態
 */
function showLoading(element, text = '載入中...') {
    const originalContent = element.innerHTML;
    element.innerHTML = `<span class="loading"></span> ${text}`;
    element.disabled = true;
    
    return function hideLoading() {
        element.innerHTML = originalContent;
        element.disabled = false;
    };
}

/**
 * 顯示通知
 */
function showNotification(message, type = 'info', duration = 5000) {
    const alertClass = {
        'success': 'alert-success',
        'error': 'alert-danger',
        'warning': 'alert-warning',
        'info': 'alert-info'
    }[type] || 'alert-info';
    
    const alertHtml = `
        <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    // 插入到頁面頂部
    const container = document.querySelector('.container-fluid');
    if (container) {
        const alertElement = document.createElement('div');
        alertElement.innerHTML = alertHtml;
        container.insertBefore(alertElement.firstElementChild, container.firstElementChild);
        
        // 自動移除
        if (duration > 0) {
            setTimeout(() => {
                const alert = container.querySelector('.alert');
                if (alert) {
                    const bsAlert = new bootstrap.Alert(alert);
                    bsAlert.close();
                }
            }, duration);
        }
    }
}

/**
 * 確認對話框
 */
function confirmDialog(message, callback) {
    if (confirm(message)) {
        if (typeof callback === 'function') {
            callback();
        }
        return true;
    }
    return false;
}

/**
 * 表格排序
 */
function sortTable(header) {
    const table = header.closest('table');
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    const columnIndex = Array.from(header.parentNode.children).indexOf(header);
    const sortType = header.dataset.sort;
    
    // 切換排序方向
    const isAscending = header.classList.contains('sort-asc');
    header.classList.toggle('sort-asc', !isAscending);
    header.classList.toggle('sort-desc', isAscending);
    
    rows.sort((a, b) => {
        const aValue = a.children[columnIndex].textContent.trim();
        const bValue = b.children[columnIndex].textContent.trim();
        
        let comparison = 0;
        
        if (sortType === 'number') {
            comparison = parseFloat(aValue) - parseFloat(bValue);
        } else if (sortType === 'date') {
            comparison = new Date(aValue) - new Date(bValue);
        } else {
            comparison = aValue.localeCompare(bValue, 'zh-TW');
        }
        
        return isAscending ? -comparison : comparison;
    });
    
    // 重新排列行
    rows.forEach(row => tbody.appendChild(row));
}

/**
 * 切換所有行選擇
 */
function toggleAllRows(checkbox) {
    const table = checkbox.closest('table');
    const rowCheckboxes = table.querySelectorAll('input[type="checkbox"][data-row-select]');
    
    rowCheckboxes.forEach(cb => {
        cb.checked = checkbox.checked;
    });
}

/**
 * 執行搜尋
 */
function performSearch(input) {
    const searchTerm = input.value.toLowerCase();
    const targetTable = input.dataset.search;
    const table = document.querySelector(targetTable);
    
    if (!table) return;
    
    const rows = table.querySelectorAll('tbody tr');
    
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        const isVisible = text.includes(searchTerm);
        row.style.display = isVisible ? '' : 'none';
    });
    
    // 更新搜尋結果計數
    const visibleRows = table.querySelectorAll('tbody tr:not([style*="display: none"])');
    const resultCount = document.querySelector('[data-result-count]');
    if (resultCount) {
        resultCount.textContent = `顯示 ${visibleRows.length} 筆結果`;
    }
}

/**
 * 匯出表格為CSV
 */
function exportTableToCSV(tableId, filename = 'export.csv') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const rows = table.querySelectorAll('tr');
    const csvContent = Array.from(rows).map(row => {
        const cells = row.querySelectorAll('th, td');
        return Array.from(cells).map(cell => {
            return '"' + cell.textContent.replace(/"/g, '""') + '"';
        }).join(',');
    }).join('\n');
    
    const blob = new Blob(['\ufeff' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    
    link.setAttribute('href', url);
    link.setAttribute('download', filename);
    link.style.visibility = 'hidden';
    
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

/**
 * 列印表格
 */
function printTable(tableId) {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const printWindow = window.open('', '_blank');
    const printContent = `
        <html>
            <head>
                <title>列印表格</title>
                <style>
                    body { font-family: 'Noto Sans TC', sans-serif; margin: 20px; }
                    table { border-collapse: collapse; width: 100%; }
                    th, td { border: 1px solid #000; padding: 8px; text-align: left; }
                    th { background-color: #f2f2f2; font-weight: bold; }
                </style>
            </head>
            <body>
                <h2>表格列印</h2>
                ${table.outerHTML}
            </body>
        </html>
    `;
    
    printWindow.document.write(printContent);
    printWindow.document.close();
    printWindow.print();
}

/**
 * 驗證表單
 */
function validateForm(form) {
    const inputs = form.querySelectorAll('input[required], select[required], textarea[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('is-invalid');
            isValid = false;
        } else {
            input.classList.remove('is-invalid');
        }
    });
    
    return isValid;
}

/**
 * 重置表單
 */
function resetForm(form) {
    form.reset();
    form.classList.remove('was-validated');
    
    // 移除驗證樣式
    const inputs = form.querySelectorAll('.is-invalid, .is-valid');
    inputs.forEach(input => {
        input.classList.remove('is-invalid', 'is-valid');
    });
}

/**
 * 複製到剪貼板
 */
async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        showNotification('已複製到剪貼板', 'success');
    } catch (err) {
        // 降級處理
        const textArea = document.createElement('textarea');
        textArea.value = text;
        document.body.appendChild(textArea);
        textArea.select();
        document.execCommand('copy');
        document.body.removeChild(textArea);
        showNotification('已複製到剪貼板', 'success');
    }
}

/**
 * 下載檔案
 */
function downloadFile(url, filename) {
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

/**
 * 防抖函數
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * 節流函數
 */
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

/**
 * 深拷貝物件
 */
function deepClone(obj) {
    if (obj === null || typeof obj !== 'object') return obj;
    if (obj instanceof Date) return new Date(obj.getTime());
    if (obj instanceof Array) return obj.map(item => deepClone(item));
    if (typeof obj === 'object') {
        const clonedObj = {};
        for (const key in obj) {
            if (obj.hasOwnProperty(key)) {
                clonedObj[key] = deepClone(obj[key]);
            }
        }
        return clonedObj;
    }
}

/**
 * 產生唯一ID
 */
function generateUniqueId() {
    return Date.now().toString(36) + Math.random().toString(36).substr(2);
}

/**
 * 檢查是否為行動裝置
 */
function isMobile() {
    return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
}

/**
 * 取得URL參數
 */
function getUrlParameter(name) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(name);
}

/**
 * 設定URL參數
 */
function setUrlParameter(name, value) {
    const url = new URL(window.location);
    url.searchParams.set(name, value);
    window.history.replaceState({}, '', url);
}

/**
 * 移除URL參數
 */
function removeUrlParameter(name) {
    const url = new URL(window.location);
    url.searchParams.delete(name);
    window.history.replaceState({}, '', url);
}

// 匯出常用函數到全域範圍
window.FinanceSystem = {
    formatCurrency,
    formatDate,
    showLoading,
    showNotification,
    confirmDialog,
    exportTableToCSV,
    printTable,
    validateForm,
    resetForm,
    copyToClipboard,
    downloadFile,
    debounce,
    throttle,
    deepClone,
    generateUniqueId,
    isMobile,
    getUrlParameter,
    setUrlParameter,
    removeUrlParameter
};
