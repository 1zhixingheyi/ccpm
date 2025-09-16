"""
File Version: v1.0
Created Date: 2025-08-29
Last Modified: 2025-08-29
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: VeighNa Dual Thrust策略实现
Dependencies: vnpy
Status: Production Ready

Description:
    Dual Thrust日内突破策略的VeighNa实现，基于前N日的最高价、最低价、
    收盘价计算开盘区间，结合动态止损和时间管理的完整交易系统。

Change History:
- v1.0 (2025-08-29): 初始版本，借鉴VeighNa官方实现的优秀设计
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, time
import talib

from vnpy.app.cta_strategy import (
    CtaTemplate,
    StopOrder,
    TickData,
    BarData,
    TradeData,
    OrderData,
    BarGenerator,
    ArrayManager,
)
from vnpy.trader.constant import Direction, Status, Interval
from vnpy.trader.utility import BarGenerator, ArrayManager


class DualThrustStrategy(CtaTemplate):
    """
    Dual Thrust策略
    
    策略逻辑：
    1. 利用前N个交易日的价格计算今日开盘区间
    2. 突破上轨做多，突破下轨做空
    3. 日内交易，收盘前平仓
    4. 动态止损机制
    """
    
    # 策略参数
    bars_window = 2           # 计算区间的K线数量
    k1 = 0.4                 # 上轨系数
    k2 = 0.4                 # 下轨系数  
    trading_size = 1         # 交易手数
    
    # 止损参数
    trailing_stop = 0.8      # 移动止损系数
    fixed_stop_loss = 200    # 固定止损点数
    
    # 时间管理参数
    start_trading_time = time(9, 30)     # 开始交易时间
    stop_trading_time = time(14, 30)     # 停止交易时间
    close_position_time = time(14, 50)   # 强制平仓时间
    
    # 策略变量
    range_high = 0.0         # 区间最高价
    range_low = 0.0          # 区间最低价
    range_close = 0.0        # 区间收盘价
    
    buy_break = 0.0          # 多头突破价格
    sell_break = 0.0         # 空头突破价格
    buy_setup = False        # 多头信号
    sell_setup = False       # 空头信号
    
    # 止损相关
    long_stop = 0.0          # 多头止损价
    short_stop = 0.0         # 空头止损价
    exit_time = 0            # 出场时间记录
    
    # 内部状态
    intra_trade_high = 0.0   # 日内最高价
    intra_trade_low = 0.0    # 日内最低价
    day_open = 0.0           # 当日开盘价
    
    parameters = [
        "bars_window",
        "k1", 
        "k2",
        "trading_size",
        "trailing_stop",
        "fixed_stop_loss"
    ]
    
    variables = [
        "range_high",
        "range_low", 
        "buy_break",
        "sell_break",
        "buy_setup",
        "sell_setup"
    ]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """初始化策略"""
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)
        
        # K线生成器和数组管理器
        self.bg15 = BarGenerator(self.on_bar, 15, self.on_15min_bar)
        self.am15 = ArrayManager(100)
        
        # 日K线管理器用于计算区间
        self.bg_day = BarGenerator(
            self.on_bar, 
            interval=Interval.DAILY,
            on_window_bar=self.on_daily_bar
        )
        self.am_day = ArrayManager(10)
        
        # 交易状态管理
        self.long_entered = False
        self.short_entered = False
        self.day_trading = True
        
        # 统计信息
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_pnl = 0.0
        self.max_drawdown = 0.0
        
    def on_init(self):
        """策略初始化"""
        self.write_log("Dual Thrust策略初始化")
        self.load_bar(10)  # 加载10天历史数据
        
    def on_start(self):
        """策略启动"""  
        self.write_log("Dual Thrust策略启动")
        
    def on_stop(self):
        """策略停止"""
        self.write_log("Dual Thrust策略停止")
        
    def on_tick(self, tick: TickData):
        """Tick更新"""
        self.bg15.update_tick(tick)
        self.bg_day.update_tick(tick)
        
    def on_bar(self, bar: BarData):
        """分钟K线更新"""
        self.bg15.update_bar(bar)
        self.bg_day.update_bar(bar)
        
    def on_15min_bar(self, bar: BarData):
        """15分钟K线更新 - 主要交易逻辑"""
        # 更新ArrayManager
        self.am15.update_bar(bar)
        if not self.am15.inited:
            return
            
        # 检查交易时间
        current_time = bar.datetime.time()
        
        # 判断是否为新交易日的第一根15分钟线
        if self.is_new_day(bar):
            self.on_new_day(bar)
        
        # 在交易时间内执行策略
        if self.is_trading_time(current_time):
            self.execute_strategy_logic(bar)
        
        # 收盘前强制平仓
        elif current_time >= self.close_position_time:
            self.close_all_positions("收盘强制平仓")
            
        # 更新止损
        self.update_stop_loss(bar)
        
        # 同步界面
        self.put_event()
        
    def on_daily_bar(self, bar: BarData):
        """日K线更新 - 计算交易区间"""
        self.am_day.update_bar(bar)
        if not self.am_day.inited:
            return
            
        # 计算前N日的价格区间
        if len(self.am_day.high_array) >= self.bars_window:
            # 取前N日数据（不包括当天）
            high_array = self.am_day.high_array[-(self.bars_window + 1):-1]
            low_array = self.am_day.low_array[-(self.bars_window + 1):-1] 
            close_array = self.am_day.close_array[-(self.bars_window + 1):-1]
            
            self.range_high = high_array.max()
            self.range_low = low_array.min()
            self.range_close = close_array[-1]  # 昨日收盘价
            
            # 计算突破价格
            range_value = self.range_high - self.range_low
            self.buy_break = self.range_close + self.k1 * range_value
            self.sell_break = self.range_close - self.k2 * range_value
            
            self.write_log(
                f"区间计算完成: 高={self.range_high}, 低={self.range_low}, "
                f"收盘={self.range_close}, 多头突破={self.buy_break}, 空头突破={self.sell_break}"
            )
            
    def is_new_day(self, bar: BarData) -> bool:
        """判断是否为新交易日"""
        # 简化判断：如果当前时间接近开盘时间且无持仓，认为是新交易日
        current_time = bar.datetime.time()
        return (current_time <= time(9, 45) and 
                not self.long_entered and not self.short_entered)
    
    def on_new_day(self, bar: BarData):
        """新交易日处理"""
        # 重置日内状态
        self.long_entered = False
        self.short_entered = False
        self.intra_trade_high = bar.high_price
        self.intra_trade_low = bar.low_price
        self.day_open = bar.open_price
        
        # 重置止损价格
        self.long_stop = 0.0
        self.short_stop = 0.0
        
        self.write_log(f"新交易日开始，开盘价: {self.day_open}")
        
    def is_trading_time(self, current_time: time) -> bool:
        """判断是否在交易时间内"""
        return (self.start_trading_time <= current_time <= self.stop_trading_time)
        
    def execute_strategy_logic(self, bar: BarData):
        """执行策略主逻辑"""
        # 更新日内高低点
        self.intra_trade_high = max(self.intra_trade_high, bar.high_price)
        self.intra_trade_low = min(self.intra_trade_low, bar.low_price)
        
        # 检查突破信号
        self.check_breakout_signals(bar)
        
        # 无持仓时检查入场信号
        if self.pos == 0:
            self.check_entry_signals(bar)
        
        # 持仓时检查出场信号
        else:
            self.check_exit_signals(bar)
            
    def check_breakout_signals(self, bar: BarData):
        """检查突破信号"""
        # 向上突破
        if bar.close_price > self.buy_break and not self.buy_setup:
            self.buy_setup = True
            self.sell_setup = False
            self.write_log(f"多头突破信号: {bar.close_price} > {self.buy_break}")
            
        # 向下突破  
        elif bar.close_price < self.sell_break and not self.sell_setup:
            self.sell_setup = True
            self.buy_setup = False
            self.write_log(f"空头突破信号: {bar.close_price} < {self.sell_break}")
            
    def check_entry_signals(self, bar: BarData):
        """检查入场信号"""
        # 多头入场
        if self.buy_setup and not self.long_entered:
            self.buy(bar.close_price + 1, self.trading_size)
            self.long_entered = True
            
            # 设置止损价
            self.long_stop = bar.close_price - self.fixed_stop_loss
            
            self.write_log(f"多头入场: {bar.close_price + 1}, 止损: {self.long_stop}")
            
        # 空头入场
        elif self.sell_setup and not self.short_entered:
            self.short(bar.close_price - 1, self.trading_size)
            self.short_entered = True
            
            # 设置止损价
            self.short_stop = bar.close_price + self.fixed_stop_loss
            
            self.write_log(f"空头入场: {bar.close_price - 1}, 止损: {self.short_stop}")
            
    def check_exit_signals(self, bar: BarData):
        """检查出场信号"""
        # 多头出场信号
        if self.pos > 0:
            # 止损出场
            if bar.close_price <= self.long_stop:
                self.sell(bar.close_price - 1, abs(self.pos))
                self.write_log(f"多头止损出场: {bar.close_price - 1}")
                
        # 空头出场信号  
        elif self.pos < 0:
            # 止损出场
            if bar.close_price >= self.short_stop:
                self.cover(bar.close_price + 1, abs(self.pos))
                self.write_log(f"空头止损出场: {bar.close_price + 1}")
                
    def update_stop_loss(self, bar: BarData):
        """更新移动止损"""
        if self.pos > 0:  # 多头移动止损
            new_stop = self.intra_trade_high - self.trailing_stop * (self.intra_trade_high - self.day_open)
            if new_stop > self.long_stop:
                self.long_stop = new_stop
                
        elif self.pos < 0:  # 空头移动止损
            new_stop = self.intra_trade_low + self.trailing_stop * (self.day_open - self.intra_trade_low)
            if new_stop < self.short_stop:
                self.short_stop = new_stop
                
    def close_all_positions(self, reason: str):
        """关闭所有持仓"""
        if self.pos > 0:
            self.sell(self.am15.close[-1] - 1, abs(self.pos))
        elif self.pos < 0:
            self.cover(self.am15.close[-1] + 1, abs(self.pos))
            
        if self.pos != 0:
            self.write_log(f"平仓原因: {reason}")
            
    def on_order(self, order: OrderData):
        """订单状态更新"""
        pass
        
    def on_trade(self, trade: TradeData):
        """成交回报"""
        # 更新统计
        self.total_trades += 1
        
        if trade.direction == Direction.LONG:
            self.write_log(f"买入成交: {trade.price} x {trade.volume}")
        else:
            self.write_log(f"卖出成交: {trade.price} x {trade.volume}")
            
        # 同步界面
        self.put_event()
        
    def on_stop_order(self, stop_order: StopOrder):
        """停止单更新"""
        pass
        
    def get_strategy_stats(self) -> Dict[str, Any]:
        """获取策略统计"""
        win_rate = self.winning_trades / max(self.total_trades, 1)
        
        return {
            "策略名称": "Dual Thrust",
            "总交易次数": self.total_trades,
            "盈利次数": self.winning_trades,
            "亏损次数": self.losing_trades,
            "胜率": f"{win_rate:.2%}",
            "当前持仓": self.pos,
            "区间高点": self.range_high,
            "区间低点": self.range_low,
            "多头突破价": self.buy_break,
            "空头突破价": self.sell_break,
            "多头止损价": self.long_stop,
            "空头止损价": self.short_stop
        }


class DualThrustOptimizer:
    """Dual Thrust策略优化器"""
    
    def __init__(self):
        self.k1_range = (0.1, 0.8, 0.1)
        self.k2_range = (0.1, 0.8, 0.1)
        self.bars_window_range = (1, 5, 1)
        
    def generate_parameter_combinations(self) -> List[Dict[str, float]]:
        """生成参数组合"""
        combinations = []
        
        k1_values = self._generate_range(*self.k1_range)
        k2_values = self._generate_range(*self.k2_range)
        window_values = self._generate_range(*self.bars_window_range)
        
        for k1 in k1_values:
            for k2 in k2_values:
                for window in window_values:
                    combinations.append({
                        "k1": k1,
                        "k2": k2,
                        "bars_window": int(window)
                    })
                    
        return combinations
    
    def _generate_range(self, start: float, end: float, step: float) -> List[float]:
        """生成数值范围"""
        values = []
        current = start
        while current <= end:
            values.append(current)
            current += step
        return values
    
    def evaluate_parameters(self, params: Dict[str, float], 
                          backtest_results: Dict[str, float]) -> float:
        """评估参数组合"""
        # 综合评分：收益率 * 夏普比率 * (1 - 最大回撤)
        total_return = backtest_results.get("total_return", 0)
        sharpe_ratio = backtest_results.get("sharpe_ratio", 0)
        max_drawdown = backtest_results.get("max_drawdown", 1)
        
        score = total_return * sharpe_ratio * (1 - max_drawdown)
        return score
    
    def find_optimal_parameters(self, backtest_func) -> Dict[str, Any]:
        """寻找最优参数"""
        combinations = self.generate_parameter_combinations()
        best_score = -float('inf')
        best_params = None
        best_results = None
        
        for params in combinations:
            try:
                results = backtest_func(params)
                score = self.evaluate_parameters(params, results)
                
                if score > best_score:
                    best_score = score
                    best_params = params
                    best_results = results
                    
            except Exception as e:
                continue
                
        return {
            "best_parameters": best_params,
            "best_score": best_score,
            "backtest_results": best_results
        }