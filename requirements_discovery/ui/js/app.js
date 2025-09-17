/**
 * 主应用程序模块
 * 管理应用程序的整体状态、页面切换、WebSocket连接等
 */

class RequirementsApp {
    constructor() {
        this.currentPage = 'dashboard';
        this.websocket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectInterval = 5000; // 5秒

        // 应用程序数据
        this.dashboardData = null;
        this.statisticsData = null;

        // 自动刷新配置
        this.autoRefreshInterval = null;
        this.autoRefreshEnabled = true;
        this.refreshIntervalMs = 30000; // 30秒

        this.initialize();
    }

    /**
     * 初始化应用程序
     */
    async initialize() {
        this.setupEventListeners();
        this.initializeNavigation();
        await this.loadInitialData();
        this.setupWebSocket();
        this.startAutoRefresh();

        // 显示欢迎消息
        showNotification('欢迎使用需求审批管理系统', 'info', 3000);
    }

    /**
     * 设置事件监听器
     */
    setupEventListeners() {
        // 导航事件
        document.addEventListener('click', (e) => {
            // 处理导航链接点击
            if (e.target.matches('[data-page]')) {
                e.preventDefault();
                const page = e.target.dataset.page;
                this.navigateToPage(page);
            }

            // 处理其他全局点击事件
            if (e.target.matches('#nav-dashboard')) {
                e.preventDefault();
                this.navigateToPage('dashboard');
            } else if (e.target.matches('#nav-requirements')) {
                e.preventDefault();
                this.navigateToPage('requirements');
            } else if (e.target.matches('#nav-statistics')) {
                e.preventDefault();
                this.navigateToPage('statistics');
            }
        });

        // 键盘快捷键
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + R: 刷新当前页面数据
            if ((e.ctrlKey || e.metaKey) && e.key === 'r') {
                e.preventDefault();
                this.refreshCurrentPage();
            }

            // Ctrl/Cmd + F: 聚焦到搜索框
            if ((e.ctrlKey || e.metaKey) && e.key === 'f' && this.currentPage === 'requirements') {
                e.preventDefault();
                const searchInput = document.getElementById('search-input');
                if (searchInput) {
                    searchInput.focus();
                }
            }

            // ESC: 清除选择
            if (e.key === 'Escape' && this.currentPage === 'requirements') {
                requirementsManager.clearSelection();
            }
        });

        // 窗口大小变化
        window.addEventListener('resize', this.debounce(() => {
            chartsManager.resizeAllCharts();
        }, 250));

        // 页面可见性变化
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.stopAutoRefresh();
            } else {
                this.startAutoRefresh();
                this.refreshCurrentPage();
            }
        });

        // 网络状态变化
        window.addEventListener('online', () => {
            showNotification('网络连接已恢复', 'success', 3000);
            this.setupWebSocket();
            this.refreshCurrentPage();
        });

        window.addEventListener('offline', () => {
            showNotification('网络连接已断开', 'warning', 5000);
            this.closeWebSocket();
        });
    }

    /**
     * 初始化导航
     */
    initializeNavigation() {
        // 根据URL hash确定初始页面
        const hash = window.location.hash.substring(1);
        if (['dashboard', 'requirements', 'statistics'].includes(hash)) {
            this.currentPage = hash;
        }

        this.navigateToPage(this.currentPage);

        // 监听hash变化
        window.addEventListener('hashchange', () => {
            const newHash = window.location.hash.substring(1);
            if (newHash && newHash !== this.currentPage) {
                this.navigateToPage(newHash);
            }
        });
    }

    /**
     * 页面导航
     */
    navigateToPage(page) {
        if (page === this.currentPage) return;

        // 隐藏所有页面
        document.querySelectorAll('.page-content').forEach(el => {
            el.classList.add('d-none');
        });

        // 移除所有导航项的active状态
        document.querySelectorAll('.navbar-nav .nav-link').forEach(el => {
            el.classList.remove('active');
        });

        // 显示目标页面
        const targetPage = document.getElementById(`${page}-page`);
        const targetNav = document.getElementById(`nav-${page}`);

        if (targetPage) {
            targetPage.classList.remove('d-none');
            targetPage.classList.add('fade-in');
        }

        if (targetNav) {
            targetNav.classList.add('active');
        }

        // 更新状态
        this.currentPage = page;
        window.location.hash = page;

        // 加载页面数据
        this.loadPageData(page);
    }

    /**
     * 加载初始数据
     */
    async loadInitialData() {
        try {
            showLoading();

            // 并行加载仪表板数据和需求列表
            const [dashboardResult, statisticsResult] = await Promise.allSettled([
                this.loadDashboardData(),
                api.getStatistics()
            ]);

            // 处理仪表板数据
            if (dashboardResult.status === 'fulfilled') {
                this.dashboardData = dashboardResult.value;
            } else {
                console.error('加载仪表板数据失败:', dashboardResult.reason);
            }

            // 处理统计数据
            if (statisticsResult.status === 'fulfilled' && statisticsResult.value.success) {
                this.statisticsData = statisticsResult.value.data;
            } else {
                console.error('加载统计数据失败:', statisticsResult.value?.error);
            }

            // 渲染当前页面
            this.renderCurrentPage();

        } catch (error) {
            console.error('加载初始数据失败:', error);
            showNotification('加载数据失败，请检查服务器连接', 'danger');
        } finally {
            hideLoading();
        }
    }

    /**
     * 加载页面数据
     */
    async loadPageData(page) {
        switch (page) {
            case 'dashboard':
                await this.loadDashboardData();
                this.renderDashboard();
                break;

            case 'requirements':
                await requirementsManager.loadRequirements();
                break;

            case 'statistics':
                await this.loadStatisticsData();
                this.renderStatistics();
                break;
        }
    }

    /**
     * 刷新当前页面数据
     */
    async refreshCurrentPage() {
        await this.loadPageData(this.currentPage);
        showNotification('数据已刷新', 'success', 2000);
    }

    /**
     * 加载仪表板数据
     */
    async loadDashboardData() {
        try {
            // 获取统计数据和需求列表
            const [statsResult, requirementsResult] = await Promise.allSettled([
                api.getStatistics(),
                api.getRequirements({ limit: 10 }) // 只获取最近的10条用于展示
            ]);

            let dashboardData = {
                overview: {
                    total_count: 0,
                    pending_approval: 0,
                    in_progress: 0,
                    completed: 0,
                    completion_rate: 0
                },
                priority_distribution: {},
                type_distribution: {},
                recent_requirements: []
            };

            // 处理统计数据
            if (statsResult.status === 'fulfilled' && statsResult.value.success) {
                const stats = statsResult.value.data;
                dashboardData.overview = {
                    total_count: stats.total_count || 0,
                    pending_approval: stats.by_status?.pending_approval || 0,
                    in_progress: stats.by_status?.in_progress || 0,
                    completed: stats.by_status?.completed || 0,
                    completion_rate: stats.total_count > 0 ?
                        ((stats.by_status?.completed || 0) / stats.total_count * 100).toFixed(1) : 0
                };
                dashboardData.priority_distribution = stats.by_priority || {};
                dashboardData.type_distribution = stats.by_type || {};
            }

            // 处理最近需求
            if (requirementsResult.status === 'fulfilled' && requirementsResult.value.success) {
                dashboardData.recent_requirements = requirementsResult.value.data || [];
            }

            this.dashboardData = dashboardData;
            return dashboardData;

        } catch (error) {
            console.error('加载仪表板数据失败:', error);
            throw error;
        }
    }

    /**
     * 加载统计数据
     */
    async loadStatisticsData() {
        try {
            const [statisticsResult, requirementsResult] = await Promise.allSettled([
                api.getStatistics(),
                api.getRequirements({ limit: 1000 }) // 获取所有需求用于详细统计
            ]);

            let statisticsData = {
                overview: {},
                by_status: {},
                by_priority: {},
                by_type: {},
                requirements: []
            };

            if (statisticsResult.status === 'fulfilled' && statisticsResult.value.success) {
                const stats = statisticsResult.value.data;
                statisticsData = { ...statisticsData, ...stats };
            }

            if (requirementsResult.status === 'fulfilled' && requirementsResult.value.success) {
                statisticsData.requirements = requirementsResult.value.data || [];
            }

            this.statisticsData = statisticsData;
            return statisticsData;

        } catch (error) {
            console.error('加载统计数据失败:', error);
            throw error;
        }
    }

    /**
     * 渲染当前页面
     */
    renderCurrentPage() {
        switch (this.currentPage) {
            case 'dashboard':
                this.renderDashboard();
                break;
            case 'statistics':
                this.renderStatistics();
                break;
        }
    }

    /**
     * 渲染仪表板
     */
    renderDashboard() {
        if (!this.dashboardData) return;

        const data = this.dashboardData;

        // 更新概览卡片
        this.updateElement('total-count', data.overview.total_count);
        this.updateElement('pending-approval', data.overview.pending_approval);
        this.updateElement('in-progress', data.overview.in_progress);
        this.updateElement('completed', data.overview.completed);

        // 更新图表
        if (Object.keys(data.priority_distribution).length > 0) {
            chartsManager.createPriorityChart('priorityChart', data.priority_distribution);
        }

        if (Object.keys(data.type_distribution).length > 0) {
            chartsManager.createTypeChart('typeChart', data.type_distribution);
        }

        // 更新最近需求表格
        this.renderRecentRequirements(data.recent_requirements);
    }

    /**
     * 渲染最近需求表格
     */
    renderRecentRequirements(requirements) {
        const tbody = document.getElementById('recent-requirements');
        if (!tbody) return;

        tbody.innerHTML = '';

        if (!requirements || requirements.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="5" class="text-center text-muted">暂无数据</td>
                </tr>
            `;
            return;
        }

        requirements.slice(0, 10).forEach(req => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>
                    <span title="${this.escapeHtml(req.title)}">${this.truncateText(req.title, 40)}</span>
                </td>
                <td>
                    <span class="status-badge status-${req.status}">${api.getStatusText(req.status)}</span>
                </td>
                <td>
                    <span class="priority-badge priority-${req.priority}">${api.getPriorityText(req.priority)}</span>
                </td>
                <td>
                    <small title="${api.formatDateTime(req.updated_at)}">
                        ${api.formatRelativeTime(req.updated_at)}
                    </small>
                </td>
                <td>
                    <button class="btn btn-sm btn-outline-primary" onclick="app.viewRequirementFromDashboard('${req.id}')">
                        <i class="bi bi-eye"></i>
                    </button>
                </td>
            `;
            tbody.appendChild(row);
        });
    }

    /**
     * 从仪表板查看需求详情
     */
    async viewRequirementFromDashboard(requirementId) {
        // 切换到需求页面并查看详情
        this.navigateToPage('requirements');

        // 等待页面加载完成
        await new Promise(resolve => setTimeout(resolve, 500));

        // 查看需求详情
        await requirementsManager.viewRequirement(requirementId);
    }

    /**
     * 渲染统计页面
     */
    renderStatistics() {
        if (!this.statisticsData) return;

        const data = this.statisticsData;

        // 创建状态分布图表
        if (data.by_status && Object.keys(data.by_status).length > 0) {
            chartsManager.createStatusChart('statusChart', data.by_status);
        }

        // 如果有需求详细数据，创建更多图表
        if (data.requirements && data.requirements.length > 0) {
            // 可以在这里添加更多复杂的统计图表
            // 例如：工作量分析、时间趋势等
        }
    }

    // ============================
    // WebSocket连接管理
    // ============================

    /**
     * 设置WebSocket连接
     */
    setupWebSocket() {
        if (this.websocket) {
            this.closeWebSocket();
        }

        try {
            // 构建WebSocket URL
            const wsUrl = api.baseURL.replace('http://', 'ws://').replace('https://', 'wss://') + '/ws';
            this.websocket = new WebSocket(wsUrl);

            this.websocket.onopen = () => {
                console.log('WebSocket连接已建立');
                this.reconnectAttempts = 0;
                this.updateConnectionStatus(true);
            };

            this.websocket.onmessage = (event) => {
                this.handleWebSocketMessage(event);
            };

            this.websocket.onclose = (event) => {
                console.log('WebSocket连接已关闭:', event);
                this.updateConnectionStatus(false);

                // 自动重连
                if (this.reconnectAttempts < this.maxReconnectAttempts) {
                    setTimeout(() => {
                        this.reconnectAttempts++;
                        console.log(`WebSocket重连尝试 ${this.reconnectAttempts}/${this.maxReconnectAttempts}`);
                        this.setupWebSocket();
                    }, this.reconnectInterval);
                }
            };

            this.websocket.onerror = (error) => {
                console.error('WebSocket错误:', error);
                this.updateConnectionStatus(false);
            };

        } catch (error) {
            console.error('创建WebSocket连接失败:', error);
            this.updateConnectionStatus(false);
        }
    }

    /**
     * 处理WebSocket消息
     */
    handleWebSocketMessage(event) {
        try {
            const message = JSON.parse(event.data);
            console.log('收到WebSocket消息:', message);

            switch (message.type) {
                case 'requirement_updated':
                    this.handleRequirementUpdate(message.data);
                    break;

                case 'requirement_created':
                    this.handleRequirementCreate(message.data);
                    break;

                case 'discovery_scan_completed':
                    this.handleDiscoveryScanCompleted(message.data);
                    break;

                default:
                    console.log('未处理的WebSocket消息类型:', message.type);
            }
        } catch (error) {
            console.error('解析WebSocket消息失败:', error);
        }
    }

    /**
     * 处理需求更新事件
     */
    handleRequirementUpdate(data) {
        showNotification(`需求已更新: ${data.title}`, 'info', 3000);

        // 刷新当前页面数据
        if (this.currentPage === 'requirements') {
            requirementsManager.loadRequirements();
        } else if (this.currentPage === 'dashboard') {
            this.loadDashboardData().then(() => this.renderDashboard());
        }
    }

    /**
     * 处理新需求创建事件
     */
    handleRequirementCreate(data) {
        showNotification(`发现新需求: ${data.title}`, 'success', 4000);

        // 刷新数据
        this.refreshCurrentPage();
    }

    /**
     * 处理发现扫描完成事件
     */
    handleDiscoveryScanCompleted(data) {
        const message = `需求发现扫描完成，共发现 ${data.total || 0} 个需求`;
        showNotification(message, 'success', 5000);

        // 刷新数据
        this.refreshCurrentPage();
    }

    /**
     * 关闭WebSocket连接
     */
    closeWebSocket() {
        if (this.websocket) {
            this.websocket.close();
            this.websocket = null;
        }
    }

    /**
     * 更新连接状态显示
     */
    updateConnectionStatus(connected) {
        const statusEl = document.getElementById('connection-status');
        if (!statusEl) return;

        if (connected) {
            statusEl.classList.remove('disconnected');
            statusEl.innerHTML = '<i class="bi bi-wifi text-success"></i> 已连接';
        } else {
            statusEl.classList.add('disconnected');
            statusEl.innerHTML = '<i class="bi bi-wifi-off text-danger"></i> 连接失败';
        }
    }

    // ============================
    // 自动刷新管理
    // ============================

    /**
     * 开始自动刷新
     */
    startAutoRefresh() {
        if (!this.autoRefreshEnabled || this.autoRefreshInterval) return;

        this.autoRefreshInterval = setInterval(async () => {
            if (!document.hidden) {
                try {
                    await this.loadPageData(this.currentPage);
                } catch (error) {
                    console.error('自动刷新失败:', error);
                }
            }
        }, this.refreshIntervalMs);
    }

    /**
     * 停止自动刷新
     */
    stopAutoRefresh() {
        if (this.autoRefreshInterval) {
            clearInterval(this.autoRefreshInterval);
            this.autoRefreshInterval = null;
        }
    }

    /**
     * 设置自动刷新间隔
     */
    setAutoRefreshInterval(intervalMs) {
        this.refreshIntervalMs = intervalMs;

        if (this.autoRefreshInterval) {
            this.stopAutoRefresh();
            this.startAutoRefresh();
        }
    }

    // ============================
    // 工具方法
    // ============================

    /**
     * 更新DOM元素内容
     */
    updateElement(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    }

    /**
     * 截断文本
     */
    truncateText(text, maxLength) {
        if (!text || text.length <= maxLength) return text || '';
        return text.substring(0, maxLength) + '...';
    }

    /**
     * HTML转义
     */
    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * 防抖函数
     */
    debounce(func, wait) {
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
}

// 全局函数（供HTML调用）
async function runDiscoveryScan() {
    try {
        showLoading();
        const result = await api.runDiscoveryScan();

        if (result.success) {
            showNotification('需求发现扫描已开始，请稍候查看结果', 'info', 5000);
        } else {
            throw new Error(result.error);
        }
    } catch (error) {
        console.error('启动需求发现扫描失败:', error);
        showNotification('启动扫描失败: ' + error.message, 'danger');
    } finally {
        hideLoading();
    }
}

// 创建全局应用实例
const app = new RequirementsApp();

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', () => {
    console.log('需求审批管理系统已启动');
});