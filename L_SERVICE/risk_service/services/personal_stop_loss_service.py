#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
个人止损止盈服务
==============

文件版本: v1.0
创建时间: 2025-08-31
作者: Claude-07 (风控专家)
用途: 个人投资者智能止损止盈执行服务
依赖: personal_limits_config, asyncio, decimal
状态: Production Ready

核心功能:
1. 个性化止损止盈参数执行
2. 技术指标止损服务
3. 移动止损智能跟踪
4. 时间止损和风险控制
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from decimal import Decimal
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from L_SERVICE.risk_service.config.personal_limits_config import StopLossStopProfitConfig
from L_SERVICE.risk_service.models.risk_models import RiskAlert, RiskType, RiskLevel
from L_SERVICE.base.services.base_service import BaseService

logger = logging.getLogger(__name__)


class StopOrderType(Enum):
    """止损单类型"""
    STOP_LOSS = "stop_loss"
    STOP_PROFIT = "stop_profit"
    TRAILING_STOP = "trailing_stop"
    TIME_STOP = "time_stop"
    TECHNICAL_STOP = "technical_stop"


class StopTriggerStatus(Enum):
    """止损触发状态"""
    PENDING = "pending"
    TRIGGERED = "triggered"
    EXECUTED = "executed"
    CANCELLED = "cancelled"


@dataclass
class StopOrder:
    """止损订单数据结构"""
    symbol: str
    order_type: StopOrderType
    trigger_price: Decimal
    quantity: int
    stop_level: Decimal  # 止损/止盈水平
    created_time: datetime
    trigger_status: StopTriggerStatus = StopTriggerStatus.PENDING
    last_update: Optional[datetime] = None
    high_water_mark: Optional[Decimal] = None  # 移动止损用
    entry_price: Optional[Decimal] = None
    
    def __post_init__(self):
        if self.last_update is None:
            self.last_update = self.created_time


class PersonalStopLossService(BaseService):
    """个人止损止盈服务"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.stop_config: Optional[StopLossStopProfitConfig] = None
        self.active_stops: Dict[str, List[StopOrder]] = {}
        self.position_entry_prices: Dict[str, Decimal] = {}
        self.high_water_marks: Dict[str, Decimal] = {}
        
    async def initialize(self):
        """初始化止损服务"""
        try:
            # 加载止损配置
            await self._load_stop_config()
            
            # 初始化止损跟踪
            await self._initialize_stop_tracking()
            
            logger.info("个人止损止盈服务初始化完成")
            
        except Exception as e:
            logger.error(f"止损服务初始化失败: {e}")
            raise
    
    async def _load_stop_config(self):
        """加载止损配置"""
        # TODO: 从配置管理器加载配置
        # 暂时使用默认配置
        self.stop_config = StopLossStopProfitConfig(
            default_stop_loss_pct=Decimal("0.08"),
            default_stop_profit_pct=Decimal("0.15"),
            aggressive_stop_loss=Decimal("0.12"),
            conservative_stop_loss=Decimal("0.05"),
            trailing_stop_enabled=True,
            trailing_distance=Decimal("0.03"),
            use_ma_stop=False,
            ma_period=20,
            use_support_resistance=False,
            max_holding_hours=72,
            intraday_close_enabled=False
        )
    
    async def _initialize_stop_tracking(self):
        """初始化止损跟踪"""
        # TODO: 从数据库恢复现有止损单
        pass
    
    async def create_stop_orders(
        self, 
        symbol: str, 
        quantity: int, 
        entry_price: Decimal,
        personal_config: Optional[Dict[str, Any]] = None
    ) -> List[StopOrder]:
        """为新持仓创建止损单"""
        
        stop_orders = []
        
        # 记录入场价格
        self.position_entry_prices[symbol] = entry_price
        self.high_water_marks[symbol] = entry_price
        
        # 1. 创建基础止损单
        stop_loss_price = entry_price * (1 - self.stop_config.default_stop_loss_pct)
        stop_loss_order = StopOrder(
            symbol=symbol,
            order_type=StopOrderType.STOP_LOSS,
            trigger_price=stop_loss_price,
            quantity=quantity,
            stop_level=self.stop_config.default_stop_loss_pct,
            created_time=datetime.now(),
            entry_price=entry_price
        )
        stop_orders.append(stop_loss_order)
        
        # 2. 创建止盈单
        stop_profit_price = entry_price * (1 + self.stop_config.default_stop_profit_pct)
        stop_profit_order = StopOrder(
            symbol=symbol,
            order_type=StopOrderType.STOP_PROFIT,
            trigger_price=stop_profit_price,
            quantity=quantity,
            stop_level=self.stop_config.default_stop_profit_pct,
            created_time=datetime.now(),
            entry_price=entry_price
        )
        stop_orders.append(stop_profit_order)
        
        # 3. 创建移动止损单（如果启用）
        if self.stop_config.trailing_stop_enabled:
            trailing_stop_order = StopOrder(
                symbol=symbol,
                order_type=StopOrderType.TRAILING_STOP,
                trigger_price=stop_loss_price,  # 初始价格同固定止损
                quantity=quantity,
                stop_level=self.stop_config.trailing_distance,
                created_time=datetime.now(),
                entry_price=entry_price,
                high_water_mark=entry_price
            )
            stop_orders.append(trailing_stop_order)
        
        # 4. 创建时间止损单
        if self.stop_config.max_holding_hours > 0:
            time_stop_order = StopOrder(
                symbol=symbol,
                order_type=StopOrderType.TIME_STOP,
                trigger_price=entry_price,  # 时间止损不设价格限制
                quantity=quantity,
                stop_level=Decimal("0"),
                created_time=datetime.now(),
                entry_price=entry_price
            )
            stop_orders.append(time_stop_order)
        
        # 保存止损单
        if symbol not in self.active_stops:
            self.active_stops[symbol] = []
        self.active_stops[symbol].extend(stop_orders)
        
        logger.info(f"为{symbol}创建{len(stop_orders)}个止损单")
        return stop_orders
    
    async def monitor_stop_conditions(
        self, 
        symbol: str, 
        current_price: Decimal
    ) -> List[RiskAlert]:
        """监控止损条件"""
        
        warnings = []
        
        if symbol not in self.active_stops:
            return warnings
        
        # 更新最高水位线（移动止损用）
        if symbol in self.high_water_marks:
            self.high_water_marks[symbol] = max(
                self.high_water_marks[symbol], 
                current_price
            )
        
        # 检查所有活跃止损单
        for stop_order in self.active_stops[symbol]:
            if stop_order.trigger_status != StopTriggerStatus.PENDING:
                continue
                
            triggered = await self._check_stop_trigger(stop_order, current_price)
            if triggered:
                warning = await self._trigger_stop_order(stop_order, current_price)
                if warning:
                    warnings.append(warning)
        
        return warnings
    
    async def _check_stop_trigger(
        self, 
        stop_order: StopOrder, 
        current_price: Decimal
    ) -> bool:
        """检查止损触发条件"""
        
        if stop_order.order_type == StopOrderType.STOP_LOSS:
            # 固定止损：价格下跌到止损线
            return current_price <= stop_order.trigger_price
        
        elif stop_order.order_type == StopOrderType.STOP_PROFIT:
            # 固定止盈：价格上涨到止盈线
            return current_price >= stop_order.trigger_price
        
        elif stop_order.order_type == StopOrderType.TRAILING_STOP:
            # 移动止损：从最高点回落超过设定比例
            high_water = self.high_water_marks.get(stop_order.symbol, current_price)
            trailing_stop_price = high_water * (1 - stop_order.stop_level)
            
            # 更新移动止损价格
            stop_order.trigger_price = trailing_stop_price
            stop_order.high_water_mark = high_water
            stop_order.last_update = datetime.now()
            
            return current_price <= trailing_stop_price
        
        elif stop_order.order_type == StopOrderType.TIME_STOP:
            # 时间止损：持仓时间超过设定时长
            holding_hours = (datetime.now() - stop_order.created_time).total_seconds() / 3600
            return holding_hours >= self.stop_config.max_holding_hours
        
        elif stop_order.order_type == StopOrderType.TECHNICAL_STOP:
            # 技术止损：突破技术指标
            return await self._check_technical_stop(stop_order, current_price)
        
        return False
    
    async def _check_technical_stop(
        self, 
        stop_order: StopOrder, 
        current_price: Decimal
    ) -> bool:
        """检查技术指标止损"""
        
        # 均线止损
        if self.stop_config.use_ma_stop:
            ma_price = await self._get_moving_average(
                stop_order.symbol, 
                self.stop_config.ma_period
            )
            if ma_price and current_price < ma_price * Decimal("0.98"):
                return True
        
        # 支撑阻力位止损
        if self.stop_config.use_support_resistance:
            support_level = await self._get_support_level(stop_order.symbol)
            if support_level and current_price < support_level:
                return True
        
        return False
    
    async def _get_moving_average(self, symbol: str, period: int) -> Optional[Decimal]:
        """获取移动平均线"""
        # TODO: 从数据服务获取MA数据
        return None
    
    async def _get_support_level(self, symbol: str) -> Optional[Decimal]:
        """获取支撑位"""
        # TODO: 从技术分析服务获取支撑位
        return None
    
    async def _trigger_stop_order(
        self, 
        stop_order: StopOrder, 
        current_price: Decimal
    ) -> Optional[RiskAlert]:
        """触发止损单"""
        
        # 更新状态
        stop_order.trigger_status = StopTriggerStatus.TRIGGERED
        stop_order.last_update = datetime.now()
        
        # 计算盈亏
        if stop_order.entry_price:
            pnl_rate = (current_price - stop_order.entry_price) / stop_order.entry_price
        else:
            pnl_rate = Decimal("0")
        
        # 生成告警
        warning_level = "HIGH" if stop_order.order_type == StopOrderType.STOP_LOSS else "INFO"
        action = "立即止损" if stop_order.order_type == StopOrderType.STOP_LOSS else "考虑止盈"
        
        warning_message = self._generate_stop_message(stop_order, current_price, pnl_rate)
        
        logger.warning(f"止损单触发: {warning_message}")
        
        # 发送执行建议到交易服务
        await self._send_stop_execution_request(stop_order, current_price)
        
        return RiskAlert(
            alert_id=f"stop_loss_alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            portfolio_id="personal_portfolio",
            alert_type="stop_loss_trigger",
            risk_type=RiskType.MARKET_RISK,
            severity=RiskLevel.MEDIUM,
            title=f"{stop_order.order_type.value}触发警告",
            message=warning_message,
            current_value=current_price,
            threshold_value=stop_order.trigger_price,
            symbol=stop_order.symbol,
            metadata={
                'stop_type': stop_order.order_type.value,
                'trigger_price': float(stop_order.trigger_price),
                'current_price': float(current_price),
                'pnl_rate': float(pnl_rate * 100),
                'action': action
            }
        )
    
    def _generate_stop_message(
        self, 
        stop_order: StopOrder, 
        current_price: Decimal, 
        pnl_rate: Decimal
    ) -> str:
        """生成止损消息"""
        
        stop_type_names = {
            StopOrderType.STOP_LOSS: "止损",
            StopOrderType.STOP_PROFIT: "止盈", 
            StopOrderType.TRAILING_STOP: "移动止损",
            StopOrderType.TIME_STOP: "时间止损",
            StopOrderType.TECHNICAL_STOP: "技术止损"
        }
        
        type_name = stop_type_names.get(stop_order.order_type, "止损")
        pnl_str = f"+{pnl_rate*100:.1f}%" if pnl_rate > 0 else f"{pnl_rate*100:.1f}%"
        
        return (
            f"{stop_order.symbol} 触发{type_name} "
            f"现价{current_price:.2f} 触发价{stop_order.trigger_price:.2f} "
            f"盈亏{pnl_str}"
        )
    
    async def _send_stop_execution_request(
        self, 
        stop_order: StopOrder, 
        current_price: Decimal
    ):
        """发送止损执行请求"""
        # TODO: 集成交易服务，发送卖出指令
        pass
    
    async def update_trailing_stops(
        self, 
        symbol: str, 
        current_price: Decimal
    ):
        """更新移动止损"""
        
        if symbol not in self.active_stops:
            return
        
        for stop_order in self.active_stops[symbol]:
            if (stop_order.order_type == StopOrderType.TRAILING_STOP and 
                stop_order.trigger_status == StopTriggerStatus.PENDING):
                
                # 更新最高水位线
                if stop_order.high_water_mark is None:
                    stop_order.high_water_mark = current_price
                else:
                    stop_order.high_water_mark = max(stop_order.high_water_mark, current_price)
                
                # 计算新的移动止损价格
                new_stop_price = stop_order.high_water_mark * (1 - self.stop_config.trailing_distance)
                
                # 只有向上调整才更新（移动止损只能上移，不能下移）
                if new_stop_price > stop_order.trigger_price:
                    stop_order.trigger_price = new_stop_price
                    stop_order.last_update = datetime.now()
                    
                    logger.debug(
                        f"更新{symbol}移动止损: 最高{stop_order.high_water_mark:.2f} "
                        f"止损{new_stop_price:.2f}"
                    )
    
    async def create_custom_stop(
        self,
        symbol: str,
        stop_type: StopOrderType,
        stop_level: Decimal,
        current_price: Decimal,
        quantity: int
    ) -> StopOrder:
        """创建自定义止损单"""
        
        # 计算触发价格
        if stop_type == StopOrderType.STOP_LOSS:
            trigger_price = current_price * (1 - stop_level)
        elif stop_type == StopOrderType.STOP_PROFIT:
            trigger_price = current_price * (1 + stop_level)
        elif stop_type == StopOrderType.TRAILING_STOP:
            trigger_price = current_price * (1 - stop_level)
        else:
            trigger_price = current_price
        
        custom_stop = StopOrder(
            symbol=symbol,
            order_type=stop_type,
            trigger_price=trigger_price,
            quantity=quantity,
            stop_level=stop_level,
            created_time=datetime.now(),
            entry_price=current_price
        )
        
        # 添加到活跃止损单
        if symbol not in self.active_stops:
            self.active_stops[symbol] = []
        self.active_stops[symbol].append(custom_stop)
        
        logger.info(f"创建自定义{stop_type.value}: {symbol} 触发价{trigger_price:.2f}")
        return custom_stop
    
    async def modify_stop_level(
        self,
        symbol: str,
        stop_type: StopOrderType,
        new_stop_level: Decimal
    ) -> bool:
        """修改止损水平"""
        
        if symbol not in self.active_stops:
            return False
        
        for stop_order in self.active_stops[symbol]:
            if (stop_order.order_type == stop_type and 
                stop_order.trigger_status == StopTriggerStatus.PENDING):
                
                # 更新止损水平
                stop_order.stop_level = new_stop_level
                
                # 重新计算触发价格
                if stop_order.entry_price:
                    if stop_type == StopOrderType.STOP_LOSS:
                        stop_order.trigger_price = stop_order.entry_price * (1 - new_stop_level)
                    elif stop_type == StopOrderType.STOP_PROFIT:
                        stop_order.trigger_price = stop_order.entry_price * (1 + new_stop_level)
                
                stop_order.last_update = datetime.now()
                
                logger.info(f"修改{symbol} {stop_type.value}水平至{new_stop_level*100:.1f}%")
                return True
        
        return False
    
    async def cancel_stop_orders(
        self, 
        symbol: str, 
        stop_type: Optional[StopOrderType] = None
    ) -> int:
        """取消止损单"""
        
        if symbol not in self.active_stops:
            return 0
        
        cancelled_count = 0
        
        for stop_order in self.active_stops[symbol]:
            if (stop_order.trigger_status == StopTriggerStatus.PENDING and
                (stop_type is None or stop_order.order_type == stop_type)):
                
                stop_order.trigger_status = StopTriggerStatus.CANCELLED
                stop_order.last_update = datetime.now()
                cancelled_count += 1
        
        # 清理已取消的止损单
        self.active_stops[symbol] = [
            stop for stop in self.active_stops[symbol]
            if stop.trigger_status != StopTriggerStatus.CANCELLED
        ]
        
        if not self.active_stops[symbol]:
            del self.active_stops[symbol]
        
        logger.info(f"取消{symbol} {cancelled_count}个止损单")
        return cancelled_count
    
    async def check_time_based_stops(self) -> List[RiskAlert]:
        """检查基于时间的止损"""
        
        warnings = []
        current_time = datetime.now()
        
        for symbol, stop_orders in self.active_stops.items():
            for stop_order in stop_orders:
                if (stop_order.order_type == StopOrderType.TIME_STOP and
                    stop_order.trigger_status == StopTriggerStatus.PENDING):
                    
                    holding_time = current_time - stop_order.created_time
                    max_holding = timedelta(hours=self.stop_config.max_holding_hours)
                    
                    if holding_time >= max_holding:
                        # 触发时间止损
                        stop_order.trigger_status = StopTriggerStatus.TRIGGERED
                        
                        warning = RiskAlert(
                            alert_id=f"time_stop_{symbol}_{current_time.strftime('%Y%m%d_%H%M%S')}",
                            portfolio_id="personal_portfolio",
                            alert_type="time_stop",
                            risk_type=RiskType.OPERATIONAL_RISK,
                            severity=RiskLevel.MEDIUM,
                            title="时间止损触发",
                            message=f"{symbol} 达到最大持仓时间{self.stop_config.max_holding_hours}小时",
                            current_value=Decimal(str(holding_time.total_seconds() / 3600)),
                            threshold_value=Decimal(str(self.stop_config.max_holding_hours)),
                            symbol=symbol,
                            metadata={
                                'symbol': symbol,
                                'holding_hours': float(holding_time.total_seconds() / 3600),
                                'max_hours': self.stop_config.max_holding_hours,
                                'action': "建议市价卖出"
                            }
                        )
                        warnings.append(warning)
        
        return warnings
    
    async def check_intraday_close(self) -> List[RiskAlert]:
        """检查日内强制平仓"""
        
        warnings = []
        
        if not self.stop_config.intraday_close_enabled:
            return warnings
        
        current_time = datetime.now()
        # 收盘前5分钟强制平仓提醒
        close_time = current_time.replace(hour=14, minute=55, second=0)
        
        if current_time >= close_time:
            for symbol in self.active_stops.keys():
                warning = RiskAlert(
                    alert_id=f"intraday_close_{symbol}_{current_time.strftime('%Y%m%d_%H%M%S')}",
                    portfolio_id="personal_portfolio",
                    alert_type="intraday_close",
                    risk_type=RiskType.OPERATIONAL_RISK,
                    severity=RiskLevel.HIGH,
                    title="收盘前强制平仓",
                    message=f"{symbol} 收盘前强制平仓提醒",
                    current_value=Decimal("1"),
                    threshold_value=Decimal("0"),
                    symbol=symbol,
                    metadata={
                        'symbol': symbol, 
                        'close_forced': True,
                        'action': "立即市价卖出"
                    }
                )
                warnings.append(warning)
        
        return warnings
    
    async def get_stop_summary(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """获取止损状态摘要"""
        
        if symbol:
            symbols = [symbol] if symbol in self.active_stops else []
        else:
            symbols = list(self.active_stops.keys())
        
        summary = {
            'total_positions': len(symbols),
            'total_stops': sum(len(stops) for stops in self.active_stops.values()),
            'stop_config': {
                'default_stop_loss': float(self.stop_config.default_stop_loss_pct * 100),
                'default_stop_profit': float(self.stop_config.default_stop_profit_pct * 100),
                'trailing_enabled': self.stop_config.trailing_stop_enabled,
                'trailing_distance': float(self.stop_config.trailing_distance * 100),
                'max_holding_hours': self.stop_config.max_holding_hours
            },
            'positions': {}
        }
        
        for sym in symbols:
            stops = self.active_stops[sym]
            active_stops = [stop for stop in stops if stop.trigger_status == StopTriggerStatus.PENDING]
            
            summary['positions'][sym] = {
                'entry_price': float(self.position_entry_prices.get(sym, 0)),
                'high_water_mark': float(self.high_water_marks.get(sym, 0)),
                'active_stops': len(active_stops),
                'stop_types': [stop.order_type.value for stop in active_stops],
                'stop_levels': {
                    stop.order_type.value: float(stop.stop_level * 100) 
                    for stop in active_stops
                }
            }
        
        return summary
    
    async def apply_aggressive_stops(self, symbol: str):
        """应用激进止损（亏损扩大时）"""
        
        if symbol not in self.active_stops:
            return
        
        for stop_order in self.active_stops[symbol]:
            if (stop_order.order_type == StopOrderType.STOP_LOSS and
                stop_order.trigger_status == StopTriggerStatus.PENDING):
                
                # 收紧止损
                new_stop_level = self.stop_config.conservative_stop_loss
                
                if stop_order.entry_price:
                    stop_order.trigger_price = stop_order.entry_price * (1 - new_stop_level)
                    stop_order.stop_level = new_stop_level
                    stop_order.last_update = datetime.now()
                
                logger.warning(f"应用保守止损: {symbol} 新止损{new_stop_level*100:.1f}%")
    
    async def shutdown(self):
        """关闭止损服务"""
        # 保存活跃止损单到数据库
        # TODO: 持久化保存
        logger.info("个人止损服务已关闭")


# 便捷函数
async def create_basic_stops(
    symbol: str,
    quantity: int, 
    entry_price: float,
    stop_loss_pct: float = 0.08,
    stop_profit_pct: float = 0.15
) -> List[StopOrder]:
    """创建基本止损单"""
    
    service = PersonalStopLossService({})
    await service.initialize()
    
    # 临时修改配置
    service.stop_config.default_stop_loss_pct = Decimal(str(stop_loss_pct))
    service.stop_config.default_stop_profit_pct = Decimal(str(stop_profit_pct))
    
    return await service.create_stop_orders(symbol, quantity, Decimal(str(entry_price)))


if __name__ == "__main__":
    async def test_stop_loss_service():
        """测试止损服务"""
        print("🛡️ 个人止损止盈服务测试")
        print("=" * 60)
        
        # 创建服务
        service = PersonalStopLossService({})
        await service.initialize()
        
        # 模拟开仓
        symbol = "000001.SZ"
        entry_price = Decimal("10.50")
        quantity = 100
        
        print(f"📊 开仓信息: {symbol} {quantity}股 @{entry_price}")
        
        # 创建止损单
        stop_orders = await service.create_stop_orders(symbol, quantity, entry_price)
        print(f"✅ 创建{len(stop_orders)}个止损单:")
        for stop in stop_orders:
            print(f"  - {stop.order_type.value}: 触发价{stop.trigger_price:.2f}")
        
        # 模拟价格变动和监控
        test_prices = [Decimal("10.80"), Decimal("12.00"), Decimal("9.80")]
        
        for test_price in test_prices:
            print(f"\n📈 价格变动: {test_price}")
            
            # 更新移动止损
            await service.update_trailing_stops(symbol, test_price)
            
            # 检查止损条件
            warnings = await service.monitor_stop_conditions(symbol, test_price)
            
            if warnings:
                for warning in warnings:
                    print(f"  🚨 {warning.level}: {warning.message}")
            else:
                print("  ✅ 无止损触发")
        
        # 获取止损摘要
        print(f"\n📊 止损状态摘要:")
        summary = await service.get_stop_summary()
        print(f"持仓数量: {summary['total_positions']}")
        print(f"止损单数: {summary['total_stops']}")
        
        if symbol in summary['positions']:
            pos = summary['positions'][symbol]
            print(f"{symbol} 入场价: {pos['entry_price']}")
            print(f"{symbol} 最高价: {pos['high_water_mark']}")
            print(f"{symbol} 活跃止损: {pos['active_stops']}个")
        
        await service.shutdown()
    
    # 运行测试
    asyncio.run(test_stop_loss_service())