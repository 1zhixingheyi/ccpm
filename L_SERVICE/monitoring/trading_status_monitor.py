"""
交易执行状态监控服务
================================

Purpose: 个人实盘交易执行状态的实时监控和异常检测
Author: Claude-03 (监控专家 → 交易状态监控专家)
Created: 2025-08-31
Version: 1.0.0

核心功能:
- QMT订单状态实时监控
- 交易执行异常检测
- 持仓变化监控
- 资金流水跟踪
- 策略运行状态监控
- 异常情况自动告警

监控维度:
- 订单层面: 委托、成交、撤单状态
- 持仓层面: 持仓量、市值、盈亏变化
- 资金层面: 可用资金、总资产、当日盈亏
- 策略层面: 策略运行状态、信号生成、执行延迟
- 系统层面: 连接状态、数据延迟、系统响应
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import time

from L_SERVICE.monitoring.personal_alert_config import PersonalAlertManager, PersonalAlertLevel
from L_SERVICE.monitoring.personal_notification_service import send_emergency_alert, send_info_notification

logger = logging.getLogger(__name__)

class TradingStatus(Enum):
    """交易状态枚举"""
    NORMAL = "normal"           # 正常交易
    WARNING = "warning"         # 警告状态
    RISK = "risk"              # 风险状态
    EMERGENCY = "emergency"     # 紧急状态
    STOPPED = "stopped"         # 停止交易

class OrderStatus(Enum):
    """订单状态"""
    PENDING = "pending"         # 待处理
    SUBMITTED = "submitted"     # 已提交
    PARTIAL = "partial"         # 部分成交
    FILLED = "filled"          # 全部成交
    CANCELLED = "cancelled"     # 已撤销
    REJECTED = "rejected"       # 被拒绝
    FAILED = "failed"          # 执行失败

@dataclass
class TradingMetrics:
    """交易指标数据"""
    # 时间戳
    timestamp: datetime = field(default_factory=datetime.now)
    
    # 资金指标
    total_assets: float = 0.0           # 总资产
    available_cash: float = 0.0         # 可用资金
    market_value: float = 0.0           # 持仓市值
    daily_pnl: float = 0.0              # 当日盈亏
    total_pnl: float = 0.0              # 总盈亏
    
    # 风险指标
    position_ratio: float = 0.0         # 仓位比例
    max_drawdown: float = 0.0           # 最大回撤
    current_drawdown: float = 0.0       # 当前回撤
    
    # 交易指标
    order_count_today: int = 0          # 今日委托数
    trade_count_today: int = 0          # 今日成交数
    success_rate: float = 0.0           # 订单成功率
    avg_execution_time: float = 0.0     # 平均执行时间
    
    # 系统指标
    qmt_connected: bool = False         # QMT连接状态
    data_delay_seconds: float = 0.0     # 数据延迟
    last_strategy_signal: Optional[datetime] = None  # 最后策略信号时间
    
    # 持仓详情
    positions: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # 订单详情
    active_orders: List[Dict[str, Any]] = field(default_factory=list)
    recent_trades: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class TradingAlert:
    """交易告警"""
    alert_type: str
    severity: PersonalAlertLevel
    message: str
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)

class TradingStatusMonitor:
    """交易状态监控器"""
    
    def __init__(self, alert_manager: PersonalAlertManager):
        self.alert_manager = alert_manager
        self.current_metrics = TradingMetrics()
        self.metrics_history: List[TradingMetrics] = []
        self.trading_status = TradingStatus.NORMAL
        
        # 监控配置
        self.check_interval = 10  # 检查间隔 (秒)
        self.history_retention_hours = 24
        self.max_history_records = 8640  # 24小时 * 60分钟 * 6次/分钟
        
        # 运行状态
        self.is_running = False
        self.monitoring_task: Optional[asyncio.Task] = None
        
        # 数据收集器 (模拟接口，实际应该连接QMT)
        self.data_collectors: Dict[str, Callable] = {}
        
        # 告警阈值 (可配置)
        self.alert_thresholds = {
            "max_daily_loss": 2000.0,
            "max_position_ratio": 0.3,
            "max_drawdown": 0.1,
            "min_success_rate": 0.8,
            "max_execution_time": 30.0,
            "max_data_delay": 60.0
        }
    
    async def initialize(self) -> bool:
        """初始化交易状态监控器"""
        try:
            logger.info("初始化交易状态监控器...")
            
            # 注册数据收集器
            await self._register_data_collectors()
            
            # 启动监控任务
            self.monitoring_task = asyncio.create_task(self._monitoring_loop())
            self.is_running = True
            
            logger.info("交易状态监控器初始化完成")
            return True
            
        except Exception as e:
            logger.error(f"交易状态监控器初始化失败: {e}")
            return False
    
    async def shutdown(self) -> None:
        """关闭交易状态监控器"""
        self.is_running = False
        
        if self.monitoring_task and not self.monitoring_task.done():
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        logger.info("交易状态监控器已关闭")
    
    async def _register_data_collectors(self) -> None:
        """注册数据收集器"""
        # 注册各种数据收集器
        self.data_collectors = {
            "account_info": self._collect_account_info,
            "position_info": self._collect_position_info,
            "order_info": self._collect_order_info,
            "trade_info": self._collect_trade_info,
            "system_status": self._collect_system_status,
            "strategy_status": self._collect_strategy_status
        }
    
    async def _monitoring_loop(self) -> None:
        """监控主循环"""
        while self.is_running:
            try:
                # 收集所有交易数据
                await self._collect_all_trading_data()
                
                # 分析交易状态
                await self._analyze_trading_status()
                
                # 检查告警条件
                alerts = await self._check_alert_conditions()
                
                # 处理告警
                if alerts:
                    await self._process_alerts(alerts)
                
                # 保存历史数据
                await self._save_metrics_history()
                
                # 等待下次检查
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                logger.error(f"监控循环异常: {e}")
                await asyncio.sleep(30)  # 异常时延长等待时间
    
    async def _collect_all_trading_data(self) -> None:
        """收集所有交易数据"""
        try:
            # 并发收集各类数据
            collection_tasks = []
            for collector_name, collector_func in self.data_collectors.items():
                task = asyncio.create_task(collector_func())
                collection_tasks.append((collector_name, task))
            
            # 等待所有数据收集完成
            for collector_name, task in collection_tasks:
                try:
                    data = await asyncio.wait_for(task, timeout=5.0)
                    await self._update_metrics_from_data(collector_name, data)
                except asyncio.TimeoutError:
                    logger.warning(f"数据收集超时: {collector_name}")
                except Exception as e:
                    logger.error(f"数据收集失败 {collector_name}: {e}")
            
        except Exception as e:
            logger.error(f"收集交易数据失败: {e}")
    
    async def _collect_account_info(self) -> Dict[str, Any]:
        """收集账户信息 (模拟QMT接口)"""
        # 实际实现中应该调用QMT API获取账户信息
        return {
            "total_assets": 98500.0,
            "available_cash": 65000.0,
            "market_value": 33500.0,
            "daily_pnl": -1500.0,
            "total_pnl": -1500.0,
            "account_id": "8886163456"
        }
    
    async def _collect_position_info(self) -> Dict[str, Any]:
        """收集持仓信息"""
        # 模拟持仓数据
        return {
            "positions": {
                "000001.SZ": {
                    "symbol": "000001.SZ",
                    "name": "平安银行",
                    "quantity": 1000,
                    "avg_price": 12.50,
                    "current_price": 12.35,
                    "market_value": 12350.0,
                    "pnl": -150.0,
                    "pnl_ratio": -0.012
                },
                "000002.SZ": {
                    "symbol": "000002.SZ", 
                    "name": "万科A",
                    "quantity": 2000,
                    "avg_price": 10.80,
                    "current_price": 10.75,
                    "market_value": 21500.0,
                    "pnl": -100.0,
                    "pnl_ratio": -0.0046
                }
            },
            "total_market_value": 33850.0,
            "total_pnl": -250.0
        }
    
    async def _collect_order_info(self) -> Dict[str, Any]:
        """收集订单信息"""
        # 模拟订单数据
        return {
            "active_orders": [
                {
                    "order_id": "20250831001",
                    "symbol": "000858.SZ",
                    "order_type": "buy",
                    "quantity": 1000,
                    "price": 8.50,
                    "status": OrderStatus.SUBMITTED.value,
                    "submit_time": datetime.now().isoformat()
                }
            ],
            "order_count_today": 3,
            "success_count_today": 2,
            "failed_count_today": 0,
            "cancel_count_today": 1
        }
    
    async def _collect_trade_info(self) -> Dict[str, Any]:
        """收集成交信息"""
        return {
            "recent_trades": [
                {
                    "trade_id": "T20250831001", 
                    "symbol": "000001.SZ",
                    "side": "sell",
                    "quantity": 500,
                    "price": 12.35,
                    "amount": 6175.0,
                    "trade_time": datetime.now().isoformat(),
                    "execution_time": 2.3  # 执行时间(秒)
                }
            ],
            "trade_count_today": 2,
            "total_volume_today": 25000.0,
            "avg_execution_time": 2.1
        }
    
    async def _collect_system_status(self) -> Dict[str, Any]:
        """收集系统状态"""
        return {
            "qmt_connected": True,
            "data_source_connected": True, 
            "last_heartbeat": datetime.now().isoformat(),
            "data_delay_seconds": 5.2,
            "system_cpu_usage": 15.6,
            "system_memory_usage": 45.2,
            "network_latency": 23.5
        }
    
    async def _collect_strategy_status(self) -> Dict[str, Any]:
        """收集策略状态"""
        return {
            "active_strategies": 2,
            "strategy_signals_today": 5,
            "last_signal_time": datetime.now().isoformat(),
            "strategy_errors": [],
            "signal_execution_lag": 1.8  # 信号到执行的延迟
        }
    
    async def _update_metrics_from_data(self, collector_name: str, data: Dict[str, Any]) -> None:
        """从收集的数据更新指标"""
        try:
            if collector_name == "account_info":
                self.current_metrics.total_assets = data.get('total_assets', 0.0)
                self.current_metrics.available_cash = data.get('available_cash', 0.0)
                self.current_metrics.market_value = data.get('market_value', 0.0)
                self.current_metrics.daily_pnl = data.get('daily_pnl', 0.0)
                self.current_metrics.total_pnl = data.get('total_pnl', 0.0)
                
                # 计算仓位比例
                if self.current_metrics.total_assets > 0:
                    self.current_metrics.position_ratio = self.current_metrics.market_value / self.current_metrics.total_assets
                
            elif collector_name == "position_info":
                self.current_metrics.positions = data.get('positions', {})
                
            elif collector_name == "order_info":
                self.current_metrics.active_orders = data.get('active_orders', [])
                self.current_metrics.order_count_today = data.get('order_count_today', 0)
                
                # 计算成功率
                success_count = data.get('success_count_today', 0)
                total_count = success_count + data.get('failed_count_today', 0) + data.get('cancel_count_today', 0)
                if total_count > 0:
                    self.current_metrics.success_rate = success_count / total_count
                
            elif collector_name == "trade_info":
                self.current_metrics.recent_trades = data.get('recent_trades', [])
                self.current_metrics.trade_count_today = data.get('trade_count_today', 0)
                self.current_metrics.avg_execution_time = data.get('avg_execution_time', 0.0)
                
            elif collector_name == "system_status":
                self.current_metrics.qmt_connected = data.get('qmt_connected', False)
                self.current_metrics.data_delay_seconds = data.get('data_delay_seconds', 0.0)
                
            elif collector_name == "strategy_status":
                last_signal_str = data.get('last_signal_time')
                if last_signal_str:
                    self.current_metrics.last_strategy_signal = datetime.fromisoformat(last_signal_str.replace('Z', '+00:00'))
            
            # 更新时间戳
            self.current_metrics.timestamp = datetime.now()
            
        except Exception as e:
            logger.error(f"更新指标数据失败 {collector_name}: {e}")
    
    async def _analyze_trading_status(self) -> None:
        """分析当前交易状态"""
        try:
            # 计算当前回撤
            if self.metrics_history:
                peak_assets = max(m.total_assets for m in self.metrics_history[-100:])  # 最近100个记录的峰值
                if peak_assets > 0:
                    self.current_metrics.current_drawdown = (peak_assets - self.current_metrics.total_assets) / peak_assets
            
            # 更新最大回撤
            self.current_metrics.max_drawdown = max(
                self.current_metrics.max_drawdown,
                self.current_metrics.current_drawdown
            )
            
            # 判断交易状态
            old_status = self.trading_status
            
            # 紧急状态检查
            if (self.current_metrics.current_drawdown > self.alert_thresholds["max_drawdown"] or
                self.current_metrics.daily_pnl < -self.alert_thresholds["max_daily_loss"] or
                not self.current_metrics.qmt_connected):
                self.trading_status = TradingStatus.EMERGENCY
                
            # 风险状态检查
            elif (self.current_metrics.current_drawdown > self.alert_thresholds["max_drawdown"] * 0.8 or
                  self.current_metrics.daily_pnl < -self.alert_thresholds["max_daily_loss"] * 0.8 or
                  self.current_metrics.position_ratio > self.alert_thresholds["max_position_ratio"]):
                self.trading_status = TradingStatus.RISK
                
            # 警告状态检查
            elif (self.current_metrics.success_rate < self.alert_thresholds["min_success_rate"] or
                  self.current_metrics.avg_execution_time > self.alert_thresholds["max_execution_time"] or
                  self.current_metrics.data_delay_seconds > self.alert_thresholds["max_data_delay"]):
                self.trading_status = TradingStatus.WARNING
                
            else:
                self.trading_status = TradingStatus.NORMAL
            
            # 状态变化通知
            if old_status != self.trading_status:
                await self._notify_status_change(old_status, self.trading_status)
                
        except Exception as e:
            logger.error(f"分析交易状态失败: {e}")
    
    async def _check_alert_conditions(self) -> List[TradingAlert]:
        """检查告警条件"""
        alerts = []
        
        try:
            # 1. 资金安全告警
            if self.current_metrics.daily_pnl < -self.alert_thresholds["max_daily_loss"]:
                alerts.append(TradingAlert(
                    alert_type="daily_loss_exceeded",
                    severity=PersonalAlertLevel.CRITICAL,
                    message=f"今日亏损超限: {self.current_metrics.daily_pnl:.2f}元",
                    data={"daily_pnl": self.current_metrics.daily_pnl}
                ))
            
            # 2. 回撤告警
            if self.current_metrics.current_drawdown > self.alert_thresholds["max_drawdown"]:
                alerts.append(TradingAlert(
                    alert_type="max_drawdown_exceeded",
                    severity=PersonalAlertLevel.EMERGENCY,
                    message=f"最大回撤超限: {self.current_metrics.current_drawdown:.2%}",
                    data={"current_drawdown": self.current_metrics.current_drawdown}
                ))
            
            # 3. 仓位告警
            if self.current_metrics.position_ratio > self.alert_thresholds["max_position_ratio"]:
                alerts.append(TradingAlert(
                    alert_type="high_position_ratio",
                    severity=PersonalAlertLevel.WARNING,
                    message=f"仓位比例过高: {self.current_metrics.position_ratio:.2%}",
                    data={"position_ratio": self.current_metrics.position_ratio}
                ))
            
            # 4. 订单执行告警
            failed_orders = [order for order in self.current_metrics.active_orders 
                           if order.get('status') in [OrderStatus.FAILED.value, OrderStatus.REJECTED.value]]
            
            if failed_orders:
                alerts.append(TradingAlert(
                    alert_type="order_execution_failed",
                    severity=PersonalAlertLevel.CRITICAL,
                    message=f"发现 {len(failed_orders)} 个失败订单",
                    data={"failed_orders": failed_orders}
                ))
            
            # 5. 系统连接告警
            if not self.current_metrics.qmt_connected:
                alerts.append(TradingAlert(
                    alert_type="system_disconnected",
                    severity=PersonalAlertLevel.EMERGENCY,
                    message="QMT交易系统连接中断",
                    data={"qmt_connected": False}
                ))
            
            # 6. 数据延迟告警
            if self.current_metrics.data_delay_seconds > self.alert_thresholds["max_data_delay"]:
                alerts.append(TradingAlert(
                    alert_type="data_delay_high",
                    severity=PersonalAlertLevel.WARNING,
                    message=f"行情数据延迟: {self.current_metrics.data_delay_seconds:.1f}秒",
                    data={"data_delay": self.current_metrics.data_delay_seconds}
                ))
            
            # 7. 策略异常告警
            if self.current_metrics.last_strategy_signal:
                signal_age = datetime.now() - self.current_metrics.last_strategy_signal
                if signal_age > timedelta(minutes=30):  # 30分钟无信号
                    alerts.append(TradingAlert(
                        alert_type="strategy_signal_timeout",
                        severity=PersonalAlertLevel.WARNING,
                        message=f"策略信号超时: {signal_age.total_seconds()/60:.1f}分钟",
                        data={"signal_age_minutes": signal_age.total_seconds()/60}
                    ))
            
        except Exception as e:
            logger.error(f"检查告警条件失败: {e}")
        
        return alerts
    
    async def _process_alerts(self, alerts: List[TradingAlert]) -> None:
        """处理告警"""
        for alert in alerts:
            try:
                # 转换为PersonalTradingAlert格式
                personal_alert_data = {
                    "daily_pnl": self.current_metrics.daily_pnl,
                    "position_ratio": self.current_metrics.position_ratio,
                    "drawdown": self.current_metrics.current_drawdown,
                    "qmt_connected": self.current_metrics.qmt_connected,
                    "data_delay_seconds": self.current_metrics.data_delay_seconds,
                    **alert.data
                }
                
                # 使用告警管理器检查和发送告警
                triggered_alerts = await self.alert_manager.check_trading_status(personal_alert_data)
                
                logger.info(f"处理告警: {alert.alert_type}, 触发 {len(triggered_alerts)} 个通知")
                
            except Exception as e:
                logger.error(f"处理告警失败 {alert.alert_type}: {e}")
    
    async def _notify_status_change(self, old_status: TradingStatus, new_status: TradingStatus) -> None:
        """通知状态变化"""
        try:
            status_messages = {
                TradingStatus.NORMAL: "交易状态正常",
                TradingStatus.WARNING: "交易状态警告",
                TradingStatus.RISK: "交易状态风险",
                TradingStatus.EMERGENCY: "交易状态紧急",
                TradingStatus.STOPPED: "交易已停止"
            }
            
            message = f"交易状态变化: {status_messages[old_status]} → {status_messages[new_status]}"
            
            if new_status == TradingStatus.EMERGENCY:
                await send_emergency_alert(message, self.current_metrics.__dict__)
            else:
                await send_info_notification(message)
                
        except Exception as e:
            logger.error(f"状态变化通知失败: {e}")
    
    async def _save_metrics_history(self) -> None:
        """保存指标历史"""
        try:
            # 添加当前指标到历史
            self.metrics_history.append(self.current_metrics)
            
            # 限制历史记录数量
            if len(self.metrics_history) > self.max_history_records:
                self.metrics_history = self.metrics_history[-self.max_history_records:]
            
            # 清理过期记录
            cutoff_time = datetime.now() - timedelta(hours=self.history_retention_hours)
            self.metrics_history = [m for m in self.metrics_history if m.timestamp > cutoff_time]
            
        except Exception as e:
            logger.error(f"保存指标历史失败: {e}")
    
    async def get_current_metrics(self) -> TradingMetrics:
        """获取当前指标"""
        return self.current_metrics
    
    async def get_trading_status(self) -> TradingStatus:
        """获取当前交易状态"""
        return self.trading_status
    
    async def get_metrics_history(self, hours: int = 1) -> List[TradingMetrics]:
        """获取指标历史"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [m for m in self.metrics_history if m.timestamp > cutoff_time]
    
    async def get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        try:
            # 计算今日统计
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_metrics = [m for m in self.metrics_history if m.timestamp > today_start]
            
            if not today_metrics:
                return {"error": "无今日数据"}
            
            # 计算统计指标
            total_trades = max(m.trade_count_today for m in today_metrics) if today_metrics else 0
            avg_execution_time = sum(m.avg_execution_time for m in today_metrics) / len(today_metrics) if today_metrics else 0
            
            return {
                "trading_status": self.trading_status.value,
                "daily_pnl": self.current_metrics.daily_pnl,
                "position_ratio": self.current_metrics.position_ratio,
                "current_drawdown": self.current_metrics.current_drawdown,
                "success_rate": self.current_metrics.success_rate,
                "total_trades_today": total_trades,
                "avg_execution_time": avg_execution_time,
                "system_connected": self.current_metrics.qmt_connected,
                "data_delay": self.current_metrics.data_delay_seconds,
                "active_positions": len(self.current_metrics.positions),
                "active_orders": len(self.current_metrics.active_orders),
                "last_update": self.current_metrics.timestamp.isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取性能摘要失败: {e}")
            return {"error": str(e)}
    
    def update_alert_thresholds(self, new_thresholds: Dict[str, float]) -> bool:
        """更新告警阈值"""
        try:
            for key, value in new_thresholds.items():
                if key in self.alert_thresholds:
                    self.alert_thresholds[key] = value
            
            logger.info("告警阈值已更新")
            return True
            
        except Exception as e:
            logger.error(f"更新告警阈值失败: {e}")
            return False
    
    async def force_check(self) -> Dict[str, Any]:
        """强制执行一次完整检查"""
        try:
            logger.info("开始强制检查...")
            
            # 收集数据
            await self._collect_all_trading_data()
            
            # 分析状态
            await self._analyze_trading_status()
            
            # 检查告警
            alerts = await self._check_alert_conditions()
            
            # 生成报告
            report = {
                "check_time": datetime.now().isoformat(),
                "trading_status": self.trading_status.value,
                "metrics": {
                    "daily_pnl": self.current_metrics.daily_pnl,
                    "position_ratio": self.current_metrics.position_ratio,
                    "current_drawdown": self.current_metrics.current_drawdown,
                    "success_rate": self.current_metrics.success_rate,
                    "qmt_connected": self.current_metrics.qmt_connected
                },
                "alerts_found": len(alerts),
                "alert_details": [
                    {
                        "type": alert.alert_type,
                        "severity": alert.severity.value,
                        "message": alert.message
                    } for alert in alerts
                ]
            }
            
            logger.info(f"强制检查完成，发现 {len(alerts)} 个告警")
            return report
            
        except Exception as e:
            logger.error(f"强制检查失败: {e}")
            return {"error": str(e)}

# 全局交易状态监控器
_trading_monitor: Optional[TradingStatusMonitor] = None

async def initialize_trading_monitor(alert_manager: PersonalAlertManager) -> TradingStatusMonitor:
    """初始化交易状态监控器"""
    global _trading_monitor
    
    if _trading_monitor is None:
        _trading_monitor = TradingStatusMonitor(alert_manager)
        await _trading_monitor.initialize()
    
    return _trading_monitor

async def get_trading_monitor() -> TradingStatusMonitor:
    """获取交易状态监控器实例"""
    global _trading_monitor
    if _trading_monitor is None:
        raise RuntimeError("交易状态监控器未初始化")
    return _trading_monitor

# 便捷函数
async def get_current_trading_status() -> Dict[str, Any]:
    """获取当前交易状态"""
    monitor = await get_trading_monitor()
    return await monitor.get_performance_summary()

async def force_trading_check() -> Dict[str, Any]:
    """强制执行交易检查"""
    monitor = await get_trading_monitor() 
    return await monitor.force_check()