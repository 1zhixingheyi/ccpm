/**
 * API通信模块
 * 处理与后端FastAPI服务的所有HTTP通信
 */

class RequirementsAPI {
    constructor() {
        // 默认API基础URL，可以通过环境变量配置
        this.baseURL = 'http://localhost:8000';
        this.timeout = 10000; // 10秒超时

        // 请求拦截器
        this.beforeRequest = null;
        this.afterResponse = null;

        // 错误处理回调
        this.onError = null;
    }

    /**
     * 设置API基础URL
     */
    setBaseURL(url) {
        this.baseURL = url;
    }

    /**
     * 设置请求超时时间
     */
    setTimeout(timeout) {
        this.timeout = timeout;
    }

    /**
     * 通用HTTP请求方法
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;

        // 默认请求配置
        const config = {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                ...options.headers
            },
            ...options
        };

        // 添加超时控制
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), this.timeout);
        config.signal = controller.signal;

        try {
            // 执行请求前回调
            if (this.beforeRequest) {
                this.beforeRequest(endpoint, config);
            }

            const response = await fetch(url, config);
            clearTimeout(timeoutId);

            // 检查HTTP状态码
            if (!response.ok) {
                let errorMessage = `HTTP ${response.status}: ${response.statusText}`;

                try {
                    const errorData = await response.json();
                    if (errorData.detail) {
                        errorMessage = errorData.detail;
                    }
                } catch (e) {
                    // 忽略JSON解析错误，使用默认错误消息
                }

                throw new Error(errorMessage);
            }

            // 解析响应
            const contentType = response.headers.get('content-type');
            let data;

            if (contentType && contentType.includes('application/json')) {
                data = await response.json();
            } else {
                data = await response.text();
            }

            // 执行响应后回调
            if (this.afterResponse) {
                this.afterResponse(endpoint, response, data);
            }

            return { success: true, data, status: response.status };

        } catch (error) {
            clearTimeout(timeoutId);

            // 处理不同类型的错误
            let errorMessage = error.message;

            if (error.name === 'AbortError') {
                errorMessage = '请求超时，请检查网络连接';
            } else if (error.name === 'TypeError' && error.message.includes('fetch')) {
                errorMessage = '网络连接失败，请检查服务器状态';
            }

            const errorResult = {
                success: false,
                error: errorMessage,
                details: error
            };

            // 执行错误处理回调
            if (this.onError) {
                this.onError(endpoint, error, errorResult);
            }

            console.error(`API请求失败 [${endpoint}]:`, error);
            return errorResult;
        }
    }

    // ============================
    // 需求管理相关API方法
    // ============================

    /**
     * 获取需求列表
     */
    async getRequirements(params = {}) {
        const queryParams = new URLSearchParams();

        // 添加查询参数
        Object.entries(params).forEach(([key, value]) => {
            if (value !== null && value !== undefined && value !== '') {
                queryParams.append(key, value);
            }
        });

        const endpoint = `/requirements?${queryParams.toString()}`;
        return this.request(endpoint);
    }

    /**
     * 获取单个需求详情
     */
    async getRequirement(requirementId) {
        return this.request(`/requirements/${requirementId}`);
    }

    /**
     * 创建新需求
     */
    async createRequirement(requirementData) {
        return this.request('/requirements', {
            method: 'POST',
            body: JSON.stringify(requirementData)
        });
    }

    /**
     * 更新需求
     */
    async updateRequirement(requirementId, updates) {
        return this.request(`/requirements/${requirementId}`, {
            method: 'PUT',
            body: JSON.stringify(updates)
        });
    }

    /**
     * 删除需求
     */
    async deleteRequirement(requirementId) {
        return this.request(`/requirements/${requirementId}`, {
            method: 'DELETE'
        });
    }

    /**
     * 批准需求
     */
    async approveRequirement(requirementId) {
        return this.request(`/requirements/${requirementId}/approve`, {
            method: 'POST'
        });
    }

    /**
     * 拒绝需求
     */
    async rejectRequirement(requirementId, reason = '') {
        return this.request(`/requirements/${requirementId}/reject`, {
            method: 'POST',
            body: JSON.stringify({ reason })
        });
    }

    /**
     * 批量批准需求
     */
    async batchApproveRequirements(requirementIds) {
        const promises = requirementIds.map(id => this.approveRequirement(id));
        const results = await Promise.allSettled(promises);

        return {
            success: true,
            results: results.map((result, index) => ({
                requirementId: requirementIds[index],
                success: result.status === 'fulfilled' && result.value.success,
                error: result.status === 'rejected' ? result.reason : result.value.error
            }))
        };
    }

    /**
     * 批量拒绝需求
     */
    async batchRejectRequirements(requirementIds, reason = '') {
        const promises = requirementIds.map(id => this.rejectRequirement(id, reason));
        const results = await Promise.allSettled(promises);

        return {
            success: true,
            results: results.map((result, index) => ({
                requirementId: requirementIds[index],
                success: result.status === 'fulfilled' && result.value.success,
                error: result.status === 'rejected' ? result.reason : result.value.error
            }))
        };
    }

    // ============================
    // 统计和分析相关API方法
    // ============================

    /**
     * 获取统计信息
     */
    async getStatistics() {
        return this.request('/statistics');
    }

    /**
     * 获取仪表板数据
     * 注意：这个接口需要在后端添加
     */
    async getDashboardData() {
        return this.request('/dashboard');
    }

    // ============================
    // 系统操作相关API方法
    // ============================

    /**
     * 运行需求发现扫描
     */
    async runDiscoveryScan() {
        return this.request('/discovery/scan', {
            method: 'POST'
        });
    }

    /**
     * 健康检查
     */
    async healthCheck() {
        return this.request('/health');
    }

    /**
     * 获取系统信息
     */
    async getSystemInfo() {
        return this.request('/');
    }

    // ============================
    // 实用工具方法
    // ============================

    /**
     * 格式化日期时间
     */
    formatDateTime(dateString) {
        if (!dateString) return '-';

        try {
            const date = new Date(dateString);
            return date.toLocaleString('zh-CN', {
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
        } catch (error) {
            console.warn('日期格式化失败:', dateString, error);
            return dateString;
        }
    }

    /**
     * 格式化相对时间
     */
    formatRelativeTime(dateString) {
        if (!dateString) return '-';

        try {
            const date = new Date(dateString);
            const now = new Date();
            const diffMs = now - date;
            const diffMins = Math.floor(diffMs / 60000);
            const diffHours = Math.floor(diffMs / 3600000);
            const diffDays = Math.floor(diffMs / 86400000);

            if (diffMins < 1) return '刚刚';
            if (diffMins < 60) return `${diffMins}分钟前`;
            if (diffHours < 24) return `${diffHours}小时前`;
            if (diffDays < 30) return `${diffDays}天前`;

            return this.formatDateTime(dateString);
        } catch (error) {
            console.warn('相对时间格式化失败:', dateString, error);
            return dateString;
        }
    }

    /**
     * 获取状态显示文本
     */
    getStatusText(status) {
        const statusMap = {
            'discovered': '已发现',
            'analyzed': '已分析',
            'pending_approval': '待审批',
            'approved': '已批准',
            'in_progress': '进行中',
            'completed': '已完成',
            'rejected': '已拒绝',
            'on_hold': '暂停'
        };
        return statusMap[status] || status;
    }

    /**
     * 获取优先级显示文本
     */
    getPriorityText(priority) {
        const priorityMap = {
            'critical': '关键',
            'high': '高',
            'medium': '中',
            'low': '低',
            'backlog': '积压'
        };
        return priorityMap[priority] || priority;
    }

    /**
     * 获取需求类型显示文本
     */
    getTypeText(type) {
        const typeMap = {
            'historical_data': '历史数据',
            'realtime_data': '实时数据',
            'fundamental_data': '基本面数据',
            'technical_indicators': '技术指标',
            'market_news': '市场新闻',
            'economic_data': '经济数据',
            'alternative_data': '替代数据'
        };
        return typeMap[type] || type;
    }
}

// 创建全局API实例
const api = new RequirementsAPI();

// 设置全局错误处理
api.onError = (endpoint, error, result) => {
    // 更新连接状态指示器
    const statusEl = document.getElementById('connection-status');
    if (statusEl) {
        statusEl.classList.add('disconnected');
        statusEl.innerHTML = '<i class="bi bi-wifi-off text-danger"></i> 连接失败';
    }

    // 显示错误通知
    showNotification('API请求失败: ' + result.error, 'danger');
};

// 设置请求前处理
api.beforeRequest = (endpoint, config) => {
    // 显示加载状态
    showLoading();
};

// 设置响应后处理
api.afterResponse = (endpoint, response, data) => {
    // 隐藏加载状态
    hideLoading();

    // 更新连接状态指示器
    const statusEl = document.getElementById('connection-status');
    if (statusEl) {
        statusEl.classList.remove('disconnected');
        statusEl.innerHTML = '<i class="bi bi-wifi text-success"></i> 已连接';
    }
};

// 工具函数：显示加载状态
function showLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.classList.remove('d-none');
    }
}

// 工具函数：隐藏加载状态
function hideLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.classList.add('d-none');
    }
}

// 工具函数：显示通知消息
function showNotification(message, type = 'info', duration = 5000) {
    // 创建通知元素
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';

    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    document.body.appendChild(notification);

    // 自动移除
    if (duration > 0) {
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, duration);
    }
}