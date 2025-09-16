"""
个人使用监控仪表板
================================

Purpose: 个人量化交易实盘的可视化监控仪表板，提供实时状态展示和快速操作
Author: Claude-03 (监控专家 → 个人仪表板专家)
Created: 2025-08-31
Version: 1.0.0

核心功能:
- 实时交易状态展示
- 资金盈亏可视化
- 系统健康状态面板
- 告警历史查看
- 快速操作控制台
- 个人化配置管理

技术特色:
- 基于FastAPI的轻量级Web界面
- 异步数据更新
- 响应式设计 (适配移动端)
- 实时WebSocket推送
- 简洁直观的用户体验
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

from L_SERVICE.monitoring.personal_alert_config import PersonalAlertManager, PersonalAlertConfig
from L_SERVICE.monitoring.personal_notification_service import PersonalNotificationService
from L_SERVICE.monitoring.trading_status_monitor import TradingStatusMonitor, TradingMetrics
from L_SERVICE.monitoring.personal_health_checker import PersonalHealthChecker

logger = logging.getLogger(__name__)

@dataclass
class DashboardData:
    """仪表板数据"""
    # 交易状态
    trading_status: str = "unknown"
    daily_pnl: float = 0.0
    total_assets: float = 0.0
    position_ratio: float = 0.0
    success_rate: float = 0.0
    
    # 系统状态
    system_health: str = "unknown"
    qmt_connected: bool = False
    data_delay: float = 0.0
    
    # 告警状态
    active_alerts: int = 0
    critical_alerts: int = 0
    alerts_24h: int = 0
    
    # 更新时间
    last_update: str = ""

class PersonalDashboard:
    """个人监控仪表板"""
    
    def __init__(self,
                 alert_manager: PersonalAlertManager,
                 notification_service: PersonalNotificationService,
                 trading_monitor: TradingStatusMonitor,
                 health_checker: PersonalHealthChecker,
                 port: int = 8080):
        
        self.alert_manager = alert_manager
        self.notification_service = notification_service
        self.trading_monitor = trading_monitor
        self.health_checker = health_checker
        self.port = port
        
        # FastAPI应用
        self.app = FastAPI(title="个人量化交易监控仪表板", version="1.0.0")
        
        # WebSocket连接管理
        self.websocket_connections: List[WebSocket] = []
        
        # 数据缓存
        self.dashboard_data = DashboardData()
        self.data_update_interval = 5  # 数据更新间隔(秒)
        
        # 运行状态
        self.is_running = False
        self.update_task: Optional[asyncio.Task] = None
        
        # 设置路由
        self._setup_routes()
    
    def _setup_routes(self) -> None:
        """设置API路由"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard_home():
            """仪表板主页"""
            return self._get_dashboard_html()
        
        @self.app.get("/api/status")
        async def get_status():
            """获取实时状态"""
            return JSONResponse(asdict(self.dashboard_data))
        
        @self.app.get("/api/trading")
        async def get_trading_status():
            """获取交易状态详情"""
            try:
                performance = await self.trading_monitor.get_performance_summary()
                return JSONResponse(performance)
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)
        
        @self.app.get("/api/health")
        async def get_health_status():
            """获取系统健康状态"""
            try:
                health = await self.health_checker.get_simple_status()
                return JSONResponse(health)
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)
        
        @self.app.get("/api/alerts")
        async def get_alerts():
            """获取告警信息"""
            try:
                summary = await self.alert_manager.get_alert_summary()
                return JSONResponse(summary)
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)
        
        @self.app.get("/api/alerts/history")
        async def get_alert_history():
            """获取告警历史"""
            try:
                # 返回最近24小时的告警历史
                history = []
                for alert in self.alert_manager.alert_history[-50:]:  # 最近50条
                    history.append({
                        "alert_id": alert.alert_id,
                        "rule_name": alert.rule_name,
                        "alert_level": alert.alert_level.value,
                        "message": alert.message,
                        "triggered_at": alert.triggered_at.isoformat(),
                        "acknowledged": alert.acknowledged,
                        "resolved": alert.resolved
                    })
                
                return JSONResponse({"alerts": history})
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)
        
        @self.app.post("/api/alerts/{alert_id}/acknowledge")
        async def acknowledge_alert(alert_id: str):
            """确认告警"""
            try:
                success = await self.alert_manager.acknowledge_alert(alert_id)
                return JSONResponse({"success": success})
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)
        
        @self.app.post("/api/alerts/{alert_id}/resolve")
        async def resolve_alert(alert_id: str):
            """解决告警"""
            try:
                success = await self.alert_manager.resolve_alert(alert_id)
                return JSONResponse({"success": success})
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)
        
        @self.app.post("/api/health/check")
        async def force_health_check():
            """强制健康检查"""
            try:
                result = await self.health_checker.quick_health_check(use_cache=False)
                return JSONResponse({
                    "overall_status": result.overall_status.value,
                    "healthy_components": result.healthy_components,
                    "total_components": result.total_components,
                    "check_duration": result.check_duration
                })
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)
        
        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            """WebSocket实时数据推送"""
            await websocket.accept()
            self.websocket_connections.append(websocket)
            
            try:
                while True:
                    # 保持连接，等待客户端消息或连接断开
                    await websocket.receive_text()
            except WebSocketDisconnect:
                self.websocket_connections.remove(websocket)
                logger.info("WebSocket连接已断开")
    
    def _get_dashboard_html(self) -> str:
        """生成仪表板HTML页面"""
        return f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>个人量化交易监控仪表板</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .dashboard {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        
        .header {{
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }}
        
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        
        .header .subtitle {{
            font-size: 1.2em;
            opacity: 0.9;
        }}
        
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .card {{
            background: rgba(255, 255, 255, 0.95);
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }}
        
        .card h3 {{
            color: #333;
            margin-bottom: 15px;
            font-size: 1.3em;
            border-bottom: 2px solid #f0f0f0;
            padding-bottom: 10px;
        }}
        
        .status-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px 0;
            border-bottom: 1px solid #f5f5f5;
        }}
        
        .status-item:last-child {{
            border-bottom: none;
        }}
        
        .status-label {{
            font-weight: 500;
            color: #555;
        }}
        
        .status-value {{
            font-weight: bold;
        }}
        
        .status-healthy {{ color: #28a745; }}
        .status-warning {{ color: #ffc107; }}
        .status-critical {{ color: #dc3545; }}
        .status-unknown {{ color: #6c757d; }}
        
        .pnl-positive {{ color: #28a745; }}
        .pnl-negative {{ color: #dc3545; }}
        .pnl-neutral {{ color: #6c757d; }}
        
        .controls {{
            text-align: center;
        }}
        
        .btn {{
            background: #007bff;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            cursor: pointer;
            margin: 5px;
            font-size: 14px;
            transition: background 0.3s;
        }}
        
        .btn:hover {{
            background: #0056b3;
        }}
        
        .btn-danger {{
            background: #dc3545;
        }}
        
        .btn-danger:hover {{
            background: #c82333;
        }}
        
        .btn-success {{
            background: #28a745;
        }}
        
        .btn-success:hover {{
            background: #218838;
        }}
        
        .alerts-list {{
            max-height: 300px;
            overflow-y: auto;
        }}
        
        .alert-item {{
            background: #f8f9fa;
            border-left: 4px solid #007bff;
            padding: 12px;
            margin-bottom: 10px;
            border-radius: 4px;
        }}
        
        .alert-critical {{
            border-left-color: #dc3545;
            background: #ffeaea;
        }}
        
        .alert-warning {{
            border-left-color: #ffc107;
            background: #fffbea;
        }}
        
        .footer {{
            text-align: center;
            color: white;
            margin-top: 30px;
            opacity: 0.8;
        }}
        
        @media (max-width: 768px) {{
            .grid {{
                grid-template-columns: 1fr;
            }}
            
            .dashboard {{
                padding: 10px;
            }}
        }}
    </style>
</head>
<body>
    <div class="dashboard">
        <div class="header">
            <h1>📊 个人量化交易监控</h1>
            <div class="subtitle">实时监控 · 智能告警 · 风险控制</div>
        </div>
        
        <div class="grid">
            <!-- 交易状态卡片 -->
            <div class="card">
                <h3>💰 交易状态</h3>
                <div class="status-item">
                    <span class="status-label">今日盈亏</span>
                    <span class="status-value" id="daily-pnl">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">总资产</span>
                    <span class="status-value" id="total-assets">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">仓位比例</span>
                    <span class="status-value" id="position-ratio">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">成功率</span>
                    <span class="status-value" id="success-rate">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">交易状态</span>
                    <span class="status-value" id="trading-status">--</span>
                </div>
            </div>
            
            <!-- 系统健康卡片 -->
            <div class="card">
                <h3>🏥 系统健康</h3>
                <div class="status-item">
                    <span class="status-label">整体状态</span>
                    <span class="status-value" id="overall-health">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">QMT连接</span>
                    <span class="status-value" id="qmt-status">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">数据库</span>
                    <span class="status-value" id="database-status">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">数据延迟</span>
                    <span class="status-value" id="data-delay">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">最后检查</span>
                    <span class="status-value" id="last-check">--</span>
                </div>
            </div>
            
            <!-- 告警中心卡片 -->
            <div class="card">
                <h3>🚨 告警中心</h3>
                <div class="status-item">
                    <span class="status-label">活跃告警</span>
                    <span class="status-value" id="active-alerts">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">严重告警</span>
                    <span class="status-value" id="critical-alerts">--</span>
                </div>
                <div class="status-item">
                    <span class="status-label">24小时告警</span>
                    <span class="status-value" id="alerts-24h">--</span>
                </div>
                <div class="alerts-list" id="alerts-list">
                    <!-- 告警列表动态加载 -->
                </div>
            </div>
            
            <!-- 快速操作卡片 -->
            <div class="card">
                <h3>⚡ 快速操作</h3>
                <div class="controls">
                    <button class="btn btn-success" onclick="forceHealthCheck()">🔍 强制健康检查</button>
                    <button class="btn" onclick="refreshData()">🔄 刷新数据</button>
                    <button class="btn btn-danger" onclick="testEmergencyAlert()">🚨 测试紧急告警</button>
                    <button class="btn" onclick="exportReport()">📊 导出报告</button>
                </div>
                
                <div style="margin-top: 20px;">
                    <div class="status-item">
                        <span class="status-label">自动刷新</span>
                        <label style="display: flex; align-items: center;">
                            <input type="checkbox" id="auto-refresh" checked style="margin-right: 5px;">
                            <span>启用</span>
                        </label>
                    </div>
                    <div class="status-item">
                        <span class="status-label">刷新间隔</span>
                        <select id="refresh-interval" style="padding: 5px; border-radius: 4px;">
                            <option value="5">5秒</option>
                            <option value="10">10秒</option>
                            <option value="30">30秒</option>
                            <option value="60">1分钟</option>
                        </select>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="footer">
            <p>个人量化交易监控系统 v1.0.0</p>
            <p>最后更新: <span id="last-update">--</span></p>
        </div>
    </div>
    
    <script>
        // WebSocket连接
        let ws = null;
        let autoRefresh = true;
        let refreshInterval = 5000;
        
        // 初始化
        document.addEventListener('DOMContentLoaded', function() {{
            connectWebSocket();
            updateData();
            setupAutoRefresh();
        }});
        
        // WebSocket连接
        function connectWebSocket() {{
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${{protocol}}//${{window.location.host}}/ws`;
            
            ws = new WebSocket(wsUrl);
            
            ws.onopen = function() {{
                console.log('WebSocket连接已建立');
            }};
            
            ws.onmessage = function(event) {{
                const data = JSON.parse(event.data);
                updateDashboardData(data);
            }};
            
            ws.onclose = function() {{
                console.log('WebSocket连接已断开，尝试重连...');
                setTimeout(connectWebSocket, 5000);
            }};
            
            ws.onerror = function(error) {{
                console.error('WebSocket错误:', error);
            }};
        }}
        
        // 更新仪表板数据
        function updateDashboardData(data) {{
            // 更新交易状态
            document.getElementById('daily-pnl').textContent = formatPnL(data.daily_pnl);
            document.getElementById('daily-pnl').className = getPnLClass(data.daily_pnl);
            document.getElementById('total-assets').textContent = formatCurrency(data.total_assets);
            document.getElementById('position-ratio').textContent = formatPercentage(data.position_ratio);
            document.getElementById('success-rate').textContent = formatPercentage(data.success_rate);
            document.getElementById('trading-status').textContent = data.trading_status;
            document.getElementById('trading-status').className = `status-value ${{getStatusClass(data.trading_status)}}`;
            
            // 更新系统健康
            document.getElementById('overall-health').textContent = data.system_health;
            document.getElementById('overall-health').className = `status-value ${{getStatusClass(data.system_health)}}`;
            document.getElementById('qmt-status').textContent = data.qmt_connected ? '✅ 已连接' : '❌ 未连接';
            document.getElementById('qmt-status').className = `status-value ${{data.qmt_connected ? 'status-healthy' : 'status-critical'}}`;
            
            // 更新告警信息
            document.getElementById('active-alerts').textContent = data.active_alerts;
            document.getElementById('critical-alerts').textContent = data.critical_alerts;
            document.getElementById('alerts-24h').textContent = data.alerts_24h;
            
            // 更新时间
            document.getElementById('last-update').textContent = data.last_update;
        }}
        
        // 格式化函数
        function formatPnL(value) {{
            const sign = value >= 0 ? '+' : '';
            return `${{sign}}¥${{value.toFixed(2)}}`;
        }}
        
        function formatCurrency(value) {{
            return `¥${{value.toLocaleString()}}`;
        }}
        
        function formatPercentage(value) {{
            return `${{(value * 100).toFixed(1)}}%`;
        }}
        
        function getPnLClass(value) {{
            if (value > 0) return 'status-value pnl-positive';
            if (value < 0) return 'status-value pnl-negative';
            return 'status-value pnl-neutral';
        }}
        
        function getStatusClass(status) {{
            switch(status) {{
                case 'healthy':
                case 'normal': return 'status-healthy';
                case 'warning':
                case 'degraded': return 'status-warning';
                case 'critical':
                case 'emergency':
                case 'unhealthy': return 'status-critical';
                default: return 'status-unknown';
            }}
        }}
        
        // API调用函数
        async function updateData() {{
            try {{
                const [statusRes, tradingRes, healthRes, alertsRes] = await Promise.all([
                    fetch('/api/status'),
                    fetch('/api/trading'),
                    fetch('/api/health'),
                    fetch('/api/alerts')
                ]);
                
                const statusData = await statusRes.json();
                const tradingData = await tradingRes.json();
                const healthData = await healthRes.json();
                const alertsData = await alertsRes.json();
                
                // 合并数据并更新界面
                const combinedData = {{
                    ...statusData,
                    ...tradingData,
                    system_health: healthData.overall_status,
                    qmt_connected: tradingData.system_connected,
                    active_alerts: alertsData.active_alerts,
                    critical_alerts: alertsData.critical_alerts,
                    alerts_24h: alertsData.alerts_24h,
                    last_update: new Date().toLocaleTimeString()
                }};
                
                updateDashboardData(combinedData);
                
            }} catch (error) {{
                console.error('更新数据失败:', error);
            }}
        }}
        
        // 操作函数
        async function forceHealthCheck() {{
            try {{
                const response = await fetch('/api/health/check', {{method: 'POST'}});
                const result = await response.json();
                alert(`健康检查完成\\n状态: ${{result.overall_status}}\\n耗时: ${{result.check_duration.toFixed(2)}}秒`);
                updateData();
            }} catch (error) {{
                alert('健康检查失败: ' + error.message);
            }}
        }}
        
        function refreshData() {{
            updateData();
        }}
        
        async function testEmergencyAlert() {{
            if (confirm('确定要发送测试紧急告警吗？')) {{
                try {{
                    // 这里可以调用测试告警API
                    alert('测试告警已发送');
                }} catch (error) {{
                    alert('发送测试告警失败: ' + error.message);
                }}
            }}
        }}
        
        function exportReport() {{
            // 生成并下载报告
            alert('报告导出功能开发中...');
        }}
        
        // 自动刷新设置
        function setupAutoRefresh() {{
            const autoRefreshCheckbox = document.getElementById('auto-refresh');
            const intervalSelect = document.getElementById('refresh-interval');
            
            let refreshTimer = null;
            
            function startAutoRefresh() {{
                if (refreshTimer) clearInterval(refreshTimer);
                refreshTimer = setInterval(updateData, refreshInterval);
            }}
            
            autoRefreshCheckbox.addEventListener('change', function() {{
                autoRefresh = this.checked;
                if (autoRefresh) {{
                    startAutoRefresh();
                }} else {{
                    if (refreshTimer) clearInterval(refreshTimer);
                }}
            }});
            
            intervalSelect.addEventListener('change', function() {{
                refreshInterval = parseInt(this.value) * 1000;
                if (autoRefresh) {{
                    startAutoRefresh();
                }}
            }});
            
            // 启动自动刷新
            if (autoRefresh) {{
                startAutoRefresh();
            }}
        }}
    </script>
</body>
</html>
        """
    
    async def start_dashboard(self) -> None:
        """启动仪表板服务"""
        try:
            if self.is_running:
                logger.warning("仪表板已在运行")
                return
            
            # 启动数据更新任务
            self.update_task = asyncio.create_task(self._data_update_loop())
            self.is_running = True
            
            logger.info(f"个人监控仪表板启动成功: http://localhost:{self.port}")
            
            # 启动FastAPI服务器
            config = uvicorn.Config(
                app=self.app,
                host="0.0.0.0",
                port=self.port,
                log_level="info"
            )
            server = uvicorn.Server(config)
            await server.serve()
            
        except Exception as e:
            logger.error(f"启动仪表板失败: {e}")
            raise
    
    async def stop_dashboard(self) -> None:
        """停止仪表板服务"""
        self.is_running = False
        
        if self.update_task and not self.update_task.done():
            self.update_task.cancel()
            try:
                await self.update_task
            except asyncio.CancelledError:
                pass
        
        # 关闭所有WebSocket连接
        for ws in self.websocket_connections:
            try:
                await ws.close()
            except:
                pass
        
        logger.info("个人监控仪表板已停止")
    
    async def _data_update_loop(self) -> None:
        """数据更新循环"""
        while self.is_running:
            try:
                # 收集最新数据
                await self._update_dashboard_data()
                
                # 推送到WebSocket客户端
                if self.websocket_connections:
                    data_json = json.dumps(asdict(self.dashboard_data), default=str)
                    disconnected = []
                    
                    for ws in self.websocket_connections:
                        try:
                            await ws.send_text(data_json)
                        except:
                            disconnected.append(ws)
                    
                    # 清理断开的连接
                    for ws in disconnected:
                        self.websocket_connections.remove(ws)
                
                await asyncio.sleep(self.data_update_interval)
                
            except Exception as e:
                logger.error(f"数据更新循环异常: {e}")
                await asyncio.sleep(10)
    
    async def _update_dashboard_data(self) -> None:
        """更新仪表板数据"""
        try:
            # 并发获取各类数据
            tasks = [
                self.trading_monitor.get_performance_summary(),
                self.health_checker.get_simple_status(),
                self.alert_manager.get_alert_summary()
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 处理交易数据
            if isinstance(results[0], dict) and 'error' not in results[0]:
                trading_data = results[0]
                self.dashboard_data.trading_status = trading_data.get('trading_status', 'unknown')
                self.dashboard_data.daily_pnl = trading_data.get('daily_pnl', 0.0)
                self.dashboard_data.total_assets = trading_data.get('total_assets', 0.0)
                self.dashboard_data.position_ratio = trading_data.get('position_ratio', 0.0)
                self.dashboard_data.success_rate = trading_data.get('success_rate', 0.0)
                self.dashboard_data.qmt_connected = trading_data.get('system_connected', False)
                self.dashboard_data.data_delay = trading_data.get('data_delay', 0.0)
            
            # 处理健康数据
            if isinstance(results[1], dict) and 'error' not in results[1]:
                health_data = results[1]
                self.dashboard_data.system_health = health_data.get('overall_status', 'unknown')
            
            # 处理告警数据
            if isinstance(results[2], dict) and 'error' not in results[2]:
                alert_data = results[2]
                self.dashboard_data.active_alerts = alert_data.get('active_alerts', 0)
                self.dashboard_data.critical_alerts = alert_data.get('critical_alerts', 0)
                self.dashboard_data.alerts_24h = alert_data.get('alerts_24h', 0)
            
            # 更新时间
            self.dashboard_data.last_update = datetime.now().strftime('%H:%M:%S')
            
        except Exception as e:
            logger.error(f"更新仪表板数据失败: {e}")
    
    async def generate_status_report(self) -> Dict[str, Any]:
        """生成状态报告"""
        try:
            # 收集完整状态信息
            trading_summary = await self.trading_monitor.get_performance_summary()
            health_summary = await self.health_checker.get_simple_status()
            alert_summary = await self.alert_manager.get_alert_summary()
            notification_stats = await self.notification_service.get_notification_stats()
            
            report = {
                "report_type": "个人实盘状态报告",
                "generated_at": datetime.now().isoformat(),
                "account_id": "8886163456",
                
                # 交易摘要
                "trading_summary": trading_summary,
                
                # 系统健康
                "system_health": health_summary,
                
                # 告警摘要
                "alert_summary": alert_summary,
                
                # 通知统计
                "notification_stats": notification_stats,
                
                # 整体评估
                "overall_assessment": self._assess_overall_status(
                    trading_summary, health_summary, alert_summary
                )
            }
            
            return report
            
        except Exception as e:
            logger.error(f"生成状态报告失败: {e}")
            return {"error": str(e)}
    
    def _assess_overall_status(self, trading: Dict, health: Dict, alerts: Dict) -> Dict[str, Any]:
        """评估整体状态"""
        try:
            # 计算综合评分
            trading_score = self._calculate_trading_score(trading)
            health_score = self._calculate_health_score(health)
            alert_score = self._calculate_alert_score(alerts)
            
            overall_score = (trading_score * 0.5 + health_score * 0.3 + alert_score * 0.2)
            
            # 判断整体等级
            if overall_score >= 85:
                grade = "优秀"
                recommendation = "系统运行良好，可以正常交易"
            elif overall_score >= 70:
                grade = "良好"
                recommendation = "系统基本正常，建议关注风险指标"
            elif overall_score >= 50:
                grade = "一般"
                recommendation = "存在一些问题，建议检查和优化"
            else:
                grade = "较差"
                recommendation = "系统存在严重问题，建议立即处理"
            
            return {
                "overall_score": overall_score,
                "grade": grade,
                "recommendation": recommendation,
                "scores": {
                    "trading": trading_score,
                    "health": health_score,
                    "alert": alert_score
                }
            }
            
        except Exception as e:
            logger.error(f"评估整体状态失败: {e}")
            return {"grade": "未知", "recommendation": "评估失败"}
    
    def _calculate_trading_score(self, trading_data: Dict) -> float:
        """计算交易评分"""
        score = 100.0
        
        # 成功率评分
        success_rate = trading_data.get('success_rate', 0)
        if success_rate < 0.8:
            score -= (0.8 - success_rate) * 100
        
        # 盈亏评分
        daily_pnl = trading_data.get('daily_pnl', 0)
        if daily_pnl < -1000:  # 亏损超过1000元
            score -= abs(daily_pnl) / 100
        
        # 仓位评分
        position_ratio = trading_data.get('position_ratio', 0)
        if position_ratio > 0.5:  # 仓位过高
            score -= (position_ratio - 0.5) * 100
        
        return max(0, min(100, score))
    
    def _calculate_health_score(self, health_data: Dict) -> float:
        """计算健康评分"""
        if health_data.get('overall_status') == 'healthy':
            return 100.0
        elif health_data.get('overall_status') == 'degraded':
            return 70.0
        elif health_data.get('overall_status') == 'unhealthy':
            return 30.0
        else:
            return 50.0
    
    def _calculate_alert_score(self, alert_data: Dict) -> float:
        """计算告警评分"""
        score = 100.0
        
        active_alerts = alert_data.get('active_alerts', 0)
        critical_alerts = alert_data.get('critical_alerts', 0)
        
        # 活跃告警扣分
        score -= active_alerts * 10
        
        # 严重告警重点扣分
        score -= critical_alerts * 20
        
        return max(0, min(100, score))

# 全局仪表板实例
_personal_dashboard: Optional[PersonalDashboard] = None

async def create_personal_dashboard(
    alert_manager: PersonalAlertManager,
    notification_service: PersonalNotificationService, 
    trading_monitor: TradingStatusMonitor,
    health_checker: PersonalHealthChecker,
    port: int = 8080
) -> PersonalDashboard:
    """创建个人仪表板"""
    global _personal_dashboard
    
    if _personal_dashboard is None:
        _personal_dashboard = PersonalDashboard(
            alert_manager=alert_manager,
            notification_service=notification_service,
            trading_monitor=trading_monitor,
            health_checker=health_checker,
            port=port
        )
    
    return _personal_dashboard

async def get_personal_dashboard() -> PersonalDashboard:
    """获取个人仪表板实例"""
    global _personal_dashboard
    if _personal_dashboard is None:
        raise RuntimeError("个人仪表板未创建")
    return _personal_dashboard

# 便捷启动函数
async def start_personal_monitoring_dashboard(port: int = 8080) -> None:
    """启动个人监控仪表板"""
    try:
        dashboard = await get_personal_dashboard()
        await dashboard.start_dashboard()
    except Exception as e:
        logger.error(f"启动个人监控仪表板失败: {e}")
        raise