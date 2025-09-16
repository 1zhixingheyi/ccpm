"""
高级风险控制系统 - Phase 4-5 QMT实时交易+高价值分析双重实施

Version: v1.0 - Phase 4-5 双重实施版
Created: 2025-08-31
Purpose: 高级风险控制系统，为Phase 4-5提供全面的风险管理功能

Description:
    高级风险控制系统，提供多层次风险管理：
    - 实时风险监控和预警
    - 动态止损和止盈管理
    - 持仓集中度控制
    - 市场风险评估
    - 交易行为风险分析
    - 与QMT实时交易和高价值分析深度集成

Architecture: 五层架构 - L_SERVICE/risk_service
Dependencies: 
    - 统一交易接口 (L_SERVICE)
    - QMT实时交易客户端 (L_ADAPTER)
    - 高价值分析引擎 (L_SERVICE)
    - 实时数据服务 (L_SERVICE)
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any, Tuple
from decimal import Decimal
from enum import Enum
from dataclasses import dataclass, field

from pydantic import BaseModel, Field
import numpy as np
from statistics import mean, stdev

# 基础数据模型
class RiskLevel(str, Enum):
    """风险等级"""
    LOW = "low"           # 低风险
    MEDIUM = "medium"     # 中风险  
    HIGH = "high"         # 高风险
    CRITICAL = "critical" # 严重风险

class AlertType(str, Enum):
    """警报类型"""
    POSITION_LIMIT = "position_limit"         # 持仓限制
    DRAWDOWN_ALERT = "drawdown_alert"         # 回撤警报
    CONCENTRATION_RISK = "concentration_risk" # 集中度风险
    VOLATILITY_SPIKE = "volatility_spike"     # 波动率飙升
    MARGIN_CALL = "margin_call"              # 保证金不足
    STOP_LOSS_TRIGGER = "stop_loss_trigger"   # 止损触发
    LIQUIDITY_RISK = "liquidity_risk"        # 流动性风险

class RiskMetric(BaseModel):
    """风险指标"""
    metric_name: str
    current_value: float
    threshold_value: float
    risk_level: RiskLevel
    description: str
    timestamp: datetime = Field(default_factory=datetime.now)

class RiskAlert(BaseModel):
    """风险警报"""
    alert_id: str
    alert_type: AlertType
    risk_level: RiskLevel
    symbol: Optional[str] = None
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)
    created_time: datetime = Field(default_factory=datetime.now)
    acknowledged: bool = False
    resolved: bool = False

class PositionRisk(BaseModel):
    """持仓风险"""
    symbol: str
    current_position: int
    current_value: Decimal
    unrealized_pnl: Decimal
    unrealized_pnl_pct: float
    max_drawdown: float
    risk_score: float
    concentration_pct: float
    stop_loss_price: Optional[Decimal] = None
    take_profit_price: Optional[Decimal] = None

class PortfolioRisk(BaseModel):
    """组合风险"""
    total_value: Decimal
    total_unrealized_pnl: Decimal
    total_pnl_pct: float
    max_drawdown: float
    sharpe_ratio: Optional[float] = None
    var_1d: Optional[float] = None  # 1日风险价值
    concentration_risk: float
    liquidity_score: float
    beta_market: Optional[float] = None

@dataclass
class RiskLimits:
    """风险限制配置"""
    max_position_value: Decimal = Decimal("100000")      # 最大单仓价值
    max_portfolio_value: Decimal = Decimal("500000")     # 最大组合价值
    max_drawdown_pct: float = 0.10                       # 最大回撤比例
    max_concentration_pct: float = 0.30                  # 最大集中度比例
    max_daily_loss: Decimal = Decimal("10000")           # 最大日亏损
    min_liquidity_score: float = 0.6                     # 最小流动性评分
    max_volatility: float = 0.05                         # 最大波动率
    var_threshold: float = 0.05                          # VAR阈值

@dataclass
class DataResponse:
    """统一数据响应格式"""
    success: bool
    data: Any = None
    message: str = ""
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

class AdvancedRiskControlSystem:
    """高级风险控制系统 - Phase 4-5核心组件"""
    
    def __init__(self, account_id: str = "8886163456"):
        """初始化高级风险控制系统"""
        self.account_id = account_id
        self.logger = logging.getLogger(f"{__name__}.AdvancedRiskControlSystem")
        
        # 风险配置
        self.risk_limits = RiskLimits()
        self.risk_monitoring_enabled = True
        self.auto_stop_loss_enabled = True
        
        # 实时数据存储
        self.active_alerts: Dict[str, RiskAlert] = {}
        self.position_risks: Dict[str, PositionRisk] = {}
        self.historical_metrics: List[Dict[str, Any]] = []
        
        # 监控状态
        self.monitoring_tasks: List[asyncio.Task] = []
        self.last_risk_check: Optional[datetime] = None
        
        self.logger.info(f"高级风险控制系统初始化完成 - 账户: {account_id}")

    async def initialize(self) -> DataResponse:
        """初始化风险控制系统"""
        try:
            self.logger.info("初始化高级风险控制系统...")
            
            # 启动实时监控任务
            if self.risk_monitoring_enabled:
                await self.start_real_time_monitoring()
            
            self.logger.info("高级风险控制系统初始化成功")
            return DataResponse(True, message="风险控制系统初始化成功")
            
        except Exception as e:
            self.logger.error(f"风险控制系统初始化失败: {e}")
            return DataResponse(False, message=f"初始化失败: {e}")

    async def start_real_time_monitoring(self):
        """启动实时风险监控"""
        try:
            # 创建监控任务
            tasks = [
                asyncio.create_task(self._monitor_portfolio_risk()),
                asyncio.create_task(self._monitor_position_risks()),
                asyncio.create_task(self._monitor_market_volatility()),
                asyncio.create_task(self._monitor_liquidity_risk())
            ]
            
            self.monitoring_tasks.extend(tasks)
            self.logger.info("实时风险监控任务已启动")
            
        except Exception as e:
            self.logger.error(f"启动实时监控失败: {e}")

    async def _monitor_portfolio_risk(self):
        """监控组合风险"""
        while self.risk_monitoring_enabled:
            try:
                portfolio_risk = await self.calculate_portfolio_risk()
                if portfolio_risk.success:
                    await self._check_portfolio_limits(portfolio_risk.data)
                
                await asyncio.sleep(30)  # 30秒检查一次
                
            except Exception as e:
                self.logger.error(f"组合风险监控错误: {e}")
                await asyncio.sleep(60)

    async def _monitor_position_risks(self):
        """监控持仓风险"""
        while self.risk_monitoring_enabled:
            try:
                for symbol in self.position_risks.keys():
                    position_risk = await self.calculate_position_risk(symbol)
                    if position_risk.success:
                        await self._check_position_limits(position_risk.data)
                
                await asyncio.sleep(15)  # 15秒检查一次
                
            except Exception as e:
                self.logger.error(f"持仓风险监控错误: {e}")
                await asyncio.sleep(30)

    async def _monitor_market_volatility(self):
        """监控市场波动率"""
        while self.risk_monitoring_enabled:
            try:
                # 这里可以集成市场数据服务
                # 监控整体市场波动率变化
                await asyncio.sleep(300)  # 5分钟检查一次
                
            except Exception as e:
                self.logger.error(f"市场波动率监控错误: {e}")
                await asyncio.sleep(600)

    async def _monitor_liquidity_risk(self):
        """监控流动性风险"""
        while self.risk_monitoring_enabled:
            try:
                # 监控各持仓股票的流动性状况
                await asyncio.sleep(600)  # 10分钟检查一次
                
            except Exception as e:
                self.logger.error(f"流动性风险监控错误: {e}")
                await asyncio.sleep(1200)

    async def calculate_position_risk(self, symbol: str) -> DataResponse:
        """计算持仓风险"""
        try:
            # 这里需要从统一交易接口获取持仓信息
            # 暂时使用模拟数据
            
            # 获取当前价格和持仓信息
            current_price = Decimal("100.0")  # 需要从实时数据获取
            current_position = 1000  # 需要从持仓管理获取
            avg_cost = Decimal("95.0")  # 需要从持仓管理获取
            
            current_value = current_price * current_position
            unrealized_pnl = (current_price - avg_cost) * current_position
            unrealized_pnl_pct = float(unrealized_pnl / (avg_cost * current_position)) * 100
            
            # 计算最大回撤 (需要历史数据)
            max_drawdown = self._calculate_max_drawdown(symbol)
            
            # 计算风险评分
            risk_score = self._calculate_position_risk_score(
                unrealized_pnl_pct, max_drawdown, current_value
            )
            
            # 计算集中度
            # 需要从组合总价值计算
            total_portfolio_value = Decimal("200000")  # 需要实际计算
            concentration_pct = float(current_value / total_portfolio_value) * 100
            
            position_risk = PositionRisk(
                symbol=symbol,
                current_position=current_position,
                current_value=current_value,
                unrealized_pnl=unrealized_pnl,
                unrealized_pnl_pct=unrealized_pnl_pct,
                max_drawdown=max_drawdown,
                risk_score=risk_score,
                concentration_pct=concentration_pct,
                stop_loss_price=self._calculate_stop_loss_price(current_price, max_drawdown),
                take_profit_price=self._calculate_take_profit_price(current_price, unrealized_pnl_pct)
            )
            
            # 更新缓存
            self.position_risks[symbol] = position_risk
            
            return DataResponse(True, data=position_risk, message=f"持仓风险计算成功: {symbol}")
            
        except Exception as e:
            self.logger.error(f"计算持仓风险失败: {symbol} - {e}")
            return DataResponse(False, message=f"持仓风险计算失败: {e}")

    def _calculate_max_drawdown(self, symbol: str) -> float:
        """计算最大回撤"""
        # 这里需要历史价格数据来计算真实的最大回撤
        # 暂时返回模拟值
        return 0.05  # 5%回撤

    def _calculate_position_risk_score(self, pnl_pct: float, max_drawdown: float, position_value: Decimal) -> float:
        """计算持仓风险评分"""
        # 风险评分算法 (0-1, 越高越危险)
        pnl_risk = max(0, -pnl_pct / 20)  # 负收益风险
        drawdown_risk = max_drawdown / 0.2  # 回撤风险
        size_risk = min(float(position_value) / float(self.risk_limits.max_position_value), 1.0)  # 规模风险
        
        # 综合评分
        risk_score = (pnl_risk * 0.4 + drawdown_risk * 0.4 + size_risk * 0.2)
        return min(risk_score, 1.0)

    def _calculate_stop_loss_price(self, current_price: Decimal, max_drawdown: float) -> Decimal:
        """计算止损价格"""
        # 基于最大回撤的止损价格
        stop_loss_pct = min(max_drawdown * 1.5, 0.1)  # 最多10%止损
        return current_price * (1 - Decimal(str(stop_loss_pct)))

    def _calculate_take_profit_price(self, current_price: Decimal, unrealized_pnl_pct: float) -> Optional[Decimal]:
        """计算止盈价格"""
        if unrealized_pnl_pct > 0:
            # 如果已经盈利，设置保护性止盈
            take_profit_pct = max(unrealized_pnl_pct * 0.8 / 100, 0.05)  # 至少5%止盈
            return current_price * (1 + Decimal(str(take_profit_pct)))
        return None

    async def calculate_portfolio_risk(self) -> DataResponse:
        """计算组合风险"""
        try:
            # 聚合所有持仓风险
            total_value = sum(pos.current_value for pos in self.position_risks.values())
            total_unrealized_pnl = sum(pos.unrealized_pnl for pos in self.position_risks.values())
            
            if total_value > 0:
                total_pnl_pct = float(total_unrealized_pnl / total_value) * 100
            else:
                total_pnl_pct = 0.0
            
            # 计算组合最大回撤
            max_drawdown = max([pos.max_drawdown for pos in self.position_risks.values()] + [0.0])
            
            # 计算集中度风险
            concentration_risk = max([pos.concentration_pct for pos in self.position_risks.values()] + [0.0])
            
            # 计算流动性评分 (简化版)
            liquidity_score = 0.8  # 需要实际计算
            
            # 计算夏普比率 (需要历史数据)
            sharpe_ratio = self._calculate_sharpe_ratio()
            
            # 计算VAR (简化版)
            var_1d = self._calculate_var()
            
            portfolio_risk = PortfolioRisk(
                total_value=total_value,
                total_unrealized_pnl=total_unrealized_pnl,
                total_pnl_pct=total_pnl_pct,
                max_drawdown=max_drawdown,
                sharpe_ratio=sharpe_ratio,
                var_1d=var_1d,
                concentration_risk=concentration_risk,
                liquidity_score=liquidity_score
            )
            
            return DataResponse(True, data=portfolio_risk, message="组合风险计算成功")
            
        except Exception as e:
            self.logger.error(f"计算组合风险失败: {e}")
            return DataResponse(False, message=f"组合风险计算失败: {e}")

    def _calculate_sharpe_ratio(self) -> Optional[float]:
        """计算夏普比率"""
        # 需要历史收益率数据
        # 暂时返回模拟值
        return 1.2

    def _calculate_var(self) -> Optional[float]:
        """计算风险价值 (VAR)"""
        # 需要历史价格数据和波动率
        # 暂时返回模拟值
        return 0.02  # 2%的VAR

    async def _check_portfolio_limits(self, portfolio_risk: PortfolioRisk):
        """检查组合风险限制"""
        alerts = []
        
        # 检查总价值限制
        if portfolio_risk.total_value > self.risk_limits.max_portfolio_value:
            alerts.append(self._create_alert(
                AlertType.POSITION_LIMIT,
                RiskLevel.HIGH,
                None,
                f"组合总价值超限: {portfolio_risk.total_value} > {self.risk_limits.max_portfolio_value}"
            ))
        
        # 检查最大回撤
        if portfolio_risk.max_drawdown > self.risk_limits.max_drawdown_pct:
            alerts.append(self._create_alert(
                AlertType.DRAWDOWN_ALERT,
                RiskLevel.HIGH,
                None,
                f"组合最大回撤超限: {portfolio_risk.max_drawdown:.2%} > {self.risk_limits.max_drawdown_pct:.2%}"
            ))
        
        # 检查集中度风险
        if portfolio_risk.concentration_risk > self.risk_limits.max_concentration_pct * 100:
            alerts.append(self._create_alert(
                AlertType.CONCENTRATION_RISK,
                RiskLevel.MEDIUM,
                None,
                f"持仓集中度过高: {portfolio_risk.concentration_risk:.1f}% > {self.risk_limits.max_concentration_pct * 100:.1f}%"
            ))
        
        # 检查流动性风险
        if portfolio_risk.liquidity_score < self.risk_limits.min_liquidity_score:
            alerts.append(self._create_alert(
                AlertType.LIQUIDITY_RISK,
                RiskLevel.MEDIUM,
                None,
                f"流动性评分过低: {portfolio_risk.liquidity_score:.2f} < {self.risk_limits.min_liquidity_score:.2f}"
            ))
        
        # 处理警报
        for alert in alerts:
            await self._process_alert(alert)

    async def _check_position_limits(self, position_risk: PositionRisk):
        """检查持仓风险限制"""
        alerts = []
        
        # 检查单仓价值限制
        if position_risk.current_value > self.risk_limits.max_position_value:
            alerts.append(self._create_alert(
                AlertType.POSITION_LIMIT,
                RiskLevel.HIGH,
                position_risk.symbol,
                f"单仓价值超限: {position_risk.current_value} > {self.risk_limits.max_position_value}"
            ))
        
        # 检查持仓亏损
        if position_risk.unrealized_pnl_pct < -15:  # 亏损超过15%
            risk_level = RiskLevel.CRITICAL if position_risk.unrealized_pnl_pct < -25 else RiskLevel.HIGH
            alerts.append(self._create_alert(
                AlertType.STOP_LOSS_TRIGGER,
                risk_level,
                position_risk.symbol,
                f"持仓亏损严重: {position_risk.unrealized_pnl_pct:.1f}%"
            ))
        
        # 检查集中度
        if position_risk.concentration_pct > self.risk_limits.max_concentration_pct * 100:
            alerts.append(self._create_alert(
                AlertType.CONCENTRATION_RISK,
                RiskLevel.MEDIUM,
                position_risk.symbol,
                f"单仓集中度过高: {position_risk.concentration_pct:.1f}%"
            ))
        
        # 处理警报
        for alert in alerts:
            await self._process_alert(alert)

    def _create_alert(self, alert_type: AlertType, risk_level: RiskLevel, symbol: Optional[str], message: str) -> RiskAlert:
        """创建风险警报"""
        alert_id = f"{alert_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if symbol:
            alert_id += f"_{symbol}"
        
        return RiskAlert(
            alert_id=alert_id,
            alert_type=alert_type,
            risk_level=risk_level,
            symbol=symbol,
            message=message
        )

    async def _process_alert(self, alert: RiskAlert):
        """处理风险警报"""
        # 添加到活跃警报列表
        self.active_alerts[alert.alert_id] = alert
        
        # 记录日志
        log_level = {
            RiskLevel.LOW: logging.INFO,
            RiskLevel.MEDIUM: logging.WARNING,
            RiskLevel.HIGH: logging.ERROR,
            RiskLevel.CRITICAL: logging.CRITICAL
        }.get(alert.risk_level, logging.WARNING)
        
        self.logger.log(log_level, f"风险警报: {alert.message}")
        
        # 如果启用自动止损且是严重风险，执行自动操作
        if (self.auto_stop_loss_enabled and 
            alert.risk_level == RiskLevel.CRITICAL and 
            alert.alert_type == AlertType.STOP_LOSS_TRIGGER and
            alert.symbol):
            
            await self._execute_emergency_stop_loss(alert.symbol)

    async def _execute_emergency_stop_loss(self, symbol: str):
        """执行紧急止损"""
        try:
            self.logger.critical(f"执行紧急止损: {symbol}")
            
            # 这里需要集成统一交易接口执行止损
            # 暂时只记录日志
            self.logger.critical(f"紧急止损已触发: {symbol}")
            
        except Exception as e:
            self.logger.error(f"执行紧急止损失败: {symbol} - {e}")

    async def get_risk_report(self) -> DataResponse:
        """获取风险报告"""
        try:
            # 计算当前组合和持仓风险
            portfolio_risk_result = await self.calculate_portfolio_risk()
            
            risk_report = {
                "report_time": datetime.now(),
                "portfolio_risk": portfolio_risk_result.data.dict() if portfolio_risk_result.success else None,
                "position_risks": [pos.dict() for pos in self.position_risks.values()],
                "active_alerts": [alert.dict() for alert in self.active_alerts.values() if not alert.resolved],
                "risk_limits": {
                    "max_position_value": float(self.risk_limits.max_position_value),
                    "max_portfolio_value": float(self.risk_limits.max_portfolio_value),
                    "max_drawdown_pct": self.risk_limits.max_drawdown_pct,
                    "max_concentration_pct": self.risk_limits.max_concentration_pct
                },
                "system_status": {
                    "monitoring_enabled": self.risk_monitoring_enabled,
                    "auto_stop_loss_enabled": self.auto_stop_loss_enabled,
                    "last_check": self.last_risk_check.isoformat() if self.last_risk_check else None
                }
            }
            
            return DataResponse(True, data=risk_report, message="风险报告生成成功")
            
        except Exception as e:
            self.logger.error(f"生成风险报告失败: {e}")
            return DataResponse(False, message=f"生成风险报告失败: {e}")

    async def acknowledge_alert(self, alert_id: str) -> DataResponse:
        """确认风险警报"""
        try:
            if alert_id not in self.active_alerts:
                return DataResponse(False, message=f"警报 {alert_id} 不存在")
            
            self.active_alerts[alert_id].acknowledged = True
            self.logger.info(f"风险警报已确认: {alert_id}")
            
            return DataResponse(True, message=f"警报 {alert_id} 确认成功")
            
        except Exception as e:
            return DataResponse(False, message=f"确认警报失败: {e}")

    async def resolve_alert(self, alert_id: str) -> DataResponse:
        """解决风险警报"""
        try:
            if alert_id not in self.active_alerts:
                return DataResponse(False, message=f"警报 {alert_id} 不存在")
            
            self.active_alerts[alert_id].resolved = True
            self.logger.info(f"风险警报已解决: {alert_id}")
            
            return DataResponse(True, message=f"警报 {alert_id} 解决成功")
            
        except Exception as e:
            return DataResponse(False, message=f"解决警报失败: {e}")

    async def update_risk_limits(self, new_limits: Dict[str, Any]) -> DataResponse:
        """更新风险限制"""
        try:
            # 更新风险限制配置
            for key, value in new_limits.items():
                if hasattr(self.risk_limits, key):
                    if key.endswith('_value'):
                        setattr(self.risk_limits, key, Decimal(str(value)))
                    else:
                        setattr(self.risk_limits, key, value)
            
            self.logger.info(f"风险限制已更新: {new_limits}")
            return DataResponse(True, message="风险限制更新成功")
            
        except Exception as e:
            return DataResponse(False, message=f"更新风险限制失败: {e}")

    async def health_check(self) -> DataResponse:
        """健康检查"""
        try:
            health_status = {
                "system_status": "healthy",
                "monitoring_enabled": self.risk_monitoring_enabled,
                "active_monitoring_tasks": len([t for t in self.monitoring_tasks if not t.done()]),
                "active_alerts_count": len([a for a in self.active_alerts.values() if not a.resolved]),
                "critical_alerts_count": len([a for a in self.active_alerts.values() if not a.resolved and a.risk_level == RiskLevel.CRITICAL]),
                "positions_monitored": len(self.position_risks),
                "last_check": self.last_risk_check.isoformat() if self.last_risk_check else None
            }
            
            return DataResponse(True, data=health_status, message="风险控制系统运行正常")
            
        except Exception as e:
            return DataResponse(False, message=f"健康检查失败: {e}")

    async def stop_monitoring(self):
        """停止风险监控"""
        try:
            self.risk_monitoring_enabled = False
            
            # 取消所有监控任务
            for task in self.monitoring_tasks:
                if not task.done():
                    task.cancel()
            
            await asyncio.gather(*self.monitoring_tasks, return_exceptions=True)
            self.monitoring_tasks.clear()
            
            self.logger.info("风险监控已停止")
            
        except Exception as e:
            self.logger.error(f"停止风险监控失败: {e}")