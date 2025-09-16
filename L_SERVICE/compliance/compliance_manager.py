"""
合规管理模块
===========

A股市场程序化交易合规管理系统，确保交易行为符合监管要求

核心功能:
- 程序化交易报备
- 交易行为监控
- 风险限制管理
- 合规报告生成
- 违规预警处理
- 投资者适当性管理

监管机构:
- 中国证监会 (CSRC)
- 上海证券交易所 (SSE)
- 深圳证券交易所 (SZSE)
- 北京证券交易所 (BSE)

作者: 量化策略开发团队
版本: v1.0
创建时间: 2025-08-31
"""

import asyncio
import time
import json
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta, date
import logging
from collections import defaultdict, deque

from shared.models.trading_models import Order, Position, Account, TradeRecord
from shared.models.compliance_models import (
    ComplianceRule, ComplianceViolation, ComplianceReport,
    InvestorProfile, TradingLimit, RegulatoryFiling
)
from shared.utils.monitoring import PerformanceMonitor
from shared.utils.exceptions import ComplianceError, RegulatoryViolationError


class MarketSegment(Enum):
    """市场板块"""
    MAIN_BOARD = "main_board"        # 主板
    CHINEXT = "chinext"              # 创业板
    STAR_MARKET = "star_market"      # 科创板  
    BEIJING_STOCK = "beijing_stock"  # 北交所
    NEW_THIRD_BOARD = "new_third"    # 新三板


class InvestorType(Enum):
    """投资者类型"""
    INDIVIDUAL = "individual"        # 个人投资者
    PROFESSIONAL = "professional"    # 专业投资者
    INSTITUTIONAL = "institutional"  # 机构投资者
    QUALIFIED = "qualified"          # 合格投资者


class ComplianceRuleType(Enum):
    """合规规则类型"""
    POSITION_LIMIT = "position_limit"          # 持仓限制
    TRADING_VOLUME = "trading_volume"          # 交易量限制
    PRICE_MANIPULATION = "price_manipulation" # 价格操纵检查
    INSIDER_TRADING = "insider_trading"       # 内幕交易检查
    CONCENTRATION = "concentration"           # 集中度限制
    FREQUENCY = "frequency"                   # 交易频率限制
    MARGIN_TRADING = "margin_trading"         # 融资融券限制
    DISCLOSURE = "disclosure"                 # 信息披露
    COOLING_PERIOD = "cooling_period"         # 冷静期限制


class ViolationSeverity(Enum):
    """违规严重程度"""
    LOW = "low"           # 低风险提醒
    MEDIUM = "medium"     # 中风险警告
    HIGH = "high"         # 高风险限制
    CRITICAL = "critical" # 严重违规，停止交易


@dataclass
class TradingStatistics:
    """交易统计"""
    daily_volume: float = 0.0          # 日成交量
    daily_turnover: float = 0.0        # 日成交额
    transaction_count: int = 0         # 交易笔数
    avg_order_size: float = 0.0        # 平均订单规模
    concentration_ratio: float = 0.0   # 集中度比例
    frequency_score: float = 0.0       # 频率评分
    last_updated: datetime = field(default_factory=datetime.now)


@dataclass
class ComplianceConfig:
    """合规配置"""
    # 持仓限制
    max_single_position_ratio: float = 0.05      # 单一标的最大持仓5%
    max_total_concentration: float = 0.20        # 总集中度限制20%
    
    # 交易量限制
    max_daily_volume_ratio: float = 0.10         # 日最大成交量比例10%
    max_single_order_ratio: float = 0.01         # 单笔订单最大比例1%
    
    # 交易频率限制
    max_orders_per_minute: int = 20              # 每分钟最大订单数
    max_orders_per_hour: int = 500               # 每小时最大订单数
    max_orders_per_day: int = 5000               # 每日最大订单数
    
    # 价格限制
    max_price_impact: float = 0.05               # 最大价格冲击5%
    min_order_amount: float = 1000.0             # 最小订单金额
    max_order_amount: float = 10000000.0         # 最大订单金额
    
    # 特殊板块限制
    star_market_min_assets: float = 500000.0     # 科创板最低资产要求50万
    chinext_min_assets: float = 100000.0         # 创业板最低资产要求10万
    
    # 程序化交易限制
    algo_trading_threshold: float = 1000000.0    # 程序化交易报备阈值
    cooling_period_hours: int = 24               # 冷静期小时数


class ComplianceRuleEngine:
    """合规规则引擎"""
    
    def __init__(self, config: ComplianceConfig = None):
        self.config = config or ComplianceConfig()
        self.logger = logging.getLogger(__name__ + ".RuleEngine")
        
        # 规则注册表
        self.rules: Dict[ComplianceRuleType, ComplianceRule] = {}
        self._initialize_default_rules()
    
    def _initialize_default_rules(self):
        """初始化默认合规规则"""
        
        # 持仓限制规则
        self.rules[ComplianceRuleType.POSITION_LIMIT] = ComplianceRule(
            rule_type=ComplianceRuleType.POSITION_LIMIT,
            name="单一持仓限制",
            description="单一标的持仓不得超过总资产的5%",
            parameters={
                "max_position_ratio": self.config.max_single_position_ratio,
                "check_frequency": "real_time"
            },
            is_active=True,
            severity=ViolationSeverity.HIGH
        )
        
        # 交易量限制规则
        self.rules[ComplianceRuleType.TRADING_VOLUME] = ComplianceRule(
            rule_type=ComplianceRuleType.TRADING_VOLUME,
            name="交易量限制",
            description="日交易量不得超过股票日成交量的10%",
            parameters={
                "max_volume_ratio": self.config.max_daily_volume_ratio,
                "time_window": "1d"
            },
            is_active=True,
            severity=ViolationSeverity.MEDIUM
        )
        
        # 交易频率限制规则
        self.rules[ComplianceRuleType.FREQUENCY] = ComplianceRule(
            rule_type=ComplianceRuleType.FREQUENCY,
            name="交易频率限制",
            description="限制高频交易行为",
            parameters={
                "max_orders_per_minute": self.config.max_orders_per_minute,
                "max_orders_per_hour": self.config.max_orders_per_hour,
                "max_orders_per_day": self.config.max_orders_per_day
            },
            is_active=True,
            severity=ViolationSeverity.MEDIUM
        )
        
        # 价格操纵检查规则
        self.rules[ComplianceRuleType.PRICE_MANIPULATION] = ComplianceRule(
            rule_type=ComplianceRuleType.PRICE_MANIPULATION,
            name="价格操纵检查",
            description="检测可能的价格操纵行为",
            parameters={
                "max_price_impact": self.config.max_price_impact,
                "abnormal_pattern_threshold": 0.95
            },
            is_active=True,
            severity=ViolationSeverity.CRITICAL
        )
        
        # 集中度限制规则
        self.rules[ComplianceRuleType.CONCENTRATION] = ComplianceRule(
            rule_type=ComplianceRuleType.CONCENTRATION,
            name="集中度限制",
            description="总持仓集中度不得超过20%",
            parameters={
                "max_concentration": self.config.max_total_concentration,
                "calculation_method": "top_10_holdings"
            },
            is_active=True,
            severity=ViolationSeverity.HIGH
        )
    
    async def check_pre_trade_compliance(
        self,
        order: Order,
        account: Account,
        positions: List[Position]
    ) -> List[ComplianceViolation]:
        """交易前合规检查"""
        violations = []
        
        try:
            # 检查持仓限制
            position_violations = await self._check_position_limits(order, account, positions)
            violations.extend(position_violations)
            
            # 检查交易频率
            frequency_violations = await self._check_trading_frequency(order, account)
            violations.extend(frequency_violations)
            
            # 检查投资者适当性
            suitability_violations = await self._check_investor_suitability(order, account)
            violations.extend(suitability_violations)
            
            # 检查价格合理性
            price_violations = await self._check_price_reasonableness(order)
            violations.extend(price_violations)
            
            return violations
            
        except Exception as e:
            self.logger.error(f"交易前合规检查异常: {e}")
            # 出现异常时，返回阻止交易的违规
            return [ComplianceViolation(
                rule_type=ComplianceRuleType.POSITION_LIMIT,
                severity=ViolationSeverity.CRITICAL,
                description=f"合规检查异常: {e}",
                details={"error": str(e)},
                timestamp=datetime.now()
            )]
    
    async def _check_position_limits(
        self,
        order: Order,
        account: Account,
        positions: List[Position]
    ) -> List[ComplianceViolation]:
        """检查持仓限制"""
        violations = []
        
        try:
            # 获取当前持仓
            current_position = None
            for pos in positions:
                if pos.symbol == order.symbol:
                    current_position = pos
                    break
            
            # 计算新持仓比例
            if order.side.value == "buy":
                order_value = order.quantity * (order.price or 0)
                current_value = current_position.market_value if current_position else 0
                new_position_value = current_value + order_value
                
                position_ratio = new_position_value / account.total_asset if account.total_asset > 0 else 0
                
                rule = self.rules.get(ComplianceRuleType.POSITION_LIMIT)
                max_ratio = rule.parameters["max_position_ratio"] if rule else self.config.max_single_position_ratio
                
                if position_ratio > max_ratio:
                    violations.append(ComplianceViolation(
                        rule_type=ComplianceRuleType.POSITION_LIMIT,
                        severity=ViolationSeverity.HIGH,
                        description=f"单一持仓比例 {position_ratio:.2%} 超过限制 {max_ratio:.2%}",
                        details={
                            "symbol": order.symbol,
                            "current_ratio": position_ratio,
                            "limit_ratio": max_ratio,
                            "order_value": order_value
                        },
                        timestamp=datetime.now()
                    ))
            
            return violations
            
        except Exception as e:
            self.logger.error(f"持仓限制检查异常: {e}")
            return []
    
    async def _check_trading_frequency(self, order: Order, account: Account) -> List[ComplianceViolation]:
        """检查交易频率"""
        violations = []
        
        try:
            # 这里需要从交易历史中获取最近的订单统计
            # 简化实现，实际应该查询数据库
            
            rule = self.rules.get(ComplianceRuleType.FREQUENCY)
            if not rule or not rule.is_active:
                return violations
            
            # 模拟频率检查 (实际应该查询真实数据)
            current_minute_orders = 15  # 模拟值
            max_per_minute = rule.parameters.get("max_orders_per_minute", 20)
            
            if current_minute_orders >= max_per_minute:
                violations.append(ComplianceViolation(
                    rule_type=ComplianceRuleType.FREQUENCY,
                    severity=ViolationSeverity.MEDIUM,
                    description=f"每分钟订单数 {current_minute_orders} 接近限制 {max_per_minute}",
                    details={
                        "current_count": current_minute_orders,
                        "limit": max_per_minute,
                        "time_window": "1_minute"
                    },
                    timestamp=datetime.now()
                ))
            
            return violations
            
        except Exception as e:
            self.logger.error(f"交易频率检查异常: {e}")
            return []
    
    async def _check_investor_suitability(self, order: Order, account: Account) -> List[ComplianceViolation]:
        """检查投资者适当性"""
        violations = []
        
        try:
            # 获取股票所在市场板块
            market_segment = self._get_market_segment(order.symbol)
            
            # 检查特殊板块准入条件
            if market_segment == MarketSegment.STAR_MARKET:
                if account.total_asset < self.config.star_market_min_assets:
                    violations.append(ComplianceViolation(
                        rule_type=ComplianceRuleType.DISCLOSURE,
                        severity=ViolationSeverity.CRITICAL,
                        description=f"科创板交易需要资产不少于50万元",
                        details={
                            "required_assets": self.config.star_market_min_assets,
                            "current_assets": account.total_asset,
                            "market_segment": market_segment.value
                        },
                        timestamp=datetime.now()
                    ))
            
            elif market_segment == MarketSegment.CHINEXT:
                if account.total_asset < self.config.chinext_min_assets:
                    violations.append(ComplianceViolation(
                        rule_type=ComplianceRuleType.DISCLOSURE,
                        severity=ViolationSeverity.HIGH,
                        description=f"创业板交易需要资产不少于10万元",
                        details={
                            "required_assets": self.config.chinext_min_assets,
                            "current_assets": account.total_asset,
                            "market_segment": market_segment.value
                        },
                        timestamp=datetime.now()
                    ))
            
            return violations
            
        except Exception as e:
            self.logger.error(f"投资者适当性检查异常: {e}")
            return []
    
    async def _check_price_reasonableness(self, order: Order) -> List[ComplianceViolation]:
        """检查价格合理性"""
        violations = []
        
        try:
            # 检查订单金额限制
            if order.price and order.quantity:
                order_amount = order.price * order.quantity
                
                if order_amount < self.config.min_order_amount:
                    violations.append(ComplianceViolation(
                        rule_type=ComplianceRuleType.TRADING_VOLUME,
                        severity=ViolationSeverity.LOW,
                        description=f"订单金额 {order_amount:.2f} 低于最小限制 {self.config.min_order_amount}",
                        details={
                            "order_amount": order_amount,
                            "min_amount": self.config.min_order_amount
                        },
                        timestamp=datetime.now()
                    ))
                
                elif order_amount > self.config.max_order_amount:
                    violations.append(ComplianceViolation(
                        rule_type=ComplianceRuleType.TRADING_VOLUME,
                        severity=ViolationSeverity.HIGH,
                        description=f"订单金额 {order_amount:.2f} 超过最大限制 {self.config.max_order_amount}",
                        details={
                            "order_amount": order_amount,
                            "max_amount": self.config.max_order_amount
                        },
                        timestamp=datetime.now()
                    ))
            
            return violations
            
        except Exception as e:
            self.logger.error(f"价格合理性检查异常: {e}")
            return []
    
    def _get_market_segment(self, symbol: str) -> MarketSegment:
        """获取股票所在市场板块"""
        if symbol.endswith(".SZ"):
            if symbol.startswith("00"):
                return MarketSegment.MAIN_BOARD
            elif symbol.startswith("30"):
                return MarketSegment.CHINEXT
            else:
                return MarketSegment.MAIN_BOARD
        elif symbol.endswith(".SH"):
            if symbol.startswith("688"):
                return MarketSegment.STAR_MARKET
            else:
                return MarketSegment.MAIN_BOARD
        elif symbol.endswith(".BJ"):
            return MarketSegment.BEIJING_STOCK
        else:
            return MarketSegment.MAIN_BOARD


class ComplianceMonitor:
    """合规监控器"""
    
    def __init__(self, config: ComplianceConfig = None):
        self.config = config or ComplianceConfig()
        self.logger = logging.getLogger(__name__ + ".Monitor")
        
        # 交易统计
        self.daily_stats: Dict[str, TradingStatistics] = defaultdict(TradingStatistics)
        self.violation_history: deque = deque(maxlen=1000)  # 最近1000个违规记录
        
        # 监控状态
        self.monitoring_active = False
        self.last_check_time = datetime.now()
        
        # 性能监控
        self.performance_monitor = PerformanceMonitor()
    
    async def start_monitoring(self):
        """启动合规监控"""
        self.monitoring_active = True
        self.last_check_time = datetime.now()
        self.logger.info("合规监控已启动")
    
    async def stop_monitoring(self):
        """停止合规监控"""
        self.monitoring_active = False
        self.logger.info("合规监控已停止")
    
    async def record_trade(self, trade: TradeRecord):
        """记录交易"""
        try:
            symbol = trade.symbol
            stats = self.daily_stats[symbol]
            
            # 更新交易统计
            stats.daily_volume += trade.quantity
            stats.daily_turnover += trade.amount
            stats.transaction_count += 1
            stats.avg_order_size = stats.daily_turnover / stats.transaction_count if stats.transaction_count > 0 else 0
            stats.last_updated = datetime.now()
            
            self.logger.debug(f"交易记录已更新: {symbol}, 成交量: {trade.quantity}, 成交额: {trade.amount}")
            
        except Exception as e:
            self.logger.error(f"记录交易异常: {e}")
    
    async def check_post_trade_compliance(
        self,
        trade: TradeRecord,
        account: Account,
        positions: List[Position]
    ) -> List[ComplianceViolation]:
        """交易后合规检查"""
        violations = []
        
        try:
            # 检查异常交易模式
            pattern_violations = await self._check_abnormal_patterns(trade)
            violations.extend(pattern_violations)
            
            # 检查集中度风险
            concentration_violations = await self._check_concentration_risk(positions, account)
            violations.extend(concentration_violations)
            
            # 记录违规
            for violation in violations:
                self.violation_history.append(violation)
                self.logger.warning(f"发现合规违规: {violation.description}")
            
            return violations
            
        except Exception as e:
            self.logger.error(f"交易后合规检查异常: {e}")
            return []
    
    async def _check_abnormal_patterns(self, trade: TradeRecord) -> List[ComplianceViolation]:
        """检查异常交易模式"""
        violations = []
        
        try:
            symbol = trade.symbol
            stats = self.daily_stats[symbol]
            
            # 检查短时间内大量交易
            if stats.transaction_count > 100 and stats.last_updated.date() == datetime.now().date():
                violations.append(ComplianceViolation(
                    rule_type=ComplianceRuleType.FREQUENCY,
                    severity=ViolationSeverity.MEDIUM,
                    description=f"单日交易频率过高: {stats.transaction_count} 笔",
                    details={
                        "symbol": symbol,
                        "transaction_count": stats.transaction_count,
                        "daily_turnover": stats.daily_turnover
                    },
                    timestamp=datetime.now()
                ))
            
            return violations
            
        except Exception as e:
            self.logger.error(f"异常模式检查异常: {e}")
            return []
    
    async def _check_concentration_risk(
        self,
        positions: List[Position],
        account: Account
    ) -> List[ComplianceViolation]:
        """检查集中度风险"""
        violations = []
        
        try:
            if not positions or account.total_asset <= 0:
                return violations
            
            # 计算持仓集中度
            position_values = [pos.market_value for pos in positions]
            position_values.sort(reverse=True)
            
            # 前10大持仓集中度
            top_10_value = sum(position_values[:10])
            concentration_ratio = top_10_value / account.total_asset
            
            if concentration_ratio > self.config.max_total_concentration:
                violations.append(ComplianceViolation(
                    rule_type=ComplianceRuleType.CONCENTRATION,
                    severity=ViolationSeverity.HIGH,
                    description=f"持仓集中度 {concentration_ratio:.2%} 超过限制 {self.config.max_total_concentration:.2%}",
                    details={
                        "concentration_ratio": concentration_ratio,
                        "limit_ratio": self.config.max_total_concentration,
                        "top_10_value": top_10_value,
                        "total_assets": account.total_asset
                    },
                    timestamp=datetime.now()
                ))
            
            return violations
            
        except Exception as e:
            self.logger.error(f"集中度检查异常: {e}")
            return []
    
    def get_daily_statistics(self) -> Dict[str, Any]:
        """获取日交易统计"""
        today = datetime.now().date()
        
        total_stats = {
            "total_symbols": len(self.daily_stats),
            "total_transactions": sum(stats.transaction_count for stats in self.daily_stats.values()),
            "total_volume": sum(stats.daily_volume for stats in self.daily_stats.values()),
            "total_turnover": sum(stats.daily_turnover for stats in self.daily_stats.values()),
            "avg_order_size": 0,
            "top_traded_symbols": [],
            "violation_count": len([v for v in self.violation_history if v.timestamp.date() == today])
        }
        
        # 计算平均订单规模
        if total_stats["total_transactions"] > 0:
            total_stats["avg_order_size"] = total_stats["total_turnover"] / total_stats["total_transactions"]
        
        # 最活跃交易标的
        sorted_symbols = sorted(
            self.daily_stats.items(),
            key=lambda x: x[1].daily_turnover,
            reverse=True
        )[:10]
        
        total_stats["top_traded_symbols"] = [
            {"symbol": symbol, "turnover": stats.daily_turnover, "transactions": stats.transaction_count}
            for symbol, stats in sorted_symbols
        ]
        
        return total_stats
    
    def get_violation_summary(self, days: int = 7) -> Dict[str, Any]:
        """获取违规汇总"""
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_violations = [v for v in self.violation_history if v.timestamp >= cutoff_date]
        
        # 按类型分类
        violations_by_type = defaultdict(int)
        violations_by_severity = defaultdict(int)
        
        for violation in recent_violations:
            violations_by_type[violation.rule_type.value] += 1
            violations_by_severity[violation.severity.value] += 1
        
        return {
            "total_violations": len(recent_violations),
            "violations_by_type": dict(violations_by_type),
            "violations_by_severity": dict(violations_by_severity),
            "recent_violations": [
                {
                    "type": v.rule_type.value,
                    "severity": v.severity.value,
                    "description": v.description,
                    "timestamp": v.timestamp.isoformat()
                }
                for v in list(recent_violations)[-10:]  # 最近10个
            ]
        }


class ComplianceManager:
    """合规管理器 - 统一入口"""
    
    def __init__(self, config: ComplianceConfig = None):
        """初始化合规管理器"""
        self.config = config or ComplianceConfig()
        self.logger = logging.getLogger(__name__)
        
        # 核心组件
        self.rule_engine = ComplianceRuleEngine(self.config)
        self.monitor = ComplianceMonitor(self.config)
        
        # 运行状态
        self.is_running = False
        
        # 统计信息
        self._compliance_stats = {
            "total_checks": 0,
            "passed_checks": 0,
            "violation_count": 0,
            "blocked_trades": 0
        }
    
    async def start(self):
        """启动合规管理器"""
        try:
            await self.monitor.start_monitoring()
            self.is_running = True
            self.logger.info("合规管理器已启动")
        except Exception as e:
            self.logger.error(f"合规管理器启动失败: {e}")
            raise ComplianceError(f"合规管理器启动失败: {e}")
    
    async def stop(self):
        """停止合规管理器"""
        try:
            await self.monitor.stop_monitoring()
            self.is_running = False
            self.logger.info("合规管理器已停止")
        except Exception as e:
            self.logger.error(f"合规管理器停止异常: {e}")
    
    async def check_order_compliance(
        self,
        order: Order,
        account: Account,
        positions: List[Position]
    ) -> Tuple[bool, List[ComplianceViolation]]:
        """检查订单合规性"""
        try:
            self._compliance_stats["total_checks"] += 1
            
            # 交易前合规检查
            violations = await self.rule_engine.check_pre_trade_compliance(order, account, positions)
            
            # 检查是否有阻塞性违规
            blocking_violations = [
                v for v in violations 
                if v.severity in [ViolationSeverity.HIGH, ViolationSeverity.CRITICAL]
            ]
            
            if blocking_violations:
                self._compliance_stats["blocked_trades"] += 1
                self._compliance_stats["violation_count"] += len(blocking_violations)
                
                self.logger.warning(f"订单被合规检查阻止: {order.symbol}, 违规数量: {len(blocking_violations)}")
                return False, violations
            else:
                self._compliance_stats["passed_checks"] += 1
                
                if violations:
                    # 有轻微违规但不阻塞交易
                    self.logger.info(f"订单通过合规检查，有{len(violations)}个轻微违规: {order.symbol}")
                    self._compliance_stats["violation_count"] += len(violations)
                else:
                    self.logger.debug(f"订单完全合规: {order.symbol}")
                
                return True, violations
                
        except Exception as e:
            self.logger.error(f"合规检查异常: {e}")
            self._compliance_stats["blocked_trades"] += 1
            
            # 异常情况下阻止交易
            return False, [ComplianceViolation(
                rule_type=ComplianceRuleType.POSITION_LIMIT,
                severity=ViolationSeverity.CRITICAL,
                description=f"合规检查系统异常: {e}",
                details={"error": str(e)},
                timestamp=datetime.now()
            )]
    
    async def record_trade_completion(
        self,
        trade: TradeRecord,
        account: Account,
        positions: List[Position]
    ):
        """记录交易完成"""
        try:
            # 记录交易到监控系统
            await self.monitor.record_trade(trade)
            
            # 交易后合规检查
            violations = await self.monitor.check_post_trade_compliance(trade, account, positions)
            
            if violations:
                self.logger.warning(f"交易后发现违规: {trade.symbol}, 违规数量: {len(violations)}")
                self._compliance_stats["violation_count"] += len(violations)
            
        except Exception as e:
            self.logger.error(f"记录交易完成异常: {e}")
    
    def get_compliance_report(self) -> Dict[str, Any]:
        """获取合规报告"""
        try:
            # 基础统计
            stats = self._compliance_stats.copy()
            
            # 计算合规率
            if stats["total_checks"] > 0:
                stats["compliance_rate"] = stats["passed_checks"] / stats["total_checks"]
                stats["blocking_rate"] = stats["blocked_trades"] / stats["total_checks"]
            else:
                stats["compliance_rate"] = 1.0
                stats["blocking_rate"] = 0.0
            
            # 监控统计
            daily_stats = self.monitor.get_daily_statistics()
            violation_summary = self.monitor.get_violation_summary()
            
            return {
                "compliance_stats": stats,
                "daily_trading_stats": daily_stats,
                "violation_summary": violation_summary,
                "system_status": {
                    "is_running": self.is_running,
                    "monitoring_active": self.monitor.monitoring_active,
                    "last_check": datetime.now().isoformat()
                },
                "config_summary": {
                    "max_position_ratio": self.config.max_single_position_ratio,
                    "max_concentration": self.config.max_total_concentration,
                    "max_daily_volume_ratio": self.config.max_daily_volume_ratio,
                    "algo_trading_threshold": self.config.algo_trading_threshold
                }
            }
            
        except Exception as e:
            self.logger.error(f"生成合规报告异常: {e}")
            return {
                "error": f"报告生成失败: {e}",
                "timestamp": datetime.now().isoformat()
            }
    
    def update_compliance_config(self, new_config: Dict[str, Any]):
        """更新合规配置"""
        try:
            # 更新配置
            for key, value in new_config.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
                    self.logger.info(f"合规配置已更新: {key} = {value}")
                else:
                    self.logger.warning(f"未知的合规配置项: {key}")
            
            # 重新初始化规则
            self.rule_engine = ComplianceRuleEngine(self.config)
            self.monitor = ComplianceMonitor(self.config)
            
            self.logger.info("合规配置更新完成")
            
        except Exception as e:
            self.logger.error(f"更新合规配置异常: {e}")
            raise ComplianceError(f"配置更新失败: {e}")


# 全局合规管理器实例
_global_compliance_manager: Optional[ComplianceManager] = None


def get_compliance_manager() -> ComplianceManager:
    """获取全局合规管理器实例"""
    global _global_compliance_manager
    if _global_compliance_manager is None:
        _global_compliance_manager = ComplianceManager()
    return _global_compliance_manager


async def initialize_compliance_manager(config: ComplianceConfig = None) -> ComplianceManager:
    """初始化合规管理器"""
    global _global_compliance_manager
    if _global_compliance_manager is not None:
        await _global_compliance_manager.stop()
    
    _global_compliance_manager = ComplianceManager(config)
    await _global_compliance_manager.start()
    return _global_compliance_manager


async def shutdown_compliance_manager():
    """关闭合规管理器"""
    global _global_compliance_manager
    if _global_compliance_manager is not None:
        await _global_compliance_manager.stop()
        _global_compliance_manager = None