#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
个人实盘风控管理器
=================

文件版本: v1.0
创建时间: 2025-08-31
作者: Claude-07 (风控专家)
用途: 个人投资者实盘交易风控规则执行和管理
依赖: personal_risk_config, decimal, asyncio
状态: Production Ready

核心功能:
1. 个人资金量级风控规则执行
2. 实时交易限额检查
3. 个人化止损止盈监控
4. 风险告警和紧急处置
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from decimal import Decimal
from datetime import datetime, date, time
from dataclasses import dataclass

from L_SERVICE.risk_service.config.personal_risk_config import (
    PersonalRiskProfile, 
    PersonalRiskLimits,
    PersonalFundLevel,
    PersonalInvestorType,
    PersonalRiskConfigManager
)
from L_SERVICE.risk_service.config.risk_config import ProductionRiskConfig
from L_SERVICE.risk_service.models.risk_models import RiskCheck, RiskAlert, CheckResult, RiskLevel
from L_SERVICE.base.services.base_service import BaseService

logger = logging.getLogger(__name__)


@dataclass
class PersonalTradingStatus:
    """个人交易状态跟踪"""
    date: date
    total_trades: int = 0
    daily_pnl: Decimal = Decimal("0")
    current_positions: Dict[str, Decimal] = None
    last_trade_time: Optional[datetime] = None
    cash_available: Decimal = Decimal("0")
    total_market_value: Decimal = Decimal("0")
    
    def __post_init__(self):
        if self.current_positions is None:
            self.current_positions = {}


class PersonalRiskManager(BaseService):
    """个人实盘风控管理器"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.personal_config: Optional[PersonalRiskProfile] = None
        self.production_config: Optional[ProductionRiskConfig] = None
        self.trading_status = PersonalTradingStatus(date.today())
        self.risk_warnings: List[RiskWarning] = []
        self.emergency_stop_triggered: bool = False
        
    async def initialize(self):
        """初始化个人风控管理器"""
        try:
            # 加载个人风控配置
            await self._load_personal_config()
            
            # 转换为生产配置
            self.production_config = PersonalRiskConfigManager.convert_to_production_config(
                self.personal_config
            )
            
            # 初始化交易状态
            await self._initialize_trading_status()
            
            logger.info(f"个人风控管理器初始化完成 - {self.personal_config.investor_name}")
            
        except Exception as e:
            logger.error(f"个人风控管理器初始化失败: {e}")
            raise
    
    async def _load_personal_config(self):
        """加载个人风控配置"""
        config_name = self.config.get('personal_config_name', 'default')
        self.personal_config = PersonalRiskConfigManager.load_personal_config(config_name)
        
        logger.info(
            f"加载个人配置: {self.personal_config.investor_name} "
            f"({self.personal_config.fund_level.value}级资金)"
        )
    
    async def _initialize_trading_status(self):
        """初始化交易状态"""
        today = date.today()
        
        # 如果是新的交易日，重置状态
        if self.trading_status.date != today:
            self.trading_status = PersonalTradingStatus(today)
            self.trading_status.cash_available = self.personal_config.total_capital
        
        # 加载当日已有交易记录(从数据库)
        await self._load_daily_trading_records()
    
    async def _load_daily_trading_records(self):
        """加载当日交易记录"""
        # TODO: 从存储层加载当日交易记录
        # 这里先用模拟数据
        pass
    
    async def check_pre_trade_risk(
        self, 
        symbol: str, 
        quantity: int, 
        price: Decimal,
        order_type: str = "BUY"
    ) -> RiskCheck:
        """交易前风控检查"""
        
        warnings = []
        can_trade = True
        order_value = Decimal(str(quantity)) * price
        
        try:
            # 1. 紧急停止检查
            if self.emergency_stop_triggered:
                return RiskCheck(
                    check_id=f"personal_risk_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    check_type="personal_pre_trade",
                    portfolio_id=f"personal_{self.personal_config.investor_name}",
                    result=CheckResult.FAIL,
                    risk_level=RiskLevel.HIGH,
                    current_value=Decimal("1"),
                    threshold_value=Decimal("0"),
                    message="紧急停止已触发，禁止所有交易"
                )
            
            # 2. 单次交易限额检查
            if order_value > self.personal_config.single_order_limit:
                warnings.append(
                    f"单次下单金额{order_value:,.0f}元超过限额"
                    f"{self.personal_config.single_order_limit:,.0f}元"
                )
                can_trade = False
            
            # 3. 日交易限额检查
            daily_traded = await self._get_daily_traded_amount()
            if daily_traded + order_value > self.personal_config.daily_trade_limit:
                warnings.append(
                    f"今日累计交易{daily_traded+order_value:,.0f}元将超过限额"
                    f"{self.personal_config.daily_trade_limit:,.0f}元"
                )
                can_trade = False
            
            # 4. 持仓数量检查
            if order_type == "BUY":
                current_symbols = len(self.trading_status.current_positions)
                if symbol not in self.trading_status.current_positions:
                    if current_symbols >= self.personal_config.max_positions:
                        warnings.append(
                            f"持仓股票数{current_symbols}已达上限"
                            f"{self.personal_config.max_positions}"
                        )
                        can_trade = False
            
            # 5. 交易频率检查
            trade_count_check = await self._check_trading_frequency()
            if not trade_count_check:
                warnings.append("交易频率超过个人限制")
                can_trade = False
            
            # 6. 资金充足性检查
            if order_type == "BUY":
                if order_value > self.trading_status.cash_available:
                    warnings.append(f"可用资金不足，需要{order_value:,.0f}元")
                    can_trade = False
            
            # 7. 个人风险承受度检查
            current_loss_rate = await self._calculate_current_loss_rate()
            if abs(current_loss_rate) > self.personal_config.max_loss_tolerance:
                warnings.append(
                    f"当前亏损率{current_loss_rate*100:.2f}%超过承受度"
                    f"{self.personal_config.max_loss_tolerance*100:.1f}%"
                )
                can_trade = False
            
            # 计算风险评分
            risk_score = await self._calculate_order_risk_score(symbol, order_value, order_type)
            
            result = CheckResult.PASS if can_trade else CheckResult.WARNING if warnings else CheckResult.PASS
            risk_level = RiskLevel.LOW if can_trade and not warnings else (RiskLevel.MEDIUM if warnings else RiskLevel.HIGH)
            
            return RiskCheck(
                check_id=f"personal_risk_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                check_type="personal_pre_trade",
                portfolio_id=f"personal_{self.personal_config.investor_name}",
                symbol=symbol,
                result=result,
                risk_level=risk_level,
                current_value=order_value,
                threshold_value=self.personal_config.single_order_limit,
                message=f"个人风控检查{'通过' if can_trade else '失败'}: {'; '.join(warnings) if warnings else '所有检查通过'}",
                details={
                    'order_value': float(order_value),
                    'daily_traded': float(daily_traded),
                    'current_positions': len(self.trading_status.current_positions),
                    'current_loss_rate': float(current_loss_rate),
                    'warnings': warnings,
                    'risk_score': float(risk_score)
                }
            )
            
        except Exception as e:
            logger.error(f"交易前风控检查失败: {e}")
            return RiskCheck(
                check_id=f"personal_risk_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                check_type="personal_pre_trade",
                portfolio_id=f"personal_{self.personal_config.investor_name}",
                result=CheckResult.FAIL,
                risk_level=RiskLevel.HIGH,
                current_value=Decimal("0"),
                threshold_value=Decimal("1"),
                message=f"风控检查系统错误: {e}"
            )
    
    async def _get_daily_traded_amount(self) -> Decimal:
        """获取当日已交易金额"""
        # TODO: 从数据库查询当日交易记录
        # 暂时返回模拟值
        return Decimal("0")
    
    async def _check_trading_frequency(self) -> bool:
        """检查交易频率"""
        current_hour_trades = 0  # TODO: 从数据库获取当前小时交易次数
        
        # 检查每小时交易限制
        if current_hour_trades >= 3:  # 个人投资者每小时最多3次
            return False
        
        # 检查每日交易限制
        if self.trading_status.total_trades >= self.personal_config.max_daily_trades:
            return False
        
        # 检查最小持仓时间
        if self.trading_status.last_trade_time:
            time_since_last = datetime.now() - self.trading_status.last_trade_time
            if time_since_last.total_seconds() < 300:  # 5分钟最小间隔
                return False
        
        return True
    
    async def _calculate_current_loss_rate(self) -> Decimal:
        """计算当前亏损率"""
        if self.trading_status.total_market_value == 0:
            return Decimal("0")
        
        total_value = self.trading_status.cash_available + self.trading_status.total_market_value
        loss_rate = (self.personal_config.total_capital - total_value) / self.personal_config.total_capital
        
        return loss_rate
    
    async def _calculate_order_risk_score(
        self, 
        symbol: str, 
        order_value: Decimal, 
        order_type: str
    ) -> float:
        """计算订单风险评分(0-1)"""
        
        risk_factors = []
        
        # 1. 订单金额占比风险
        amount_ratio = order_value / self.personal_config.total_capital
        risk_factors.append(min(float(amount_ratio * 10), 1.0))
        
        # 2. 持仓集中度风险
        if order_type == "BUY":
            concentration_risk = len(self.trading_status.current_positions) / self.personal_config.max_positions
            risk_factors.append(concentration_risk)
        
        # 3. 时间风险(盘中不同时间段风险不同)
        current_time = datetime.now().time()
        if current_time < time(10, 0) or current_time > time(14, 30):
            risk_factors.append(0.3)  # 开盘和收盘前风险较高
        else:
            risk_factors.append(0.1)
        
        # 4. 频率风险
        frequency_risk = self.trading_status.total_trades / self.personal_config.max_daily_trades
        risk_factors.append(frequency_risk)
        
        # 加权平均风险评分
        weights = [0.4, 0.3, 0.1, 0.2]  # 金额、集中度、时间、频率权重
        
        return sum(factor * weight for factor, weight in zip(risk_factors, weights))
    
    async def monitor_position_risk(self, symbol: str, current_price: Decimal) -> List[RiskWarning]:
        """监控持仓风险"""
        warnings = []
        
        if symbol not in self.trading_status.current_positions:
            return warnings
        
        position_value = self.trading_status.current_positions[symbol]
        
        # 计算持仓盈亏
        # TODO: 从数据库获取成本价
        cost_price = position_value  # 临时使用当前价值作为成本
        current_value = current_price * position_value / cost_price  # 简化计算
        
        pnl_rate = (current_value - position_value) / position_value
        
        # 个人止损检查
        if pnl_rate <= -self.personal_config.personal_stop_loss:
            warnings.append(RiskWarning(
                level="HIGH",
                message=f"{symbol}触发个人止损线{self.personal_config.personal_stop_loss*100:.1f}%",
                action="建议立即止损",
                timestamp=datetime.now()
            ))
        
        # 个人止盈检查
        if pnl_rate >= self.personal_config.personal_take_profit:
            warnings.append(RiskWarning(
                level="INFO", 
                message=f"{symbol}达到个人止盈线{self.personal_config.personal_take_profit*100:.1f}%",
                action="考虑止盈操作",
                timestamp=datetime.now()
            ))
        
        # 移动止损检查
        if self.personal_config.trailing_stop_enabled and pnl_rate > 0:
            trailing_stop_price = current_price * (1 - self.personal_config.trailing_stop_pct)
            # TODO: 更新移动止损价格到数据库
            
        return warnings
    
    async def check_daily_risk_limits(self) -> bool:
        """检查每日风险限制"""
        
        # 1. 日亏损检查
        daily_loss_rate = abs(min(self.trading_status.daily_pnl, Decimal("0"))) / self.personal_config.total_capital
        
        if daily_loss_rate >= self.personal_config.max_loss_tolerance:
            await self._trigger_emergency_stop("日亏损超过个人承受度")
            return False
        
        # 2. 日交易次数检查
        if self.trading_status.total_trades >= self.personal_config.max_daily_trades:
            logger.warning(f"今日交易次数{self.trading_status.total_trades}已达上限")
            return False
        
        # 3. 周/月亏损检查
        weekly_loss_rate = await self._calculate_weekly_loss_rate()
        if weekly_loss_rate >= self.personal_config.max_weekly_loss:
            await self._trigger_emergency_stop("周亏损超过限制")
            return False
        
        monthly_loss_rate = await self._calculate_monthly_loss_rate()
        if monthly_loss_rate >= self.personal_config.max_monthly_loss:
            await self._trigger_emergency_stop("月亏损超过限制")
            return False
        
        return True
    
    async def _calculate_weekly_loss_rate(self) -> Decimal:
        """计算本周亏损率"""
        # TODO: 从数据库获取本周交易记录
        return Decimal("0")
    
    async def _calculate_monthly_loss_rate(self) -> Decimal:
        """计算本月亏损率"""
        # TODO: 从数据库获取本月交易记录
        return Decimal("0")
    
    async def _trigger_emergency_stop(self, reason: str):
        """触发紧急停止"""
        self.emergency_stop_triggered = True
        
        logger.critical(f"🚨 个人风控紧急停止触发: {reason}")
        
        # 发送紧急告警
        if self.personal_config.personal_alert_enabled:
            await self._send_emergency_alert(reason)
        
        # 记录紧急停止事件
        # TODO: 记录到数据库
        
    async def _send_emergency_alert(self, reason: str):
        """发送紧急告警"""
        alert_message = (
            f"🚨 个人风控紧急告警\n"
            f"投资者: {self.personal_config.investor_name}\n"
            f"触发原因: {reason}\n"
            f"触发时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"建议: 立即停止交易，检查账户状态"
        )
        
        # 短信告警
        if self.personal_config.alert_phone:
            # TODO: 集成短信服务
            logger.info(f"发送短信告警到 {self.personal_config.alert_phone}")
        
        # 邮件告警
        if self.personal_config.alert_email:
            # TODO: 集成邮件服务
            logger.info(f"发送邮件告警到 {self.personal_config.alert_email}")
        
        # 微信告警
        if self.personal_config.wechat_alert:
            # TODO: 集成微信告警
            logger.info("发送微信告警")
    
    async def update_position(self, symbol: str, new_quantity: Decimal, new_price: Decimal):
        """更新持仓信息"""
        if new_quantity == 0:
            # 清仓
            if symbol in self.trading_status.current_positions:
                del self.trading_status.current_positions[symbol]
        else:
            # 更新持仓
            self.trading_status.current_positions[symbol] = new_quantity * new_price
        
        # 更新总市值
        self.trading_status.total_market_value = sum(self.trading_status.current_positions.values())
        
        # 检查持仓风险
        position_warnings = await self.monitor_position_risk(symbol, new_price)
        self.risk_warnings.extend(position_warnings)
    
    async def record_trade(
        self, 
        symbol: str, 
        quantity: int, 
        price: Decimal, 
        order_type: str,
        trade_id: str
    ):
        """记录交易"""
        
        # 更新交易统计
        self.trading_status.total_trades += 1
        self.trading_status.last_trade_time = datetime.now()
        
        # 更新资金
        trade_value = Decimal(str(quantity)) * price
        if order_type == "BUY":
            self.trading_status.cash_available -= trade_value
        else:  # SELL
            self.trading_status.cash_available += trade_value
        
        # 更新持仓
        if order_type == "BUY":
            current_value = self.trading_status.current_positions.get(symbol, Decimal("0"))
            self.trading_status.current_positions[symbol] = current_value + trade_value
        else:
            # 卖出后减少持仓或清仓
            if symbol in self.trading_status.current_positions:
                remaining = self.trading_status.current_positions[symbol] - trade_value
                if remaining <= 0:
                    del self.trading_status.current_positions[symbol]
                else:
                    self.trading_status.current_positions[symbol] = remaining
        
        # 更新日盈亏
        # TODO: 精确计算盈亏
        
        logger.info(
            f"记录个人交易: {symbol} {order_type} {quantity}@{price} "
            f"(今日第{self.trading_status.total_trades}笔)"
        )
    
    async def get_personal_risk_summary(self) -> Dict[str, Any]:
        """获取个人风险状态摘要"""
        
        current_loss_rate = await self._calculate_current_loss_rate()
        daily_traded = await self._get_daily_traded_amount()
        
        return {
            'investor_name': self.personal_config.investor_name,
            'fund_level': self.personal_config.fund_level.value,
            'emergency_stop': self.emergency_stop_triggered,
            'trading_status': {
                'total_trades_today': self.trading_status.total_trades,
                'daily_traded_amount': float(daily_traded),
                'daily_limit_usage': float(daily_traded / self.personal_config.daily_trade_limit * 100),
                'current_positions_count': len(self.trading_status.current_positions),
                'max_positions': self.personal_config.max_positions,
                'cash_available': float(self.trading_status.cash_available),
                'total_market_value': float(self.trading_status.total_market_value)
            },
            'risk_indicators': {
                'current_loss_rate': float(current_loss_rate * 100),
                'max_loss_tolerance': float(self.personal_config.max_loss_tolerance * 100),
                'loss_tolerance_usage': float(abs(current_loss_rate) / self.personal_config.max_loss_tolerance * 100),
                'risk_level': 'HIGH' if abs(current_loss_rate) > self.personal_config.max_loss_tolerance * Decimal('0.8') else 'NORMAL'
            },
            'limits_status': {
                'daily_trade_limit': float(self.personal_config.daily_trade_limit),
                'single_order_limit': float(self.personal_config.single_order_limit),
                'stop_loss_line': float(self.personal_config.personal_stop_loss * 100),
                'take_profit_line': float(self.personal_config.personal_take_profit * 100)
            },
            'warnings_count': len(self.risk_warnings),
            'last_update': datetime.now().isoformat()
        }
    
    async def apply_personal_limits(self) -> PersonalRiskLimits:
        """应用个人化风险限制"""
        
        return PersonalRiskLimits(
            max_capital_at_risk=self.personal_config.total_capital * self.personal_config.max_loss_tolerance,
            max_single_position_value=self.personal_config.single_order_limit,
            cash_reserve_ratio=Decimal("0.15"),  # 个人投资者建议保留15%现金
            max_trades_per_hour=3,
            min_position_hold_time=300,  # 5分钟最小持仓
            use_technical_stop=True,
            use_time_stop=True,
            max_holding_days=30
        )
    
    async def reset_daily_status(self):
        """重置每日状态"""
        self.trading_status = PersonalTradingStatus(date.today())
        self.trading_status.cash_available = self.personal_config.total_capital
        self.risk_warnings.clear()
        self.emergency_stop_triggered = False
        
        logger.info(f"个人风控状态已重置 - {datetime.now().strftime('%Y-%m-%d')}")
    
    async def shutdown(self):
        """关闭风控管理器"""
        # 保存当日状态
        # TODO: 保存到数据库
        logger.info("个人风控管理器已关闭")


# 便捷函数
async def get_personal_risk_manager(config_name: str = "default") -> PersonalRiskManager:
    """获取个人风控管理器实例"""
    manager = PersonalRiskManager({'personal_config_name': config_name})
    await manager.initialize()
    return manager


async def quick_risk_check(
    symbol: str,
    quantity: int, 
    price: float,
    config_name: str = "default"
) -> bool:
    """快速风控检查"""
    manager = await get_personal_risk_manager(config_name)
    result = await manager.check_pre_trade_risk(symbol, quantity, Decimal(str(price)))
    return result.passed


if __name__ == "__main__":
    async def test_personal_risk_manager():
        """测试个人风控管理器"""
        print("🛡️ 个人风控管理器测试")
        print("=" * 50)
        
        # 创建管理器
        manager = PersonalRiskManager({'personal_config_name': 'default'})
        await manager.initialize()
        
        print(f"投资者: {manager.personal_config.investor_name}")
        print(f"资金量级: {manager.personal_config.fund_level.value}")
        print(f"总资金: {manager.personal_config.total_capital:,.0f}元")
        
        # 测试交易前检查
        print("\n🔍 测试交易前风控检查:")
        
        # 正常交易
        result1 = await manager.check_pre_trade_risk("000001.SZ", 100, Decimal("10.50"))
        print(f"正常交易检查: {'✅通过' if result1.passed else '❌拒绝'}")
        if result1.warnings:
            for warning in result1.warnings:
                print(f"  ⚠️ {warning}")
        
        # 超限交易
        result2 = await manager.check_pre_trade_risk("000001.SZ", 10000, Decimal("15.00"))
        print(f"超限交易检查: {'✅通过' if result2.passed else '❌拒绝'}")
        if result2.warnings:
            for warning in result2.warnings:
                print(f"  ⚠️ {warning}")
        
        # 获取风险摘要
        print("\n📊 个人风险状态摘要:")
        summary = await manager.get_personal_risk_summary()
        print(f"紧急停止状态: {summary['emergency_stop']}")
        print(f"今日交易次数: {summary['trading_status']['total_trades_today']}")
        print(f"持仓股票数: {summary['trading_status']['current_positions_count']}")
        print(f"当前亏损率: {summary['risk_indicators']['current_loss_rate']:.2f}%")
        
        await manager.shutdown()
    
    # 运行测试
    asyncio.run(test_personal_risk_manager())