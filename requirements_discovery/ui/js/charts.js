/**
 * Chart.js图表模块
 * 处理统计数据的可视化展示
 */

class ChartsManager {
    constructor() {
        this.charts = new Map(); // 存储Chart.js实例
        this.colors = {
            // 优先级颜色
            priority: {
                critical: '#dc3545',
                high: '#fd7e14',
                medium: '#198754',
                low: '#6c757d',
                backlog: '#e9ecef'
            },
            // 状态颜色
            status: {
                discovered: '#6c757d',
                analyzed: '#17a2b8',
                pending_approval: '#ffc107',
                approved: '#28a745',
                in_progress: '#007bff',
                completed: '#28a745',
                rejected: '#dc3545',
                on_hold: '#6c757d'
            },
            // 类型颜色
            type: {
                historical_data: '#3498db',
                realtime_data: '#e74c3c',
                fundamental_data: '#f39c12',
                technical_indicators: '#9b59b6',
                market_news: '#1abc9c',
                economic_data: '#34495e',
                alternative_data: '#95a5a6'
            }
        };

        // Chart.js默认配置
        Chart.defaults.font.family = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
        Chart.defaults.color = '#6c757d';
    }

    /**
     * 销毁指定图表
     */
    destroyChart(chartId) {
        if (this.charts.has(chartId)) {
            this.charts.get(chartId).destroy();
            this.charts.delete(chartId);
        }
    }

    /**
     * 销毁所有图表
     */
    destroyAllCharts() {
        this.charts.forEach(chart => chart.destroy());
        this.charts.clear();
    }

    /**
     * 创建优先级分布饼图
     */
    createPriorityChart(canvasId, data) {
        this.destroyChart(canvasId);

        const ctx = document.getElementById(canvasId);
        if (!ctx) {
            console.error(`Canvas元素未找到: ${canvasId}`);
            return null;
        }

        // 准备数据
        const labels = Object.keys(data).map(key => api.getPriorityText(key));
        const values = Object.values(data);
        const colors = Object.keys(data).map(key => this.colors.priority[key] || '#6c757d');

        const chart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 2,
                    borderColor: '#ffffff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true,
                            font: {
                                size: 12
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = ((context.parsed * 100) / total).toFixed(1);
                                return `${context.label}: ${context.parsed} (${percentage}%)`;
                            }
                        }
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    /**
     * 创建需求类型分布柱状图
     */
    createTypeChart(canvasId, data) {
        this.destroyChart(canvasId);

        const ctx = document.getElementById(canvasId);
        if (!ctx) {
            console.error(`Canvas元素未找到: ${canvasId}`);
            return null;
        }

        // 准备数据
        const labels = Object.keys(data).map(key => api.getTypeText(key));
        const values = Object.values(data);
        const colors = Object.keys(data).map(key => this.colors.type[key] || '#6c757d');

        const chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 1,
                    borderColor: colors.map(color => this.adjustBrightness(color, -20))
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1,
                            font: {
                                size: 11
                            }
                        },
                        grid: {
                            color: '#e9ecef'
                        }
                    },
                    x: {
                        ticks: {
                            font: {
                                size: 10
                            },
                            maxRotation: 45
                        },
                        grid: {
                            display: false
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                return context[0].label;
                            },
                            label: function(context) {
                                return `数量: ${context.parsed.y}`;
                            }
                        }
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    /**
     * 创建状态分布水平柱状图
     */
    createStatusChart(canvasId, data) {
        this.destroyChart(canvasId);

        const ctx = document.getElementById(canvasId);
        if (!ctx) {
            console.error(`Canvas元素未找到: ${canvasId}`);
            return null;
        }

        // 准备数据
        const labels = Object.keys(data).map(key => api.getStatusText(key));
        const values = Object.values(data);
        const colors = Object.keys(data).map(key => this.colors.status[key] || '#6c757d');

        const chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 1,
                    borderColor: colors.map(color => this.adjustBrightness(color, -20))
                }]
            },
            options: {
                indexAxis: 'y', // 水平柱状图
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1,
                            font: {
                                size: 11
                            }
                        },
                        grid: {
                            color: '#e9ecef'
                        }
                    },
                    y: {
                        ticks: {
                            font: {
                                size: 11
                            }
                        },
                        grid: {
                            display: false
                        }
                    }
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                return context[0].label;
                            },
                            label: function(context) {
                                return `数量: ${context.parsed.x}`;
                            }
                        }
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    /**
     * 创建工作量分析混合图表
     */
    createEffortChart(canvasId, requirements) {
        this.destroyChart(canvasId);

        const ctx = document.getElementById(canvasId);
        if (!ctx) {
            console.error(`Canvas元素未找到: ${canvasId}`);
            return null;
        }

        // 按优先级分组计算工作量
        const effortByPriority = {};
        const countByPriority = {};

        requirements.forEach(req => {
            const priority = req.priority;
            if (!effortByPriority[priority]) {
                effortByPriority[priority] = 0;
                countByPriority[priority] = 0;
            }
            effortByPriority[priority] += req.estimated_effort_hours || 0;
            countByPriority[priority]++;
        });

        const labels = Object.keys(effortByPriority).map(key => api.getPriorityText(key));
        const effortData = Object.values(effortByPriority);
        const countData = Object.values(countByPriority);
        const colors = Object.keys(effortByPriority).map(key => this.colors.priority[key] || '#6c757d');

        const chart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    type: 'bar',
                    label: '工作量(小时)',
                    data: effortData,
                    backgroundColor: colors.map(color => this.hexToRgba(color, 0.7)),
                    borderColor: colors,
                    borderWidth: 1,
                    yAxisID: 'y'
                }, {
                    type: 'line',
                    label: '需求数量',
                    data: countData,
                    borderColor: '#dc3545',
                    backgroundColor: '#dc3545',
                    borderWidth: 2,
                    fill: false,
                    yAxisID: 'y1'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false
                },
                scales: {
                    x: {
                        ticks: {
                            font: {
                                size: 11
                            }
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: '工作量(小时)'
                        },
                        ticks: {
                            font: {
                                size: 10
                            }
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: '需求数量'
                        },
                        ticks: {
                            font: {
                                size: 10
                            }
                        },
                        grid: {
                            drawOnChartArea: false
                        }
                    }
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            font: {
                                size: 11
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                return `${context[0].label}优先级`;
                            }
                        }
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    /**
     * 创建时间趋势线图
     */
    createTrendChart(canvasId, requirements, days = 30) {
        this.destroyChart(canvasId);

        const ctx = document.getElementById(canvasId);
        if (!ctx) {
            console.error(`Canvas元素未找到: ${canvasId}`);
            return null;
        }

        // 生成最近N天的日期
        const dates = [];
        const today = new Date();
        for (let i = days - 1; i >= 0; i--) {
            const date = new Date(today);
            date.setDate(date.getDate() - i);
            dates.push(date.toISOString().split('T')[0]);
        }

        // 按日期统计创建和完成的需求数量
        const createdCounts = new Array(days).fill(0);
        const completedCounts = new Array(days).fill(0);

        requirements.forEach(req => {
            const createdDate = new Date(req.created_at).toISOString().split('T')[0];
            const createdIndex = dates.indexOf(createdDate);
            if (createdIndex !== -1) {
                createdCounts[createdIndex]++;
            }

            if (req.status === 'completed' && req.updated_at) {
                const completedDate = new Date(req.updated_at).toISOString().split('T')[0];
                const completedIndex = dates.indexOf(completedDate);
                if (completedIndex !== -1) {
                    completedCounts[completedIndex]++;
                }
            }
        });

        const chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: dates.map(date => {
                    const d = new Date(date);
                    return `${d.getMonth() + 1}/${d.getDate()}`;
                }),
                datasets: [{
                    label: '新增需求',
                    data: createdCounts,
                    borderColor: '#007bff',
                    backgroundColor: this.hexToRgba('#007bff', 0.1),
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }, {
                    label: '完成需求',
                    data: completedCounts,
                    borderColor: '#28a745',
                    backgroundColor: this.hexToRgba('#28a745', 0.1),
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            stepSize: 1,
                            font: {
                                size: 10
                            }
                        },
                        grid: {
                            color: '#e9ecef'
                        }
                    },
                    x: {
                        ticks: {
                            font: {
                                size: 10
                            },
                            maxTicksLimit: 10
                        },
                        grid: {
                            color: '#e9ecef'
                        }
                    }
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            font: {
                                size: 11
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            title: function(context) {
                                const index = context[0].dataIndex;
                                return dates[index];
                            }
                        }
                    }
                }
            }
        });

        this.charts.set(canvasId, chart);
        return chart;
    }

    // ============================
    // 工具方法
    // ============================

    /**
     * 调整颜色亮度
     */
    adjustBrightness(hex, amount) {
        const usePound = hex[0] === '#';
        const col = usePound ? hex.slice(1) : hex;
        const num = parseInt(col, 16);
        let r = (num >> 16) + amount;
        let b = ((num >> 8) & 0x00FF) + amount;
        let g = (num & 0x0000FF) + amount;

        r = Math.max(Math.min(255, r), 0);
        g = Math.max(Math.min(255, g), 0);
        b = Math.max(Math.min(255, b), 0);

        return (usePound ? '#' : '') + (g | (b << 8) | (r << 16)).toString(16).padStart(6, '0');
    }

    /**
     * 十六进制颜色转RGBA
     */
    hexToRgba(hex, alpha = 1) {
        const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
        if (!result) return hex;

        const r = parseInt(result[1], 16);
        const g = parseInt(result[2], 16);
        const b = parseInt(result[3], 16);

        return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    }

    /**
     * 生成随机颜色
     */
    generateRandomColor() {
        const colors = [
            '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
            '#9966FF', '#FF9F40', '#C9CBCF', '#4BC0C0'
        ];
        return colors[Math.floor(Math.random() * colors.length)];
    }

    /**
     * 重新调整所有图表大小
     */
    resizeAllCharts() {
        this.charts.forEach(chart => {
            chart.resize();
        });
    }
}

// 创建全局图表管理器实例
const chartsManager = new ChartsManager();

// 监听窗口大小变化，重新调整图表
window.addEventListener('resize', () => {
    chartsManager.resizeAllCharts();
});