/**
 * 需求管理模块
 * 处理需求列表、详情、批量操作等功能
 */

class RequirementsManager {
    constructor() {
        this.requirements = [];
        this.filteredRequirements = [];
        this.selectedRequirements = new Set();

        // 分页配置
        this.currentPage = 1;
        this.pageSize = 20;
        this.totalPages = 0;

        // 过滤条件
        this.filters = {
            search: '',
            status: '',
            priority: '',
            type: ''
        };

        // 当前正在处理的需求ID（用于拒绝操作）
        this.currentRequirementId = null;

        this.initializeEventListeners();
    }

    /**
     * 初始化事件监听器
     */
    initializeEventListeners() {
        // 搜索框事件
        const searchInput = document.getElementById('search-input');
        if (searchInput) {
            searchInput.addEventListener('input', this.debounce((e) => {
                this.filters.search = e.target.value;
                this.filterAndRender();
            }, 300));

            // 支持回车键搜索
            searchInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.filterAndRender();
                }
            });
        }

        // 全选复选框事件
        const selectAllCheckbox = document.getElementById('select-all');
        if (selectAllCheckbox) {
            selectAllCheckbox.addEventListener('change', (e) => {
                this.toggleSelectAll(e.target.checked);
            });
        }
    }

    /**
     * 加载需求列表
     */
    async loadRequirements() {
        try {
            showLoading();
            const result = await api.getRequirements({
                limit: 1000 // 获取所有需求进行前端分页和过滤
            });

            if (result.success) {
                this.requirements = result.data || [];
                this.filterAndRender();
                showNotification('需求列表已更新', 'success', 2000);
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('加载需求列表失败:', error);
            showNotification('加载需求列表失败: ' + error.message, 'danger');
            this.requirements = [];
            this.renderRequirementsList();
        } finally {
            hideLoading();
        }
    }

    /**
     * 过滤和渲染需求列表
     */
    filterAndRender() {
        // 应用过滤条件
        this.filteredRequirements = this.requirements.filter(req => {
            // 搜索过滤
            if (this.filters.search) {
                const searchTerm = this.filters.search.toLowerCase();
                if (!req.title.toLowerCase().includes(searchTerm) &&
                    !req.description.toLowerCase().includes(searchTerm)) {
                    return false;
                }
            }

            // 状态过滤
            if (this.filters.status && req.status !== this.filters.status) {
                return false;
            }

            // 优先级过滤
            if (this.filters.priority && req.priority !== this.filters.priority) {
                return false;
            }

            // 类型过滤
            if (this.filters.type && req.requirement_type !== this.filters.type) {
                return false;
            }

            return true;
        });

        // 重置页码
        this.currentPage = 1;
        this.calculatePagination();
        this.renderRequirementsList();
        this.renderPagination();
        this.updateSelectionUI();
    }

    /**
     * 计算分页信息
     */
    calculatePagination() {
        this.totalPages = Math.ceil(this.filteredRequirements.length / this.pageSize);
        if (this.currentPage > this.totalPages) {
            this.currentPage = Math.max(1, this.totalPages);
        }
    }

    /**
     * 获取当前页的需求列表
     */
    getCurrentPageRequirements() {
        const startIndex = (this.currentPage - 1) * this.pageSize;
        const endIndex = startIndex + this.pageSize;
        return this.filteredRequirements.slice(startIndex, endIndex);
    }

    /**
     * 渲染需求列表
     */
    renderRequirementsList() {
        const tbody = document.getElementById('requirements-list');
        const countEl = document.getElementById('requirements-count');

        if (!tbody) return;

        // 更新计数
        if (countEl) {
            countEl.textContent = this.filteredRequirements.length;
        }

        // 清空现有内容
        tbody.innerHTML = '';

        // 获取当前页需求
        const pageRequirements = this.getCurrentPageRequirements();

        if (pageRequirements.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="8" class="text-center text-muted py-4">
                        <i class="bi bi-inbox fs-1"></i><br>
                        暂无需求数据
                    </td>
                </tr>
            `;
            return;
        }

        // 渲染需求行
        pageRequirements.forEach(req => {
            const row = this.createRequirementRow(req);
            tbody.appendChild(row);
        });

        // 初始化工具提示
        this.initializeTooltips();
    }

    /**
     * 创建需求行元素
     */
    createRequirementRow(req) {
        const row = document.createElement('tr');
        row.className = 'requirement-row';
        row.dataset.requirementId = req.id;

        // 是否选中
        const isSelected = this.selectedRequirements.has(req.id);

        row.innerHTML = `
            <td>
                <input type="checkbox" class="form-check-input requirement-checkbox"
                       value="${req.id}" ${isSelected ? 'checked' : ''}>
            </td>
            <td>
                <div class="requirement-title">
                    <strong title="${this.escapeHtml(req.title)}">${this.truncateText(req.title, 50)}</strong>
                    ${req.description ? `<br><small class="text-muted" title="${this.escapeHtml(req.description)}">${this.truncateText(req.description, 80)}</small>` : ''}
                </div>
            </td>
            <td>
                <span class="type-badge">${api.getTypeText(req.requirement_type)}</span>
            </td>
            <td>
                <span class="priority-badge priority-${req.priority}">${api.getPriorityText(req.priority)}</span>
            </td>
            <td>
                <span class="status-badge status-${req.status}">${api.getStatusText(req.status)}</span>
            </td>
            <td>
                <span class="badge bg-secondary">${req.estimated_effort_hours || 0}h</span>
            </td>
            <td>
                <small title="${api.formatDateTime(req.updated_at)}">
                    ${api.formatRelativeTime(req.updated_at)}
                </small>
            </td>
            <td>
                <div class="btn-group" role="group">
                    <button class="btn btn-sm btn-view btn-action"
                            onclick="requirementsManager.viewRequirement('${req.id}')"
                            title="查看详情">
                        <i class="bi bi-eye"></i>
                    </button>
                    ${this.getActionButtons(req)}
                </div>
            </td>
        `;

        // 添加复选框事件监听器
        const checkbox = row.querySelector('.requirement-checkbox');
        checkbox.addEventListener('change', (e) => {
            if (e.target.checked) {
                this.selectedRequirements.add(req.id);
            } else {
                this.selectedRequirements.delete(req.id);
            }
            this.updateSelectionUI();
        });

        return row;
    }

    /**
     * 根据需求状态生成操作按钮
     */
    getActionButtons(req) {
        let buttons = '';

        // 根据状态显示不同的操作按钮
        if (req.status === 'pending_approval' || req.status === 'analyzed') {
            buttons += `
                <button class="btn btn-sm btn-approve btn-action"
                        onclick="requirementsManager.approveRequirement('${req.id}')"
                        title="批准">
                    <i class="bi bi-check-circle"></i>
                </button>
                <button class="btn btn-sm btn-reject btn-action"
                        onclick="requirementsManager.showRejectModal('${req.id}')"
                        title="拒绝">
                    <i class="bi bi-x-circle"></i>
                </button>
            `;
        }

        return buttons;
    }

    /**
     * 渲染分页组件
     */
    renderPagination() {
        const paginationEl = document.getElementById('pagination');
        if (!paginationEl) return;

        paginationEl.innerHTML = '';

        if (this.totalPages <= 1) return;

        // 上一页按钮
        const prevLi = document.createElement('li');
        prevLi.className = `page-item ${this.currentPage === 1 ? 'disabled' : ''}`;
        prevLi.innerHTML = `<a class="page-link" href="#" onclick="requirementsManager.goToPage(${this.currentPage - 1})">上一页</a>`;
        paginationEl.appendChild(prevLi);

        // 页码按钮
        const startPage = Math.max(1, this.currentPage - 2);
        const endPage = Math.min(this.totalPages, this.currentPage + 2);

        if (startPage > 1) {
            const firstLi = document.createElement('li');
            firstLi.className = 'page-item';
            firstLi.innerHTML = `<a class="page-link" href="#" onclick="requirementsManager.goToPage(1)">1</a>`;
            paginationEl.appendChild(firstLi);

            if (startPage > 2) {
                const ellipsisLi = document.createElement('li');
                ellipsisLi.className = 'page-item disabled';
                ellipsisLi.innerHTML = `<span class="page-link">...</span>`;
                paginationEl.appendChild(ellipsisLi);
            }
        }

        for (let i = startPage; i <= endPage; i++) {
            const li = document.createElement('li');
            li.className = `page-item ${i === this.currentPage ? 'active' : ''}`;
            li.innerHTML = `<a class="page-link" href="#" onclick="requirementsManager.goToPage(${i})">${i}</a>`;
            paginationEl.appendChild(li);
        }

        if (endPage < this.totalPages) {
            if (endPage < this.totalPages - 1) {
                const ellipsisLi = document.createElement('li');
                ellipsisLi.className = 'page-item disabled';
                ellipsisLi.innerHTML = `<span class="page-link">...</span>`;
                paginationEl.appendChild(ellipsisLi);
            }

            const lastLi = document.createElement('li');
            lastLi.className = 'page-item';
            lastLi.innerHTML = `<a class="page-link" href="#" onclick="requirementsManager.goToPage(${this.totalPages})">${this.totalPages}</a>`;
            paginationEl.appendChild(lastLi);
        }

        // 下一页按钮
        const nextLi = document.createElement('li');
        nextLi.className = `page-item ${this.currentPage === this.totalPages ? 'disabled' : ''}`;
        nextLi.innerHTML = `<a class="page-link" href="#" onclick="requirementsManager.goToPage(${this.currentPage + 1})">下一页</a>`;
        paginationEl.appendChild(nextLi);
    }

    /**
     * 跳转到指定页码
     */
    goToPage(page) {
        if (page < 1 || page > this.totalPages || page === this.currentPage) return;

        this.currentPage = page;
        this.renderRequirementsList();
        this.renderPagination();

        // 滚动到列表顶部
        const requirementsCard = document.querySelector('#requirements-page .card');
        if (requirementsCard) {
            requirementsCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    /**
     * 更新选择相关UI
     */
    updateSelectionUI() {
        const selectedCount = this.selectedRequirements.size;
        const selectAllCheckbox = document.getElementById('select-all');
        const batchOperations = document.getElementById('batch-operations');
        const selectedCountEl = document.getElementById('selected-count');

        // 更新全选复选框状态
        if (selectAllCheckbox) {
            const pageRequirements = this.getCurrentPageRequirements();
            const pageSelected = pageRequirements.filter(req => this.selectedRequirements.has(req.id)).length;

            selectAllCheckbox.indeterminate = pageSelected > 0 && pageSelected < pageRequirements.length;
            selectAllCheckbox.checked = pageSelected === pageRequirements.length && pageRequirements.length > 0;
        }

        // 更新批量操作栏
        if (batchOperations) {
            if (selectedCount > 0) {
                batchOperations.style.display = 'block';
                if (selectedCountEl) {
                    selectedCountEl.textContent = selectedCount;
                }
            } else {
                batchOperations.style.display = 'none';
            }
        }
    }

    /**
     * 切换全选状态
     */
    toggleSelectAll(checked) {
        const pageRequirements = this.getCurrentPageRequirements();

        if (checked) {
            // 选中当前页所有需求
            pageRequirements.forEach(req => {
                this.selectedRequirements.add(req.id);
            });
        } else {
            // 取消选中当前页所有需求
            pageRequirements.forEach(req => {
                this.selectedRequirements.delete(req.id);
            });
        }

        // 更新页面复选框状态
        const checkboxes = document.querySelectorAll('.requirement-checkbox');
        checkboxes.forEach(checkbox => {
            const reqId = checkbox.value;
            checkbox.checked = this.selectedRequirements.has(reqId);
        });

        this.updateSelectionUI();
    }

    /**
     * 清除所有选择
     */
    clearSelection() {
        this.selectedRequirements.clear();

        // 更新页面复选框状态
        const checkboxes = document.querySelectorAll('.requirement-checkbox');
        checkboxes.forEach(checkbox => {
            checkbox.checked = false;
        });

        this.updateSelectionUI();
    }

    /**
     * 查看需求详情
     */
    async viewRequirement(requirementId) {
        try {
            showLoading();
            const result = await api.getRequirement(requirementId);

            if (result.success) {
                this.showRequirementModal(result.data);
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('获取需求详情失败:', error);
            showNotification('获取需求详情失败: ' + error.message, 'danger');
        } finally {
            hideLoading();
        }
    }

    /**
     * 显示需求详情模态框
     */
    showRequirementModal(requirement) {
        const modal = document.getElementById('requirementModal');
        const detailEl = document.getElementById('requirement-detail');
        const actionsEl = document.getElementById('requirement-actions');

        if (!modal || !detailEl) return;

        // 渲染需求详情
        detailEl.innerHTML = `
            <div class="requirement-meta">
                <div class="row">
                    <div class="col-md-6">
                        <strong>ID:</strong> ${requirement.id}<br>
                        <strong>创建时间:</strong> ${api.formatDateTime(requirement.created_at)}<br>
                        <strong>更新时间:</strong> ${api.formatDateTime(requirement.updated_at)}<br>
                        <strong>来源:</strong> ${requirement.source || '-'}
                    </div>
                    <div class="col-md-6">
                        <strong>类型:</strong> <span class="type-badge">${api.getTypeText(requirement.requirement_type)}</span><br>
                        <strong>优先级:</strong> <span class="priority-badge priority-${requirement.priority}">${api.getPriorityText(requirement.priority)}</span><br>
                        <strong>状态:</strong> <span class="status-badge status-${requirement.status}">${api.getStatusText(requirement.status)}</span><br>
                        <strong>工作量:</strong> ${requirement.estimated_effort_hours || 0} 小时
                    </div>
                </div>
                <div class="row mt-3">
                    <div class="col-md-6">
                        <strong>业务价值评分:</strong> ${requirement.business_value_score || 5}/10<br>
                        <strong>技术复杂度:</strong> ${requirement.technical_complexity_score || 5}/10<br>
                        <strong>完成进度:</strong> ${requirement.completion_percentage || 0}%
                    </div>
                    <div class="col-md-6">
                        <strong>负责人:</strong> ${requirement.assignee || '未分配'}<br>
                        <strong>到期时间:</strong> ${requirement.due_date ? api.formatDateTime(requirement.due_date) : '未设置'}<br>
                    </div>
                </div>
            </div>

            <div class="requirement-content">
                <h6>需求描述</h6>
                <p>${this.escapeHtml(requirement.description || '暂无描述')}</p>
            </div>

            ${requirement.tags && requirement.tags.length > 0 ? `
                <div class="mb-3">
                    <strong>标签:</strong>
                    ${requirement.tags.map(tag => `<span class="badge bg-secondary me-1">${tag}</span>`).join('')}
                </div>
            ` : ''}

            ${requirement.dependencies && requirement.dependencies.length > 0 ? `
                <div class="mb-3">
                    <strong>依赖:</strong>
                    ${requirement.dependencies.map(dep => `<span class="badge bg-warning text-dark me-1">${dep}</span>`).join('')}
                </div>
            ` : ''}

            ${requirement.notes ? `
                <div class="requirement-content">
                    <h6>备注</h6>
                    <p>${this.escapeHtml(requirement.notes)}</p>
                </div>
            ` : ''}
        `;

        // 渲染操作按钮
        let actions = '';
        if (requirement.status === 'pending_approval' || requirement.status === 'analyzed') {
            actions = `
                <button type="button" class="btn btn-success me-2"
                        onclick="requirementsManager.approveRequirement('${requirement.id}')">
                    <i class="bi bi-check-circle"></i> 批准
                </button>
                <button type="button" class="btn btn-danger me-2"
                        onclick="requirementsManager.showRejectModal('${requirement.id}')">
                    <i class="bi bi-x-circle"></i> 拒绝
                </button>
            `;
        }

        if (actionsEl) {
            actionsEl.innerHTML = actions;
        }

        // 显示模态框
        const bsModal = new bootstrap.Modal(modal);
        bsModal.show();
    }

    /**
     * 批准需求
     */
    async approveRequirement(requirementId) {
        try {
            showLoading();
            const result = await api.approveRequirement(requirementId);

            if (result.success) {
                showNotification('需求已批准', 'success');
                await this.loadRequirements(); // 重新加载列表

                // 关闭可能打开的模态框
                const modal = bootstrap.Modal.getInstance(document.getElementById('requirementModal'));
                if (modal) modal.hide();
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('批准需求失败:', error);
            showNotification('批准需求失败: ' + error.message, 'danger');
        } finally {
            hideLoading();
        }
    }

    /**
     * 显示拒绝需求模态框
     */
    showRejectModal(requirementId) {
        this.currentRequirementId = requirementId;
        const rejectModal = document.getElementById('rejectModal');
        const reasonTextarea = document.getElementById('reject-reason');

        if (rejectModal && reasonTextarea) {
            reasonTextarea.value = '';
            const bsModal = new bootstrap.Modal(rejectModal);
            bsModal.show();
        }
    }

    /**
     * 确认拒绝需求
     */
    async confirmReject() {
        if (!this.currentRequirementId) return;

        const reasonTextarea = document.getElementById('reject-reason');
        const reason = reasonTextarea ? reasonTextarea.value.trim() : '';

        try {
            showLoading();
            const result = await api.rejectRequirement(this.currentRequirementId, reason);

            if (result.success) {
                showNotification('需求已拒绝', 'warning');
                await this.loadRequirements(); // 重新加载列表

                // 关闭模态框
                const rejectModal = bootstrap.Modal.getInstance(document.getElementById('rejectModal'));
                if (rejectModal) rejectModal.hide();

                const requirementModal = bootstrap.Modal.getInstance(document.getElementById('requirementModal'));
                if (requirementModal) requirementModal.hide();
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('拒绝需求失败:', error);
            showNotification('拒绝需求失败: ' + error.message, 'danger');
        } finally {
            hideLoading();
            this.currentRequirementId = null;
        }
    }

    /**
     * 批量批准需求
     */
    async batchApprove() {
        if (this.selectedRequirements.size === 0) {
            showNotification('请先选择需求', 'warning');
            return;
        }

        const requirementIds = Array.from(this.selectedRequirements);

        if (!confirm(`确定要批准选中的 ${requirementIds.length} 个需求吗？`)) {
            return;
        }

        try {
            showLoading();
            const result = await api.batchApproveRequirements(requirementIds);

            if (result.success) {
                const successCount = result.results.filter(r => r.success).length;
                const failCount = result.results.length - successCount;

                if (failCount === 0) {
                    showNotification(`成功批准 ${successCount} 个需求`, 'success');
                } else {
                    showNotification(`成功批准 ${successCount} 个需求，${failCount} 个失败`, 'warning');
                }

                this.clearSelection();
                await this.loadRequirements(); // 重新加载列表
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('批量批准失败:', error);
            showNotification('批量批准失败: ' + error.message, 'danger');
        } finally {
            hideLoading();
        }
    }

    /**
     * 批量拒绝需求
     */
    async batchReject() {
        if (this.selectedRequirements.size === 0) {
            showNotification('请先选择需求', 'warning');
            return;
        }

        const requirementIds = Array.from(this.selectedRequirements);
        const reason = prompt(`请输入拒绝原因（将应用于选中的 ${requirementIds.length} 个需求）：`);

        if (reason === null) return; // 用户取消

        try {
            showLoading();
            const result = await api.batchRejectRequirements(requirementIds, reason);

            if (result.success) {
                const successCount = result.results.filter(r => r.success).length;
                const failCount = result.results.length - successCount;

                if (failCount === 0) {
                    showNotification(`成功拒绝 ${successCount} 个需求`, 'warning');
                } else {
                    showNotification(`成功拒绝 ${successCount} 个需求，${failCount} 个失败`, 'warning');
                }

                this.clearSelection();
                await this.loadRequirements(); // 重新加载列表
            } else {
                throw new Error(result.error);
            }
        } catch (error) {
            console.error('批量拒绝失败:', error);
            showNotification('批量拒绝失败: ' + error.message, 'danger');
        } finally {
            hideLoading();
        }
    }

    // ============================
    // 工具方法
    // ============================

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
     * 初始化工具提示
     */
    initializeTooltips() {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[title]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl, {
                delay: { show: 500, hide: 100 }
            });
        });
    }
}

// 创建全局需求管理器实例
const requirementsManager = new RequirementsManager();

// 全局函数（供HTML调用）
function searchRequirements() {
    requirementsManager.filterAndRender();
}

function filterRequirements() {
    // 获取过滤条件
    requirementsManager.filters.status = document.getElementById('status-filter')?.value || '';
    requirementsManager.filters.priority = document.getElementById('priority-filter')?.value || '';
    requirementsManager.filters.type = document.getElementById('type-filter')?.value || '';

    requirementsManager.filterAndRender();
}

function refreshRequirements() {
    requirementsManager.loadRequirements();
}

function toggleSelectAll() {
    // 这个函数由事件监听器处理，这里保留是为了兼容性
}

function clearSelection() {
    requirementsManager.clearSelection();
}

function batchApprove() {
    requirementsManager.batchApprove();
}

function batchReject() {
    requirementsManager.batchReject();
}

function confirmReject() {
    requirementsManager.confirmReject();
}