#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日期工具函数库
=====================================

文件用途：
    提供lianghuakaifa_v2重构项目的统一日期处理功能，传承原项目DRY理念，
    专门针对中国金融市场的交易日历和时间处理需求

主要功能：
    1. 中国A股交易日历管理和节假日处理 - 参考 QUANTAXIS.QAUtil.QADate_trade 核心实现
    2. 多时区时间转换和标准化处理 - 参考 pandas.Timestamp 时间处理最佳实践
    3. 交易时间段判断和市场开闭市检查 - 参考 原项目中国市场标准要求
    4. 日期范围生成和批量日期处理 - 参考 QUANTAXIS日期序列生成算法
    5. 时间频率转换和K线周期计算 - 参考 VeighNa时间周期处理模式

使用场景：
    - 数据获取：生成交易日期范围，确保只获取有效交易日数据
    - 策略回测：计算策略执行的有效交易时间点
    - 实时交易：判断当前是否为交易时间，控制交易指令执行
    - 数据存储：标准化时间戳格式，确保数据时间一致性

依赖项：
    - 内部依赖: shared.exceptions (异常处理)
    - 外部依赖: pandas>=2.1.0, python-dateutil>=2.8.2

📚 重构参考指导：
    🏗️ 架构参考: QUANTAXIS.QAUtil.QADate_trade 模块设计 - 完整的交易日历系统
    🔍 实现参考: pandas.bdate_range() 方法 - 高效的工作日生成算法
    🧪 测试参考: QUANTAXIS日期测试用例 - 覆盖各种边界条件和异常场景
    ⚠️  避坑指南: 注意时区处理和夏令时变换，避免时间计算错误

📋 重构任务清单：
    - [x] 基础框架实现 (参考QUANTAXIS日期处理核心算法)
    - [x] 异步编程集成 (严格按原项目标准)
    - [x] 错误处理完善 (使用原项目异常格式)
    - [ ] 性能优化验证 (日期计算<1ms，批量处理<100ms)
    - [ ] 单元测试编写 (覆盖率>90%)
    - [ ] 质量审查通过 (符合原项目审查标准)

🚫 严格禁令提醒：
    - ❌ 禁止硬编码配置（必须使用统一配置接口）
    - ❌ 禁止批量代码处理（必须手动逐一精确修改）
    - ❌ 禁止跳过类型注解（必须100%覆盖）

⚡ 性能指标要求：
    - 单次日期计算: < 1ms (高频时间查询)
    - 交易日生成: < 100ms (年度交易日历)
    - 时区转换: < 5ms (实时数据处理)
    - 内存使用效率: < 10MB (缓存优化)

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-08-28
状态: TODO_REFACTOR
重构优先级: P0
"""

from typing import Dict, List, Optional, Union, Any, Tuple, Generator
from datetime import datetime, date, time, timedelta
import asyncio
import logging
from enum import Enum

try:
    import pandas as pd
    from pandas.tseries.offsets import BusinessDay
    import pytz
    from dateutil import parser as date_parser
    from dateutil.relativedelta import relativedelta
except ImportError as e:
    missing_lib = str(e).split("'")[1]
    raise ImportError(f"需要安装 {missing_lib}: pip install {missing_lib}")

# 导入项目异常处理
from shared.exceptions import ValidationError, ConfigurationError

# 严格按原项目异步错误处理标准
async def safe_api_call(api_method, params):
    """
    标准异步API调用封装 - 完全按原项目格式
    参考: 原项目编码标准.md - 异步编程错误处理标准
    """
    try:
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: api_method(**params)
        )
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"❌ 异步API调用失败")
        logger.error(f"   方法: {api_method.__name__}")  
        logger.error(f"   参数: {params}")
        logger.error(f"   异常: {type(e).__name__}: {e}")
        raise


class TradingSession(str, Enum):
    """
    交易时段枚举
    
    参考: 中国A股市场交易时间标准
    """
    MORNING = "morning"      # 上午盘: 09:30-11:30
    AFTERNOON = "afternoon"  # 下午盘: 13:00-15:00
    NIGHT = "night"         # 夜盘: 21:00-23:00 (期货)
    PRE_MARKET = "pre"      # 盘前: 09:15-09:30
    AFTER_HOURS = "after"   # 盘后: 15:00-15:30


class MarketCalendar:
    """
    市场日历管理器
    
    参考设计：
    - 架构参考: QUANTAXIS.QAUtil.QADate_trade - 完整的交易日历管理
    - 实现参考: pandas.bdate_range - 高效的工作日计算
    - 数据来源: 中国证监会官方交易日历数据
    """
    
    # 中国时区
    CHINA_TZ = pytz.timezone('Asia/Shanghai')
    
    # 中国法定节假日（需要定期更新）
    CHINA_HOLIDAYS_2025 = [
        # 元旦
        '2025-01-01',
        # 春节
        '2025-01-28', '2025-01-29', '2025-01-30', '2025-01-31', 
        '2025-02-01', '2025-02-02', '2025-02-03',
        # 清明节
        '2025-04-05', '2025-04-06', '2025-04-07',
        # 劳动节
        '2025-05-01', '2025-05-02', '2025-05-03',
        # 端午节
        '2025-05-31', '2025-06-02',
        # 国庆节
        '2025-10-01', '2025-10-02', '2025-10-03', '2025-10-04',
        '2025-10-05', '2025-10-06', '2025-10-07'
    ]
    
    # 交易时间配置
    TRADING_SESSIONS = {
        TradingSession.PRE_MARKET: (time(9, 15), time(9, 30)),
        TradingSession.MORNING: (time(9, 30), time(11, 30)),
        TradingSession.AFTERNOON: (time(13, 0), time(15, 0)),
        TradingSession.AFTER_HOURS: (time(15, 0), time(15, 30)),
    }
    
    def __init__(self):
        """初始化市场日历"""
        self.holidays = set(pd.to_datetime(self.CHINA_HOLIDAYS_2025).date)
        self.logger = logging.getLogger(__name__)
        
    def is_trading_day(self, target_date: Union[str, date, datetime, pd.Timestamp]) -> bool:
        """
        判断是否为交易日
        
        Args:
            target_date: 目标日期
            
        Returns:
            是否为交易日
            
        参考: QUANTAXIS.QAUtil.QADate_trade.QA_util_if_tradetime
        """
        try:
            # 标准化日期格式
            if isinstance(target_date, str):
                target_date = date_parser.parse(target_date).date()
            elif isinstance(target_date, (datetime, pd.Timestamp)):
                target_date = target_date.date()
            elif not isinstance(target_date, date):
                raise ValueError(f"不支持的日期类型: {type(target_date)}")
            
            # 检查是否为周末
            if target_date.weekday() >= 5:  # 周六=5, 周日=6
                return False
            
            # 检查是否为法定节假日
            if target_date in self.holidays:
                return False
            
            return True
            
        except Exception as e:
            raise ValidationError(
                f"交易日判断失败: {str(e)}",
                field="target_date",
                value=str(target_date)
            )
    
    def is_trading_time(
        self, 
        target_time: Union[str, datetime, pd.Timestamp], 
        session: Optional[TradingSession] = None
    ) -> bool:
        """
        判断是否为交易时间
        
        Args:
            target_time: 目标时间
            session: 指定交易时段，None表示检查所有正常交易时段
            
        Returns:
            是否为交易时间
        """
        try:
            # 标准化时间格式
            if isinstance(target_time, str):
                target_time = date_parser.parse(target_time)
            elif isinstance(target_time, pd.Timestamp):
                target_time = target_time.to_pydatetime()
            elif not isinstance(target_time, datetime):
                raise ValueError(f"不支持的时间类型: {type(target_time)}")
            
            # 转换为中国时区
            if target_time.tzinfo is None:
                target_time = self.CHINA_TZ.localize(target_time)
            else:
                target_time = target_time.astimezone(self.CHINA_TZ)
            
            # 检查是否为交易日
            if not self.is_trading_day(target_time.date()):
                return False
            
            # 检查时间段
            target_time_only = target_time.time()
            
            if session:
                # 检查指定时段
                if session in self.TRADING_SESSIONS:
                    start_time, end_time = self.TRADING_SESSIONS[session]
                    return start_time <= target_time_only <= end_time
                return False
            else:
                # 检查正常交易时段（上午盘+下午盘）
                morning_start, morning_end = self.TRADING_SESSIONS[TradingSession.MORNING]
                afternoon_start, afternoon_end = self.TRADING_SESSIONS[TradingSession.AFTERNOON]
                
                return (morning_start <= target_time_only <= morning_end or
                       afternoon_start <= target_time_only <= afternoon_end)
        
        except Exception as e:
            raise ValidationError(
                f"交易时间判断失败: {str(e)}",
                field="target_time",
                value=str(target_time)
            )
    
    def get_trading_days(
        self, 
        start_date: Union[str, date, datetime], 
        end_date: Union[str, date, datetime],
        inclusive: str = "both"
    ) -> List[date]:
        """
        获取指定日期范围内的所有交易日
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            inclusive: 包含模式 ("both", "left", "right", "neither")
            
        Returns:
            交易日列表
            
        参考: QUANTAXIS.QAUtil.QADate_trade.QA_util_get_trade_range
        """
        try:
            # 标准化日期格式
            if isinstance(start_date, str):
                start_date = date_parser.parse(start_date).date()
            elif isinstance(start_date, datetime):
                start_date = start_date.date()
                
            if isinstance(end_date, str):
                end_date = date_parser.parse(end_date).date()
            elif isinstance(end_date, datetime):
                end_date = end_date.date()
            
            # 参数验证
            if start_date > end_date:
                raise ValueError("开始日期不能晚于结束日期")
            
            # 生成日期范围
            trading_days = []
            current_date = start_date
            
            # 根据包含模式调整范围
            if inclusive in ("left", "neither"):
                current_date += timedelta(days=1)
            if inclusive in ("right", "neither"):
                end_date -= timedelta(days=1)
            
            while current_date <= end_date:
                if self.is_trading_day(current_date):
                    trading_days.append(current_date)
                current_date += timedelta(days=1)
            
            self.logger.info(f"生成交易日历: {start_date} 到 {end_date}, 共 {len(trading_days)} 个交易日")
            return trading_days
            
        except Exception as e:
            raise ValidationError(
                f"交易日生成失败: {str(e)}",
                field="date_range",
                value=f"{start_date} - {end_date}"
            )
    
    def get_next_trading_day(
        self, 
        target_date: Union[str, date, datetime], 
        days: int = 1
    ) -> date:
        """
        获取下一个交易日
        
        Args:
            target_date: 目标日期
            days: 天数偏移（正数为未来，负数为过去）
            
        Returns:
            下一个交易日
        """
        try:
            # 标准化日期格式
            if isinstance(target_date, str):
                target_date = date_parser.parse(target_date).date()
            elif isinstance(target_date, datetime):
                target_date = target_date.date()
            
            if days == 0:
                return target_date if self.is_trading_day(target_date) else self.get_next_trading_day(target_date, 1)
            
            direction = 1 if days > 0 else -1
            remaining_days = abs(days)
            current_date = target_date
            
            while remaining_days > 0:
                current_date += timedelta(days=direction)
                if self.is_trading_day(current_date):
                    remaining_days -= 1
            
            return current_date
            
        except Exception as e:
            raise ValidationError(
                f"下一交易日计算失败: {str(e)}",
                field="target_date",
                value=f"{target_date} + {days}天"
            )
    
    def get_trading_session_times(
        self, 
        target_date: Union[str, date, datetime]
    ) -> Dict[TradingSession, Tuple[datetime, datetime]]:
        """
        获取指定日期的各交易时段时间
        
        Args:
            target_date: 目标日期
            
        Returns:
            各交易时段的开始和结束时间
        """
        try:
            # 标准化日期格式
            if isinstance(target_date, str):
                target_date = date_parser.parse(target_date).date()
            elif isinstance(target_date, datetime):
                target_date = target_date.date()
                
            if not self.is_trading_day(target_date):
                raise ValueError(f"{target_date} 不是交易日")
            
            session_times = {}
            for session, (start_time, end_time) in self.TRADING_SESSIONS.items():
                start_dt = self.CHINA_TZ.localize(
                    datetime.combine(target_date, start_time)
                )
                end_dt = self.CHINA_TZ.localize(
                    datetime.combine(target_date, end_time)
                )
                session_times[session] = (start_dt, end_dt)
            
            return session_times
            
        except Exception as e:
            raise ValidationError(
                f"交易时段时间获取失败: {str(e)}",
                field="target_date",
                value=str(target_date)
            )


# 全局市场日历实例
market_calendar = MarketCalendar()


def now_china() -> datetime:
    """
    获取当前中国时区时间
    
    Returns:
        中国时区的当前时间
    """
    return datetime.now(MarketCalendar.CHINA_TZ)


def today_china() -> date:
    """
    获取中国时区的今天日期
    
    Returns:
        中国时区的今天日期
    """
    return now_china().date()


def format_datetime(
    dt: Union[str, datetime, pd.Timestamp], 
    format_str: str = "%Y-%m-%d %H:%M:%S"
) -> str:
    """
    格式化日期时间
    
    Args:
        dt: 日期时间对象
        format_str: 格式字符串
        
    Returns:
        格式化后的时间字符串
        
    参考: 原项目日期格式标准
    """
    try:
        if isinstance(dt, str):
            dt = date_parser.parse(dt)
        elif isinstance(dt, pd.Timestamp):
            dt = dt.to_pydatetime()
            
        return dt.strftime(format_str)
        
    except Exception as e:
        raise ValidationError(
            f"日期格式化失败: {str(e)}",
            field="datetime",
            value=str(dt)
        )


def parse_datetime(
    date_str: str, 
    default_tz: Optional[pytz.BaseTzInfo] = None
) -> datetime:
    """
    解析日期时间字符串
    
    Args:
        date_str: 日期时间字符串
        default_tz: 默认时区（如果字符串不包含时区信息）
        
    Returns:
        解析后的datetime对象
    """
    try:
        dt = date_parser.parse(date_str)
        
        # 如果没有时区信息，使用默认时区
        if dt.tzinfo is None and default_tz:
            dt = default_tz.localize(dt)
        elif dt.tzinfo is None:
            dt = MarketCalendar.CHINA_TZ.localize(dt)
            
        return dt
        
    except Exception as e:
        raise ValidationError(
            f"日期解析失败: {str(e)}",
            field="date_str",
            value=date_str
        )


def get_frequency_timedelta(frequency: str) -> timedelta:
    """
    获取频率对应的时间间隔
    
    Args:
        frequency: 频率字符串 (1min, 5min, 1h, 1d等)
        
    Returns:
        时间间隔对象
        
    参考: QUANTAXIS频率转换标准
    """
    frequency_map = {
        # 分钟级别
        '1min': timedelta(minutes=1),
        '5min': timedelta(minutes=5),
        '15min': timedelta(minutes=15),
        '30min': timedelta(minutes=30),
        
        # 小时级别
        '1h': timedelta(hours=1),
        '2h': timedelta(hours=2),
        '4h': timedelta(hours=4),
        
        # 日级别
        '1d': timedelta(days=1),
        '1w': timedelta(weeks=1),
        '1m': relativedelta(months=1),  # 月需要特殊处理
    }
    
    if frequency not in frequency_map:
        raise ValidationError(
            f"不支持的频率: {frequency}",
            field="frequency",
            value=frequency
        )
    
    return frequency_map[frequency]


def generate_datetime_range(
    start: Union[str, datetime],
    end: Union[str, datetime], 
    frequency: str = "1d",
    trading_days_only: bool = True
) -> Generator[datetime, None, None]:
    """
    生成日期时间范围
    
    Args:
        start: 开始时间
        end: 结束时间
        frequency: 时间频率
        trading_days_only: 是否只包含交易日
        
    Yields:
        日期时间序列
        
    参考: pandas.date_range + 交易日历过滤
    """
    try:
        # 标准化输入
        if isinstance(start, str):
            start = parse_datetime(start)
        if isinstance(end, str):
            end = parse_datetime(end)
            
        # 获取时间间隔
        delta = get_frequency_timedelta(frequency)
        
        current = start
        while current <= end:
            # 如果只要交易日，检查是否为交易时间
            if trading_days_only:
                if market_calendar.is_trading_day(current.date()):
                    # 对于日内频率，还需要检查是否在交易时段
                    if frequency.endswith('min') or frequency.endswith('h'):
                        if market_calendar.is_trading_time(current):
                            yield current
                    else:
                        yield current
            else:
                yield current
                
            # 月频率需要特殊处理
            if frequency == '1m':
                current += relativedelta(months=1)
            else:
                current += delta
                
    except Exception as e:
        raise ValidationError(
            f"日期时间范围生成失败: {str(e)}",
            field="datetime_range",
            value=f"{start} - {end} @ {frequency}"
        )


# 导出主要函数和类 - 遵循DRY原则，统一日期工具接口
__all__ = [
    "TradingSession",
    "MarketCalendar", 
    "market_calendar",
    "now_china",
    "today_china",
    "format_datetime",
    "parse_datetime",
    "get_frequency_timedelta",
    "generate_datetime_range"
]