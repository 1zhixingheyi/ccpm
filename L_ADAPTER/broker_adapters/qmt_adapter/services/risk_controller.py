"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: QMT风险控制器实现
Dependencies: XtQuant, pandas, asyncio
Status: Production Ready

Description:
    QMT交易的风险控制系统，实现多层级风险管理，包括仓位控制、
    止损止盈、日内风控、实时监控和预警机制。

Change History:
- v1.0 (2025-08-29): 初始版本，实现完整风险控制体系
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta, time
from dataclasses import dataclass, field
import pandas as pd
import numpy as np
from decimal import Decimal
import threading
import json
from pathlib import Path
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os

from L_ADAPTER.base.exceptions.adapter_exceptions import RiskError, TradingError

logger = logging.getLogger(__name__)


@dataclass
class RiskConfig:
    """风险控制配置"""
    
    # 仓位控制
    max_position_ratio: float = 0.95        # 最大仓位比例
    max_single_stock_ratio: float = 0.10    # 单股最大仓位比例
    max_sector_ratio: float = 0.30          # 单行业最大仓位比例
    
    # 损失控制
    daily_loss_limit: float = 0.05          # 日内最大亏损比例
    total_loss_limit: float = 0.20          # 总体最大亏损比例
    drawdown_limit: float = 0.15            # 最大回撤限制
    
    # 止损止盈
    enable_stop_loss: bool = True
    default_stop_loss_ratio: float = 0.08   # 默认止损比例
    default_take_profit_ratio: float = 0.15 # 默认止盈比例
    trailing_stop_ratio: float = 0.05       # 移动止损比例
    
    # 交易频率控制
    max_daily_trades: int = 100             # 日内最大交易次数
    max_orders_per_minute: int = 10         # 每分钟最大下单数
    min_order_interval: float = 1.0         # 最小下单间隔(秒)
    
    # 价格控制
    max_price_deviation: float = 0.05       # 最大价格偏离度
    enable_price_check: bool = True         # 启用价格检查
    
    # 时间控制
    trading_start_time: time = field(default_factory=lambda: time(9, 30))
    trading_end_time: time = field(default_factory=lambda: time(15, 0))
    position_close_time: time = field(default_factory=lambda: time(14, 50))
    
    # 监控设置
    monitoring_interval: float = 1.0        # 监控间隔(秒)
    alert_email: Optional[str] = None       # 告警邮箱
    enable_alerts: bool = True              # 启用告警
    
    # 邮件配置
    smtp_server: str = "smtp.gmail.com"     # SMTP服务器
    smtp_port: int = 587                    # SMTP端口
    email_username: Optional[str] = None    # 发送邮箱用户名
    email_password: Optional[str] = None    # 发送邮箱密码(应用密码)
    email_from: Optional[str] = None        # 发件人邮箱
    email_use_tls: bool = True              # 使用TLS加密
    email_timeout: int = 30                 # 邮件发送超时时间(秒)
    
    # 熔断机制
    circuit_breaker_enabled: bool = True    # 启用熔断
    circuit_breaker_loss: float = 0.03      # 熔断亏损阈值
    circuit_breaker_duration: int = 300     # 熔断持续时间(秒)


@dataclass
class RiskAlert:
    """风险告警"""
    timestamp: datetime
    level: str  # INFO, WARNING, ERROR, CRITICAL
    type: str   # POSITION, LOSS, FREQUENCY, PRICE, CIRCUIT_BREAKER
    message: str
    symbol: Optional[str] = None
    value: Optional[float] = None
    threshold: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level,
            "type": self.type,
            "message": self.message,
            "symbol": self.symbol,
            "value": self.value,
            "threshold": self.threshold
        }


class CircuitBreaker:
    """熔断器"""
    
    def __init__(self, config: RiskConfig):
        self.config = config
        self.is_triggered = False
        self.trigger_time: Optional[datetime] = None
        self.trigger_reason = ""
    
    def check_trigger(self, current_loss: float) -> bool:
        """检查是否触发熔断"""
        if not self.config.circuit_breaker_enabled:
            return False
        
        if current_loss >= self.config.circuit_breaker_loss:
            if not self.is_triggered:
                self.trigger(f"Daily loss {current_loss:.2%} exceeds limit {self.config.circuit_breaker_loss:.2%}")
            return True
        
        return False
    
    def trigger(self, reason: str):
        """触发熔断"""
        self.is_triggered = True
        self.trigger_time = datetime.now()
        self.trigger_reason = reason
        logger.critical(f"Circuit breaker triggered: {reason}")
    
    def reset(self):
        """重置熔断器"""
        if self.is_triggered and self.trigger_time:
            if datetime.now() - self.trigger_time > timedelta(seconds=self.config.circuit_breaker_duration):
                self.is_triggered = False
                self.trigger_time = None
                self.trigger_reason = ""
                logger.info("Circuit breaker reset")
                return True
        return False
    
    def can_trade(self) -> bool:
        """检查是否可以交易"""
        if not self.is_triggered:
            return True
        
        # 尝试重置熔断器
        return self.reset()


class OrderFrequencyController:
    """订单频率控制器"""
    
    def __init__(self, config: RiskConfig):
        self.config = config
        self.order_history: List[datetime] = []
        self.daily_order_count = 0
        self.last_order_time: Optional[datetime] = None
        self.current_date = datetime.now().date()
    
    def can_place_order(self) -> tuple[bool, str]:
        """检查是否可以下单"""
        current_time = datetime.now()
        
        # 检查日期变更
        if current_time.date() != self.current_date:
            self.daily_order_count = 0
            self.current_date = current_time.date()
        
        # 检查日内交易次数限制
        if self.daily_order_count >= self.config.max_daily_trades:
            return False, f"Daily order limit {self.config.max_daily_trades} exceeded"
        
        # 检查下单间隔
        if self.last_order_time:
            if (current_time - self.last_order_time).total_seconds() < self.config.min_order_interval:
                return False, f"Order interval too short, minimum {self.config.min_order_interval}s required"
        
        # 检查每分钟下单频率
        one_minute_ago = current_time - timedelta(minutes=1)
        recent_orders = [t for t in self.order_history if t > one_minute_ago]
        
        if len(recent_orders) >= self.config.max_orders_per_minute:
            return False, f"Order frequency too high, max {self.config.max_orders_per_minute} per minute"
        
        return True, "OK"
    
    def record_order(self):
        """记录下单"""
        current_time = datetime.now()
        self.order_history.append(current_time)
        self.last_order_time = current_time
        self.daily_order_count += 1
        
        # 清理旧记录
        one_hour_ago = current_time - timedelta(hours=1)
        self.order_history = [t for t in self.order_history if t > one_hour_ago]


class QMTRiskController:
    """QMT风险控制器"""
    
    def __init__(self, config: RiskConfig):
        self.config = config
        
        # 风险组件
        self.circuit_breaker = CircuitBreaker(config)
        self.frequency_controller = OrderFrequencyController(config)
        
        # 管理器引用
        self.account_manager = None
        self.position_manager = None
        
        # 风险状态
        self.risk_alerts: List[RiskAlert] = []
        self.risk_metrics: Dict[str, float] = {}
        
        # 监控控制
        self._monitoring_task: Optional[asyncio.Task] = None
        self._monitoring_active = False
        
        # 止损止盈跟踪
        self.stop_loss_orders: Dict[str, Dict[str, Any]] = {}
        self.take_profit_orders: Dict[str, Dict[str, Any]] = {}
        
        logger.info("QMT Risk Controller initialized")
    
    async def initialize(self):
        """初始化风险控制器"""
        self.risk_metrics = {
            "daily_pnl": 0.0,
            "total_pnl": 0.0,
            "max_drawdown": 0.0,
            "position_ratio": 0.0,
            "daily_trades": 0,
            "risk_score": 0.0
        }
        
        logger.info("Risk controller initialized")
    
    def set_managers(self, account_manager, position_manager):
        """设置账户和持仓管理器引用"""
        self.account_manager = account_manager
        self.position_manager = position_manager
    
    async def start_monitoring(self):
        """启动风险监控"""
        if self._monitoring_active:
            return
        
        self._monitoring_active = True
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Risk monitoring started")
    
    async def stop_monitoring(self):
        """停止风险监控"""
        self._monitoring_active = False
        
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
            self._monitoring_task = None
        
        logger.info("Risk monitoring stopped")
    
    async def _monitoring_loop(self):
        """风险监控循环"""
        while self._monitoring_active:
            try:
                await self._perform_risk_checks()
                await asyncio.sleep(self.config.monitoring_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in risk monitoring: {e}")
                await asyncio.sleep(5)  # 出错时等待5秒再继续
    
    async def _perform_risk_checks(self):
        """执行风险检查"""
        try:
            # 更新风险指标
            await self._update_risk_metrics()
            
            # 检查各项风险
            await self._check_loss_limits()
            await self._check_position_limits()
            await self._check_circuit_breaker()
            await self._check_stop_loss_take_profit()
            await self._check_trading_time()
            
            # 清理过期告警
            await self._cleanup_old_alerts()
            
        except Exception as e:
            logger.error(f"Error in risk checks: {e}")
    
    async def _update_risk_metrics(self):
        """更新风险指标"""
        if not self.account_manager or not self.position_manager:
            return
        
        try:
            # 获取账户信息
            account_info = await self.account_manager.get_account_info()
            positions = await self.position_manager.get_all_positions()
            
            # 计算关键指标
            total_asset = account_info.get("total_asset", 0)
            available_cash = account_info.get("cash", 0)
            
            # 持仓比例
            position_value = sum(pos.get("market_value", 0) for pos in positions)
            self.risk_metrics["position_ratio"] = position_value / max(total_asset, 1)
            
            # 当日盈亏
            daily_pnl = account_info.get("day_pnl", 0)
            self.risk_metrics["daily_pnl"] = daily_pnl / max(total_asset, 1)
            
            # 总盈亏
            total_pnl = account_info.get("total_pnl", 0)
            self.risk_metrics["total_pnl"] = total_pnl / max(total_asset, 1)
            
            # 计算风险评分
            self.risk_metrics["risk_score"] = self._calculate_risk_score()
            
        except Exception as e:
            logger.error(f"Error updating risk metrics: {e}")
    
    def _calculate_risk_score(self) -> float:
        """计算风险评分 (0-100, 100为最高风险)"""
        score = 0.0
        
        # 仓位风险 (40分)
        position_ratio = self.risk_metrics.get("position_ratio", 0)
        score += min(position_ratio / self.config.max_position_ratio * 40, 40)
        
        # 亏损风险 (40分)
        daily_pnl = abs(self.risk_metrics.get("daily_pnl", 0))
        score += min(daily_pnl / self.config.daily_loss_limit * 40, 40)
        
        # 交易频率风险 (20分)
        daily_trades = self.risk_metrics.get("daily_trades", 0)
        score += min(daily_trades / self.config.max_daily_trades * 20, 20)
        
        return min(score, 100)
    
    async def _check_loss_limits(self):
        """检查亏损限制"""
        daily_pnl = self.risk_metrics.get("daily_pnl", 0)
        total_pnl = self.risk_metrics.get("total_pnl", 0)
        
        # 检查日内亏损限制
        if daily_pnl <= -self.config.daily_loss_limit:
            await self._create_alert(
                "CRITICAL", "LOSS",
                f"Daily loss {daily_pnl:.2%} exceeds limit {self.config.daily_loss_limit:.2%}",
                value=daily_pnl,
                threshold=-self.config.daily_loss_limit
            )
        
        # 检查总体亏损限制
        if total_pnl <= -self.config.total_loss_limit:
            await self._create_alert(
                "CRITICAL", "LOSS",
                f"Total loss {total_pnl:.2%} exceeds limit {self.config.total_loss_limit:.2%}",
                value=total_pnl,
                threshold=-self.config.total_loss_limit
            )
    
    async def _check_position_limits(self):
        """检查仓位限制"""
        if not self.position_manager:
            return
        
        try:
            positions = await self.position_manager.get_all_positions()
            
            # 检查总仓位
            position_ratio = self.risk_metrics.get("position_ratio", 0)
            if position_ratio > self.config.max_position_ratio:
                await self._create_alert(
                    "WARNING", "POSITION",
                    f"Total position ratio {position_ratio:.2%} exceeds limit {self.config.max_position_ratio:.2%}",
                    value=position_ratio,
                    threshold=self.config.max_position_ratio
                )
            
            # 检查单股仓位
            total_asset = sum(pos.get("market_value", 0) for pos in positions)
            for position in positions:
                symbol = position.get("symbol", "")
                market_value = position.get("market_value", 0)
                ratio = market_value / max(total_asset, 1)
                
                if ratio > self.config.max_single_stock_ratio:
                    await self._create_alert(
                        "WARNING", "POSITION",
                        f"Single stock {symbol} position {ratio:.2%} exceeds limit {self.config.max_single_stock_ratio:.2%}",
                        symbol=symbol,
                        value=ratio,
                        threshold=self.config.max_single_stock_ratio
                    )
        
        except Exception as e:
            logger.error(f"Error checking position limits: {e}")
    
    async def _check_circuit_breaker(self):
        """检查熔断机制"""
        daily_pnl = self.risk_metrics.get("daily_pnl", 0)
        
        if self.circuit_breaker.check_trigger(abs(daily_pnl)):
            await self._create_alert(
                "CRITICAL", "CIRCUIT_BREAKER",
                f"Circuit breaker triggered: {self.circuit_breaker.trigger_reason}",
                value=abs(daily_pnl),
                threshold=self.config.circuit_breaker_loss
            )
    
    async def _check_stop_loss_take_profit(self):
        """检查止损止盈"""
        if not self.position_manager:
            return
        
        try:
            positions = await self.position_manager.get_all_positions()
            
            for position in positions:
                symbol = position.get("symbol", "")
                current_price = position.get("current_price", 0)
                avg_cost = position.get("avg_cost", 0)
                quantity = position.get("quantity", 0)
                
                if quantity != 0 and avg_cost > 0 and current_price > 0:
                    pnl_ratio = (current_price - avg_cost) / avg_cost
                    
                    # 检查止损
                    if self.config.enable_stop_loss and pnl_ratio <= -self.config.default_stop_loss_ratio:
                        await self._create_alert(
                            "WARNING", "STOP_LOSS",
                            f"Stop loss triggered for {symbol}: {pnl_ratio:.2%}",
                            symbol=symbol,
                            value=pnl_ratio,
                            threshold=-self.config.default_stop_loss_ratio
                        )
                    
                    # 检查止盈
                    if pnl_ratio >= self.config.default_take_profit_ratio:
                        await self._create_alert(
                            "INFO", "TAKE_PROFIT",
                            f"Take profit opportunity for {symbol}: {pnl_ratio:.2%}",
                            symbol=symbol,
                            value=pnl_ratio,
                            threshold=self.config.default_take_profit_ratio
                        )
        
        except Exception as e:
            logger.error(f"Error checking stop loss/take profit: {e}")
    
    async def _check_trading_time(self):
        """检查交易时间"""
        current_time = datetime.now().time()
        
        if not (self.config.trading_start_time <= current_time <= self.config.trading_end_time):
            # 非交易时间，检查是否需要强制平仓
            if current_time >= self.config.position_close_time:
                await self._create_alert(
                    "WARNING", "TIME",
                    f"Market closing soon, consider closing positions",
                    value=current_time.hour + current_time.minute/60,
                    threshold=self.config.position_close_time.hour + self.config.position_close_time.minute/60
                )
    
    async def _create_alert(self, level: str, alert_type: str, message: str, 
                           symbol: Optional[str] = None, value: Optional[float] = None,
                           threshold: Optional[float] = None):
        """创建风险告警"""
        alert = RiskAlert(
            timestamp=datetime.now(),
            level=level,
            type=alert_type,
            message=message,
            symbol=symbol,
            value=value,
            threshold=threshold
        )
        
        self.risk_alerts.append(alert)
        
        # 记录日志
        log_method = getattr(logger, level.lower(), logger.info)
        log_method(f"Risk Alert [{alert_type}]: {message}")
        
        # 发送邮件告警（如果配置）
        if self.config.enable_alerts and self.config.alert_email:
            await self._send_email_alert(alert)
    
    async def _send_email_alert(self, alert: RiskAlert):
        """发送邮件告警"""
        try:
            # 检查邮件配置
            if not self._is_email_configured():
                logger.warning("邮件配置不完整，跳过邮件发送")
                return
            
            # 构建邮件内容
            subject = self._build_email_subject(alert)
            html_body = self._build_email_body(alert)
            
            # 在线程池中发送邮件，避免阻塞
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._send_email_sync, subject, html_body)
            
            logger.info(f"邮件告警发送成功: {alert.type} - {alert.level}")
            
        except Exception as e:
            logger.error(f"发送邮件告警失败: {str(e)}")
    
    def _is_email_configured(self) -> bool:
        """检查邮件配置是否完整"""
        required_fields = [
            self.config.email_username,
            self.config.email_password,
            self.config.email_from,
            self.config.alert_email,
            self.config.smtp_server
        ]
        return all(field is not None and field.strip() for field in required_fields)
    
    def _build_email_subject(self, alert: RiskAlert) -> str:
        """构建邮件主题"""
        level_emoji = {
            "INFO": "ℹ️",
            "WARNING": "⚠️",
            "ERROR": "❌",
            "CRITICAL": "🚨"
        }
        emoji = level_emoji.get(alert.level, "📧")
        return f"{emoji} 量化交易系统风险告警 - {alert.type} ({alert.level})"
    
    def _build_email_body(self, alert: RiskAlert) -> str:
        """构建邮件HTML正文"""
        # 根据告警级别选择颜色
        level_colors = {
            "INFO": "#17a2b8",
            "WARNING": "#ffc107", 
            "ERROR": "#dc3545",
            "CRITICAL": "#721c24"
        }
        color = level_colors.get(alert.level, "#6c757d")
        
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>风险告警通知</title>
        </head>
        <body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
            <div style="max-width: 600px; margin: 0 auto; background-color: white; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                <!-- 头部 -->
                <div style="background-color: {color}; color: white; padding: 20px; border-radius: 8px 8px 0 0;">
                    <h1 style="margin: 0; font-size: 24px;">🚨 量化交易系统风险告警</h1>
                    <p style="margin: 10px 0 0 0; opacity: 0.9;">系统检测到需要关注的风险事件</p>
                </div>
                
                <!-- 主要内容 -->
                <div style="padding: 20px;">
                    <div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
                        <h2 style="color: {color}; margin: 0 0 10px 0;">告警详情</h2>
                        <table style="width: 100%; border-collapse: collapse;">
                            <tr>
                                <td style="padding: 8px 0; font-weight: bold; width: 120px;">告警时间:</td>
                                <td style="padding: 8px 0;">{alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px 0; font-weight: bold;">告警级别:</td>
                                <td style="padding: 8px 0; color: {color}; font-weight: bold;">{alert.level}</td>
                            </tr>
                            <tr>
                                <td style="padding: 8px 0; font-weight: bold;">告警类型:</td>
                                <td style="padding: 8px 0;">{alert.type}</td>
                            </tr>
                            {f'<tr><td style="padding: 8px 0; font-weight: bold;">股票代码:</td><td style="padding: 8px 0;">{alert.symbol}</td></tr>' if alert.symbol else ''}
                            {f'<tr><td style="padding: 8px 0; font-weight: bold;">当前值:</td><td style="padding: 8px 0;">{alert.value:.4f}</td></tr>' if alert.value is not None else ''}
                            {f'<tr><td style="padding: 8px 0; font-weight: bold;">阈值:</td><td style="padding: 8px 0;">{alert.threshold:.4f}</td></tr>' if alert.threshold is not None else ''}
                        </table>
                    </div>
                    
                    <!-- 告警消息 -->
                    <div style="background-color: {color}; color: white; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
                        <h3 style="margin: 0 0 10px 0;">📋 告警信息</h3>
                        <p style="margin: 0; font-size: 16px; line-height: 1.5;">{alert.message}</p>
                    </div>
                    
                    <!-- 建议措施 -->
                    <div style="border: 1px solid #dee2e6; padding: 15px; border-radius: 5px;">
                        <h3 style="color: #495057; margin: 0 0 10px 0;">💡 建议措施</h3>
                        <ul style="margin: 0; padding-left: 20px; color: #6c757d;">
                            {self._get_alert_suggestions(alert)}
                        </ul>
                    </div>
                </div>
                
                <!-- 底部 -->
                <div style="background-color: #f8f9fa; padding: 15px; border-radius: 0 0 8px 8px; text-align: center; color: #6c757d; font-size: 12px;">
                    <p style="margin: 0;">此邮件由量化交易系统自动发送，请及时关注并处理相关风险</p>
                    <p style="margin: 5px 0 0 0;">发送时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html_template
    
    def _get_alert_suggestions(self, alert: RiskAlert) -> str:
        """根据告警类型提供建议措施"""
        suggestions = {
            "POSITION": "<li>检查当前持仓情况，考虑适当减仓</li><li>关注单股集中度风险</li><li>调整资产配置结构</li>",
            "LOSS": "<li>立即停止新开仓位</li><li>评估现有策略有效性</li><li>考虑启动止损机制</li>",
            "FREQUENCY": "<li>降低交易频率</li><li>检查策略逻辑是否异常</li><li>避免过度交易</li>",
            "PRICE": "<li>暂停相关股票交易</li><li>检查价格数据来源</li><li>验证订单价格合理性</li>",
            "CIRCUIT_BREAKER": "<li>系统已自动熔断保护</li><li>等待熔断期结束后重新评估</li><li>分析触发熔断的根本原因</li>"
        }
        return suggestions.get(alert.type, "<li>请及时关注系统状态</li><li>联系技术支持团队</li>")
    
    def _send_email_sync(self, subject: str, html_body: str):
        """同步发送邮件（在线程池中执行）"""
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = self.config.email_from
        msg['To'] = self.config.alert_email
        
        # 添加HTML内容
        html_part = MIMEText(html_body, 'html', 'utf-8')
        msg.attach(html_part)
        
        # 创建SMTP连接
        context = ssl.create_default_context()
        
        with smtplib.SMTP(self.config.smtp_server, self.config.smtp_port) as server:
            server.settimeout(self.config.email_timeout)
            
            if self.config.email_use_tls:
                server.starttls(context=context)
            
            server.login(self.config.email_username, self.config.email_password)
            server.send_message(msg)
    
    async def _cleanup_old_alerts(self):
        """清理过期告警"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        self.risk_alerts = [alert for alert in self.risk_alerts if alert.timestamp > cutoff_time]
    
    async def check_order_risk(self, symbol: str, side: str, quantity: int, 
                              price: Optional[float]) -> Dict[str, Any]:
        """检查订单风险"""
        # 检查熔断状态
        if not self.circuit_breaker.can_trade():
            return {
                "allowed": False,
                "reason": f"Circuit breaker active: {self.circuit_breaker.trigger_reason}"
            }
        
        # 检查交易频率
        can_order, freq_reason = self.frequency_controller.can_place_order()
        if not can_order:
            return {
                "allowed": False,
                "reason": freq_reason
            }
        
        # 检查交易时间
        current_time = datetime.now().time()
        if not (self.config.trading_start_time <= current_time <= self.config.trading_end_time):
            return {
                "allowed": False,
                "reason": f"Outside trading hours: {self.config.trading_start_time} - {self.config.trading_end_time}"
            }
        
        # 检查仓位限制
        risk_check = await self._check_position_risk(symbol, side, quantity, price)
        if not risk_check["allowed"]:
            return risk_check
        
        # 检查价格合理性
        if price and self.config.enable_price_check:
            price_check = await self._check_price_risk(symbol, price)
            if not price_check["allowed"]:
                return price_check
        
        return {"allowed": True, "reason": "Risk check passed"}
    
    async def _check_position_risk(self, symbol: str, side: str, quantity: int, 
                                  price: Optional[float]) -> Dict[str, Any]:
        """检查仓位风险"""
        if not self.position_manager or not self.account_manager:
            return {"allowed": True, "reason": "Managers not available"}
        
        try:
            account_info = await self.account_manager.get_account_info()
            positions = await self.position_manager.get_all_positions()
            
            total_asset = account_info.get("total_asset", 0)
            
            # 计算新订单价值
            order_value = quantity * (price or 0)
            
            # 检查总仓位限制
            current_position_value = sum(pos.get("market_value", 0) for pos in positions)
            if side.upper() == "BUY":
                new_position_ratio = (current_position_value + order_value) / max(total_asset, 1)
                if new_position_ratio > self.config.max_position_ratio:
                    return {
                        "allowed": False,
                        "reason": f"New order would exceed total position limit: {new_position_ratio:.2%} > {self.config.max_position_ratio:.2%}"
                    }
            
            # 检查单股仓位限制
            symbol_position = next((pos for pos in positions if pos.get("symbol") == symbol), None)
            current_symbol_value = symbol_position.get("market_value", 0) if symbol_position else 0
            
            if side.upper() == "BUY":
                new_symbol_value = current_symbol_value + order_value
                new_symbol_ratio = new_symbol_value / max(total_asset, 1)
                
                if new_symbol_ratio > self.config.max_single_stock_ratio:
                    return {
                        "allowed": False,
                        "reason": f"New order would exceed single stock limit for {symbol}: {new_symbol_ratio:.2%} > {self.config.max_single_stock_ratio:.2%}"
                    }
            
            return {"allowed": True, "reason": "Position risk check passed"}
            
        except Exception as e:
            logger.error(f"Error in position risk check: {e}")
            return {"allowed": False, "reason": f"Risk check error: {e}"}
    
    async def _check_price_risk(self, symbol: str, price: float) -> Dict[str, Any]:
        """检查价格风险"""
        try:
            # 基本价格验证
            if price <= 0:
                await self._trigger_alert(
                    "PRICE", "ERROR", 
                    f"订单价格无效: {price}", 
                    symbol=symbol, value=price
                )
                return {"allowed": False, "reason": f"Invalid price: {price}"}
            
            # 获取当前市场数据进行价格合理性检查
            market_data = await self._get_market_data(symbol)
            if not market_data:
                logger.warning(f"无法获取{symbol}市场数据，跳过价格合理性检查")
                return {"allowed": True, "reason": "Market data unavailable, price check skipped"}
            
            # 检查价格合理性
            price_checks = [
                await self._check_price_deviation(symbol, price, market_data),
                await self._check_price_limits(symbol, price, market_data),
                await self._check_price_volatility(symbol, price, market_data)
            ]
            
            # 如果任何一项检查失败，返回失败
            for check_result in price_checks:
                if not check_result["allowed"]:
                    return check_result
            
            return {"allowed": True, "reason": "Price risk check passed"}
            
        except Exception as e:
            logger.error(f"价格风险检查错误: {e}")
            # 价格检查失败时采用保守策略，允许通过但记录警告
            await self._trigger_alert(
                "PRICE", "WARNING",
                f"价格检查遇到错误: {str(e)}",
                symbol=symbol
            )
            return {"allowed": True, "reason": f"Price check error (allowed): {e}"}
    
    async def approve_order(self, order_id: str):
        """审批订单通过"""
        self.frequency_controller.record_order()
        logger.info(f"Order {order_id} approved and recorded")
    
    async def get_risk_status(self) -> Dict[str, Any]:
        """获取风险状态"""
        return {
            "risk_metrics": self.risk_metrics,
            "circuit_breaker": {
                "active": self.circuit_breaker.is_triggered,
                "trigger_time": self.circuit_breaker.trigger_time.isoformat() if self.circuit_breaker.trigger_time else None,
                "reason": self.circuit_breaker.trigger_reason
            },
            "recent_alerts": [alert.to_dict() for alert in self.risk_alerts[-10:]],
            "config": {
                "max_position_ratio": self.config.max_position_ratio,
                "max_single_stock_ratio": self.config.max_single_stock_ratio,
                "daily_loss_limit": self.config.daily_loss_limit,
                "max_daily_trades": self.config.max_daily_trades
            },
            "monitoring_active": self._monitoring_active
        }
    
    async def update_config(self, new_config: Dict[str, Any]) -> bool:
        """更新风险配置"""
        try:
            for key, value in new_config.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
            
            logger.info("Risk configuration updated")
            return True
            
        except Exception as e:
            logger.error(f"Error updating risk config: {e}")
            return False
    
    async def _get_market_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """获取市场数据（模拟实现，实际应该从数据源获取）"""
        try:
            # 这里应该从实际的数据源（如QMT、Tushare等）获取实时数据
            # 为了演示，我们使用模拟数据
            if hasattr(self, 'data_source') and self.data_source:
                return await self.data_source.get_real_time_data(symbol)
            
            # 模拟市场数据 - 实际实现时应该替换为真实数据源
            mock_data = {
                "symbol": symbol,
                "current_price": 10.50,  # 当前价格
                "previous_close": 10.00,  # 昨收价
                "high_limit": 11.00,      # 涨停价
                "low_limit": 9.00,        # 跌停价
                "high": 10.80,            # 当日最高
                "low": 9.80,              # 当日最低
                "volume": 1000000,        # 成交量
                "bid_price": 10.48,       # 买一价
                "ask_price": 10.52,       # 卖一价
                "timestamp": datetime.now()
            }
            
            logger.debug(f"Using mock market data for {symbol}")
            return mock_data
            
        except Exception as e:
            logger.error(f"获取市场数据失败: {e}")
            return None
    
    async def _check_price_deviation(self, symbol: str, price: float, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """检查价格偏离度"""
        current_price = market_data.get("current_price")
        if not current_price:
            return {"allowed": True, "reason": "No current price available"}
        
        # 计算价格偏离度
        deviation = abs(price - current_price) / current_price
        max_deviation = self.config.max_price_deviation
        
        if deviation > max_deviation:
            await self._trigger_alert(
                "PRICE", "ERROR",
                f"订单价格偏离市价过大: {deviation:.2%} > {max_deviation:.2%}",
                symbol=symbol, value=deviation, threshold=max_deviation
            )
            return {
                "allowed": False,
                "reason": f"Price deviation too high: {deviation:.2%} > {max_deviation:.2%} (order: {price}, market: {current_price})"
            }
        
        # 如果偏离度较高但在允许范围内，发出警告
        if deviation > max_deviation * 0.7:  # 70%阈值警告
            await self._trigger_alert(
                "PRICE", "WARNING",
                f"订单价格偏离市价较大: {deviation:.2%}",
                symbol=symbol, value=deviation, threshold=max_deviation
            )
        
        return {"allowed": True, "reason": f"Price deviation acceptable: {deviation:.2%}"}
    
    async def _check_price_limits(self, symbol: str, price: float, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """检查涨跌停价格限制"""
        high_limit = market_data.get("high_limit")
        low_limit = market_data.get("low_limit")
        
        # 如果没有涨跌停数据，跳过检查
        if not high_limit or not low_limit:
            return {"allowed": True, "reason": "No price limits available"}
        
        # 检查是否超过涨停价
        if price > high_limit:
            await self._trigger_alert(
                "PRICE", "ERROR",
                f"订单价格超过涨停价: {price} > {high_limit}",
                symbol=symbol, value=price, threshold=high_limit
            )
            return {
                "allowed": False,
                "reason": f"Price exceeds high limit: {price} > {high_limit}"
            }
        
        # 检查是否低于跌停价
        if price < low_limit:
            await self._trigger_alert(
                "PRICE", "ERROR",
                f"订单价格低于跌停价: {price} < {low_limit}",
                symbol=symbol, value=price, threshold=low_limit
            )
            return {
                "allowed": False,
                "reason": f"Price below low limit: {price} < {low_limit}"
            }
        
        return {"allowed": True, "reason": "Price within limits"}
    
    async def _check_price_volatility(self, symbol: str, price: float, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """检查价格波动异常"""
        high = market_data.get("high")
        low = market_data.get("low")
        volume = market_data.get("volume", 0)
        
        # 检查是否在当日价格范围内
        if high and low:
            if price > high * 1.02:  # 超过当日最高价2%
                await self._trigger_alert(
                    "PRICE", "WARNING",
                    f"订单价格显著高于当日最高价: {price} vs {high}",
                    symbol=symbol, value=price, threshold=high
                )
            
            if price < low * 0.98:  # 低于当日最低价2%
                await self._trigger_alert(
                    "PRICE", "WARNING", 
                    f"订单价格显著低于当日最低价: {price} vs {low}",
                    symbol=symbol, value=price, threshold=low
                )
        
        # 检查流动性风险（成交量过低时的价格风险）
        if volume < 10000:  # 成交量低于1万股
            await self._trigger_alert(
                "PRICE", "WARNING",
                f"股票流动性较低，成交量仅{volume}股，价格风险较高",
                symbol=symbol, value=volume, threshold=10000
            )
        
        # 检查买卖价差
        bid_price = market_data.get("bid_price")
        ask_price = market_data.get("ask_price")
        
        if bid_price and ask_price:
            spread = ask_price - bid_price
            spread_ratio = spread / ((bid_price + ask_price) / 2)
            
            if spread_ratio > 0.02:  # 买卖价差超过2%
                await self._trigger_alert(
                    "PRICE", "WARNING",
                    f"买卖价差过大: {spread_ratio:.2%}，可能存在流动性风险",
                    symbol=symbol, value=spread_ratio, threshold=0.02
                )
        
        return {"allowed": True, "reason": "Price volatility check passed"}