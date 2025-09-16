"""
策略工厂模式 - 生产级策略创建和管理核心
=====================================

File Version: v1.0
Created Date: 2025-08-31
Author: Claude策略开发专家团队
Purpose: 生产级策略工厂，支持动态策略创建、注册和管理
Dependencies: strategy_models, strategy_interfaces, 系统配置
Status: Production

Description:
    基于多专家决策系统设计的生产级策略工厂，提供：
    - 策略类型动态注册和创建机制
    - 统一的策略配置验证和管理
    - 策略生命周期管理和监控
    - 支持热插拔和版本控制

Change History:
- v1.0 (2025-08-31): 初始生产版本
    - 实现策略工厂核心架构
    - 支持多种策略类型动态注册
    - 配置验证和性能基准管理
    - 策略创建和生命周期控制
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Type, Union, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import json
import yaml
from pathlib import Path

# 导入基础模型和接口
from L_SERVICE.strategy_service.models.strategy_models import (
    BaseStrategy, StrategyConfig, StrategyType, StrategyStatus,
    StrategyPerformance, TradingSignal, StrategyMetrics
)
from L_SERVICE.strategy_service.interfaces.strategy_interface import IStrategy, IStrategyValidator
from shared.models.data_models import DataResponse
from config.configuration_manager import get_service_config


class StrategyRegistrationError(Exception):
    """策略注册异常"""
    pass


class StrategyCreationError(Exception):
    """策略创建异常"""
    pass


class StrategyValidationError(Exception):
    """策略验证异常"""
    pass


@dataclass
class StrategyTemplate:
    """策略模板定义"""
    strategy_type: StrategyType
    strategy_class: Type[BaseStrategy]
    config_validator: Callable[[Dict], bool]
    default_config: Dict[str, Any]
    performance_benchmark: Dict[str, float]
    description: str
    author: str
    version: str
    created_at: datetime
    dependencies: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


@dataclass
class FactoryStatistics:
    """工厂统计信息"""
    registered_strategies: int
    created_strategies: int
    active_strategies: int
    failed_creations: int
    total_performance_score: float
    average_creation_time: float
    factory_uptime: timedelta


class ConfigValidator:
    """配置验证器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def validate_basic_config(self, config: Dict[str, Any]) -> tuple[bool, List[str]]:
        """基础配置验证"""
        errors = []
        
        # 必需字段检查
        required_fields = ['name', 'symbols', 'risk_params']
        for field in required_fields:
            if field not in config:
                errors.append(f"缺少必需字段: {field}")
        
        # 数据类型验证
        if 'symbols' in config and not isinstance(config['symbols'], list):
            errors.append("symbols必须是列表类型")
        
        if 'risk_params' in config and not isinstance(config['risk_params'], dict):
            errors.append("risk_params必须是字典类型")
            
        # 风险参数验证
        if 'risk_params' in config:
            risk_params = config['risk_params']
            
            # 仓位限制检查
            if 'max_position_size' in risk_params:
                max_pos = risk_params['max_position_size']
                if not isinstance(max_pos, (int, float)) or max_pos <= 0 or max_pos > 1:
                    errors.append("max_position_size必须在0到1之间")
            
            # 止损止盈检查
            if 'stop_loss_pct' in risk_params:
                stop_loss = risk_params['stop_loss_pct']
                if not isinstance(stop_loss, (int, float)) or stop_loss < 0 or stop_loss > 0.5:
                    errors.append("stop_loss_pct必须在0到0.5之间")
        
        return len(errors) == 0, errors
    
    def validate_technical_strategy_config(self, config: Dict[str, Any]) -> tuple[bool, List[str]]:
        """技术分析策略配置验证"""
        is_valid, errors = self.validate_basic_config(config)
        
        # 技术指标参数验证
        if 'technical_params' in config:
            tech_params = config['technical_params']
            
            # 周期参数检查
            for param in ['fast_period', 'slow_period', 'signal_period']:
                if param in tech_params:
                    period = tech_params[param]
                    if not isinstance(period, int) or period <= 0 or period > 200:
                        errors.append(f"{param}必须是1到200之间的整数")
            
            # 逻辑一致性检查
            if 'fast_period' in tech_params and 'slow_period' in tech_params:
                if tech_params['fast_period'] >= tech_params['slow_period']:
                    errors.append("fast_period必须小于slow_period")
        
        return len(errors) == 0, errors
    
    def validate_multifactor_strategy_config(self, config: Dict[str, Any]) -> tuple[bool, List[str]]:
        """多因子策略配置验证"""
        is_valid, errors = self.validate_basic_config(config)
        
        # 因子权重验证
        if 'factor_weights' in config:
            factor_weights = config['factor_weights']
            if not isinstance(factor_weights, dict):
                errors.append("factor_weights必须是字典类型")
            else:
                # 权重总和检查
                weight_sum = sum(factor_weights.values())
                if abs(weight_sum - 1.0) > 0.01:
                    errors.append(f"因子权重总和必须接近1.0，当前为{weight_sum:.3f}")
                
                # 权重范围检查
                for factor, weight in factor_weights.items():
                    if not isinstance(weight, (int, float)) or weight < -1 or weight > 1:
                        errors.append(f"因子{factor}权重{weight}超出范围[-1, 1]")
        
        # 调仓频率验证
        if 'rebalance_frequency' in config:
            freq = config['rebalance_frequency']
            valid_frequencies = ['daily', 'weekly', 'monthly', 'quarterly']
            if freq not in valid_frequencies:
                errors.append(f"不支持的调仓频率: {freq}")
        
        return len(errors) == 0, errors


class PerformanceBenchmark:
    """性能基准管理器"""
    
    def __init__(self):
        self.benchmarks = {}
        self.logger = logging.getLogger(__name__)
        
    def set_benchmark(self, strategy_type: StrategyType, benchmark: Dict[str, float]):
        """设置策略类型的性能基准"""
        self.benchmarks[strategy_type] = benchmark
        self.logger.info(f"设置{strategy_type.value}性能基准: {benchmark}")
        
    def get_benchmark(self, strategy_type: StrategyType) -> Optional[Dict[str, float]]:
        """获取性能基准"""
        return self.benchmarks.get(strategy_type)
    
    def validate_against_benchmark(self, strategy_type: StrategyType, 
                                 performance: StrategyPerformance) -> Dict[str, bool]:
        """根据基准验证性能"""
        benchmark = self.get_benchmark(strategy_type)
        if not benchmark:
            return {}
        
        validation_results = {}
        
        # 检查关键指标
        if 'min_sharpe_ratio' in benchmark:
            validation_results['sharpe_ratio_pass'] = performance.sharpe_ratio >= benchmark['min_sharpe_ratio']
        
        if 'max_drawdown' in benchmark:
            validation_results['drawdown_pass'] = performance.max_drawdown <= benchmark['max_drawdown']
            
        if 'min_win_rate' in benchmark:
            validation_results['win_rate_pass'] = performance.win_rate >= benchmark['min_win_rate']
        
        return validation_results


class ProductionStrategyFactory:
    """生产级策略工厂
    
    提供企业级的策略创建、管理和生命周期控制功能
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.config = get_service_config('strategy_factory')
        
        # 策略注册表
        self._strategy_registry: Dict[StrategyType, StrategyTemplate] = {}
        
        # 配置验证器
        self.config_validator = ConfigValidator()
        
        # 性能基准管理
        self.performance_benchmark = PerformanceBenchmark()
        
        # 创建的策略实例管理
        self._created_strategies: Dict[str, BaseStrategy] = {}
        
        # 工厂统计
        self.statistics = FactoryStatistics(
            registered_strategies=0,
            created_strategies=0,
            active_strategies=0,
            failed_creations=0,
            total_performance_score=0.0,
            average_creation_time=0.0,
            factory_uptime=timedelta(0)
        )
        
        self.factory_start_time = datetime.now()
        self.is_initialized = False
        
        self.logger.info("生产级策略工厂初始化")
    
    async def initialize(self) -> bool:
        """初始化策略工厂"""
        try:
            # 加载默认策略类型
            await self._load_default_strategies()
            
            # 加载性能基准
            await self._load_performance_benchmarks()
            
            # 启动工厂监控
            asyncio.create_task(self._factory_monitoring_loop())
            
            self.is_initialized = True
            self.logger.info("✅ 策略工厂初始化成功")
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ 策略工厂初始化失败: {str(e)}")
            return False
    
    # ==================== 策略注册管理 ====================
    
    def register_strategy_type(self, 
                             strategy_type: StrategyType,
                             strategy_class: Type[BaseStrategy],
                             config_validator: Optional[Callable] = None,
                             default_config: Optional[Dict] = None,
                             performance_benchmark: Optional[Dict] = None,
                             description: str = "",
                             author: str = "系统",
                             version: str = "1.0.0",
                             dependencies: Optional[List[str]] = None,
                             tags: Optional[List[str]] = None) -> bool:
        """注册新的策略类型
        
        Args:
            strategy_type: 策略类型枚举
            strategy_class: 策略实现类
            config_validator: 配置验证函数
            default_config: 默认配置
            performance_benchmark: 性能基准
            description: 策略描述
            author: 作者
            version: 版本号
            dependencies: 依赖列表
            tags: 标签列表
            
        Returns:
            注册是否成功
        """
        try:
            # 验证策略类
            if not issubclass(strategy_class, BaseStrategy):
                raise StrategyRegistrationError(f"策略类{strategy_class}必须继承BaseStrategy")
            
            # 检查是否已注册
            if strategy_type in self._strategy_registry:
                self.logger.warning(f"策略类型{strategy_type.value}已存在，将覆盖")
            
            # 设置默认值
            if config_validator is None:
                config_validator = self._get_default_validator(strategy_type)
            
            if default_config is None:
                default_config = self._get_default_config(strategy_type)
            
            if performance_benchmark is None:
                performance_benchmark = self._get_default_benchmark(strategy_type)
            
            # 创建策略模板
            template = StrategyTemplate(
                strategy_type=strategy_type,
                strategy_class=strategy_class,
                config_validator=config_validator,
                default_config=default_config or {},
                performance_benchmark=performance_benchmark or {},
                description=description,
                author=author,
                version=version,
                created_at=datetime.now(),
                dependencies=dependencies or [],
                tags=tags or []
            )
            
            # 注册策略类型
            self._strategy_registry[strategy_type] = template
            
            # 设置性能基准
            if performance_benchmark:
                self.performance_benchmark.set_benchmark(strategy_type, performance_benchmark)
            
            # 更新统计
            self.statistics.registered_strategies = len(self._strategy_registry)
            
            self.logger.info(f"✅ 策略类型注册成功: {strategy_type.value} v{version}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ 策略类型注册失败: {str(e)}")
            return False
    
    def unregister_strategy_type(self, strategy_type: StrategyType) -> bool:
        """取消注册策略类型"""
        try:
            if strategy_type not in self._strategy_registry:
                self.logger.warning(f"策略类型{strategy_type.value}未注册")
                return False
            
            # 检查是否有活跃的策略实例
            active_strategies = [s for s in self._created_strategies.values() 
                               if s.config.strategy_type == strategy_type and s.status == StrategyStatus.ACTIVE]
            
            if active_strategies:
                raise StrategyRegistrationError(f"策略类型{strategy_type.value}仍有{len(active_strategies)}个活跃实例，无法取消注册")
            
            # 移除注册
            del self._strategy_registry[strategy_type]
            self.statistics.registered_strategies = len(self._strategy_registry)
            
            self.logger.info(f"✅ 策略类型取消注册: {strategy_type.value}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ 策略类型取消注册失败: {str(e)}")
            return False
    
    def get_registered_strategy_types(self) -> List[StrategyType]:
        """获取已注册的策略类型列表"""
        return list(self._strategy_registry.keys())
    
    def get_strategy_template(self, strategy_type: StrategyType) -> Optional[StrategyTemplate]:
        """获取策略模板"""
        return self._strategy_registry.get(strategy_type)
    
    # ==================== 策略创建和管理 ====================
    
    async def create_strategy(self, 
                            strategy_type: StrategyType,
                            config: Dict[str, Any],
                            strategy_id: Optional[str] = None) -> DataResponse[BaseStrategy]:
        """创建策略实例
        
        Args:
            strategy_type: 策略类型
            config: 策略配置
            strategy_id: 策略ID（可选，自动生成）
            
        Returns:
            创建的策略实例
        """
        start_time = datetime.now()
        
        try:
            # 检查工厂是否已初始化
            if not self.is_initialized:
                return DataResponse.error("策略工厂未初始化")
            
            # 检查策略类型是否已注册
            if strategy_type not in self._strategy_registry:
                return DataResponse.error(f"策略类型{strategy_type.value}未注册")
            
            template = self._strategy_registry[strategy_type]
            
            # 生成策略ID
            if not strategy_id:
                strategy_id = f"{strategy_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self._created_strategies)}"
            
            # 检查ID是否已存在
            if strategy_id in self._created_strategies:
                return DataResponse.error(f"策略ID{strategy_id}已存在")
            
            # 合并默认配置
            final_config = template.default_config.copy()
            final_config.update(config)
            final_config['strategy_id'] = strategy_id
            final_config['strategy_type'] = strategy_type
            
            # 配置验证
            validation_result = await self._validate_strategy_config(strategy_type, final_config)
            if not validation_result.success:
                self.statistics.failed_creations += 1
                return DataResponse.error(f"配置验证失败: {validation_result.message}")
            
            # 创建策略配置对象
            strategy_config = StrategyConfig(**final_config)
            
            # 实例化策略
            strategy_instance = template.strategy_class(strategy_config)
            
            # 初始化策略
            init_result = await strategy_instance.initialize()
            if not init_result:
                self.statistics.failed_creations += 1
                return DataResponse.error("策略初始化失败")
            
            # 设置性能基准
            if template.performance_benchmark:
                strategy_instance.set_performance_benchmark(template.performance_benchmark)
            
            # 注册策略实例
            self._created_strategies[strategy_id] = strategy_instance
            
            # 更新统计信息
            creation_time = (datetime.now() - start_time).total_seconds()
            self.statistics.created_strategies += 1
            self.statistics.active_strategies = len([s for s in self._created_strategies.values() 
                                                   if s.status == StrategyStatus.ACTIVE])
            
            # 更新平均创建时间
            total_time = self.statistics.average_creation_time * (self.statistics.created_strategies - 1) + creation_time
            self.statistics.average_creation_time = total_time / self.statistics.created_strategies
            
            self.logger.info(f"✅ 策略创建成功: {strategy_id} ({creation_time:.2f}s)")
            
            return DataResponse.success(
                data=strategy_instance,
                message=f"策略{strategy_id}创建成功"
            )
            
        except Exception as e:
            self.statistics.failed_creations += 1
            self.logger.error(f"❌ 策略创建失败: {str(e)}")
            return DataResponse.error(f"策略创建失败: {str(e)}")
    
    async def remove_strategy(self, strategy_id: str) -> DataResponse[bool]:
        """移除策略实例"""
        try:
            if strategy_id not in self._created_strategies:
                return DataResponse.error(f"策略{strategy_id}不存在")
            
            strategy = self._created_strategies[strategy_id]
            
            # 停止策略
            if strategy.status == StrategyStatus.ACTIVE:
                await strategy.stop()
            
            # 清理资源
            await strategy.cleanup()
            
            # 从注册表中移除
            del self._created_strategies[strategy_id]
            
            # 更新统计
            self.statistics.active_strategies = len([s for s in self._created_strategies.values() 
                                                   if s.status == StrategyStatus.ACTIVE])
            
            self.logger.info(f"✅ 策略移除成功: {strategy_id}")
            
            return DataResponse.success(
                data=True,
                message=f"策略{strategy_id}移除成功"
            )
            
        except Exception as e:
            self.logger.error(f"❌ 策略移除失败: {str(e)}")
            return DataResponse.error(f"策略移除失败: {str(e)}")
    
    def get_strategy(self, strategy_id: str) -> Optional[BaseStrategy]:
        """获取策略实例"""
        return self._created_strategies.get(strategy_id)
    
    def get_all_strategies(self) -> Dict[str, BaseStrategy]:
        """获取所有策略实例"""
        return self._created_strategies.copy()
    
    def get_active_strategies(self) -> Dict[str, BaseStrategy]:
        """获取所有活跃策略"""
        return {sid: strategy for sid, strategy in self._created_strategies.items() 
                if strategy.status == StrategyStatus.ACTIVE}
    
    # ==================== 配置验证 ====================
    
    async def _validate_strategy_config(self, strategy_type: StrategyType, 
                                       config: Dict[str, Any]) -> DataResponse[bool]:
        """验证策略配置"""
        try:
            template = self._strategy_registry[strategy_type]
            
            # 使用模板的验证器
            is_valid, errors = template.config_validator(config)
            
            if not is_valid:
                return DataResponse.error(f"配置验证失败: {'; '.join(errors)}")
            
            # 额外的业务逻辑验证
            business_validation = await self._validate_business_rules(strategy_type, config)
            if not business_validation.success:
                return business_validation
            
            return DataResponse.success(data=True, message="配置验证通过")
            
        except Exception as e:
            return DataResponse.error(f"配置验证异常: {str(e)}")
    
    async def _validate_business_rules(self, strategy_type: StrategyType, 
                                     config: Dict[str, Any]) -> DataResponse[bool]:
        """验证业务规则"""
        try:
            # 检查股票代码格式
            if 'symbols' in config:
                symbols = config['symbols']
                for symbol in symbols:
                    if not self._is_valid_symbol_format(symbol):
                        return DataResponse.error(f"无效的股票代码格式: {symbol}")
            
            # 检查资金要求
            if 'min_capital_required' in config:
                min_capital = config['min_capital_required']
                if min_capital > 10000000:  # 1000万上限
                    return DataResponse.error(f"资金要求过高: {min_capital}")
            
            # 检查时间窗口合理性
            if 'backtest_period' in config:
                period = config['backtest_period']
                if 'start_date' in period and 'end_date' in period:
                    start_date = datetime.fromisoformat(period['start_date'])
                    end_date = datetime.fromisoformat(period['end_date'])
                    
                    if (end_date - start_date).days < 30:
                        return DataResponse.error("回测周期至少需要30天")
            
            return DataResponse.success(data=True, message="业务规则验证通过")
            
        except Exception as e:
            return DataResponse.error(f"业务规则验证异常: {str(e)}")
    
    def _is_valid_symbol_format(self, symbol: str) -> bool:
        """检查股票代码格式是否有效"""
        # A股格式：000001.SZ, 000002.SH等
        if len(symbol) == 9 and symbol[6] == '.' and symbol[:6].isdigit():
            suffix = symbol[7:]
            return suffix in ['SZ', 'SH', 'BJ']
        return False
    
    # ==================== 默认策略和基准 ====================
    
    async def _load_default_strategies(self):
        """加载默认策略类型"""
        # 这里可以加载预定义的策略类型
        # 实际实现中可以从配置文件或数据库加载
        pass
    
    async def _load_performance_benchmarks(self):
        """加载性能基准"""
        # 默认性能基准
        default_benchmarks = {
            StrategyType.TECHNICAL_ANALYSIS: {
                'min_sharpe_ratio': 1.2,
                'max_drawdown': 0.15,
                'min_win_rate': 0.55,
                'min_annual_return': 0.10
            },
            StrategyType.MULTI_FACTOR: {
                'min_sharpe_ratio': 1.5,
                'max_drawdown': 0.12,
                'min_win_rate': 0.60,
                'min_annual_return': 0.15
            },
            StrategyType.MACHINE_LEARNING: {
                'min_sharpe_ratio': 1.8,
                'max_drawdown': 0.10,
                'min_win_rate': 0.65,
                'min_annual_return': 0.20
            }
        }
        
        for strategy_type, benchmark in default_benchmarks.items():
            self.performance_benchmark.set_benchmark(strategy_type, benchmark)
    
    def _get_default_validator(self, strategy_type: StrategyType) -> Callable:
        """获取默认配置验证器"""
        if strategy_type == StrategyType.TECHNICAL_ANALYSIS:
            return self.config_validator.validate_technical_strategy_config
        elif strategy_type == StrategyType.MULTI_FACTOR:
            return self.config_validator.validate_multifactor_strategy_config
        else:
            return self.config_validator.validate_basic_config
    
    def _get_default_config(self, strategy_type: StrategyType) -> Dict[str, Any]:
        """获取默认配置"""
        base_config = {
            'risk_params': {
                'max_position_size': 0.1,
                'stop_loss_pct': 0.05,
                'take_profit_pct': 0.15,
                'max_daily_loss': 0.02
            },
            'execution_params': {
                'execution_mode': 'semi_auto',
                'order_type': 'market',
                'slippage_tolerance': 0.002
            }
        }
        
        if strategy_type == StrategyType.TECHNICAL_ANALYSIS:
            base_config['technical_params'] = {
                'fast_period': 5,
                'slow_period': 20,
                'signal_period': 9
            }
        elif strategy_type == StrategyType.MULTI_FACTOR:
            base_config['factor_weights'] = {
                'value': 0.3,
                'growth': 0.3,
                'quality': 0.2,
                'momentum': 0.2
            }
            base_config['rebalance_frequency'] = 'monthly'
        
        return base_config
    
    def _get_default_benchmark(self, strategy_type: StrategyType) -> Dict[str, float]:
        """获取默认性能基准"""
        return {
            'min_sharpe_ratio': 1.0,
            'max_drawdown': 0.2,
            'min_win_rate': 0.5,
            'min_annual_return': 0.08
        }
    
    # ==================== 工厂监控 ====================
    
    async def _factory_monitoring_loop(self):
        """工厂监控循环"""
        self.logger.info("启动工厂监控循环")
        
        while True:
            try:
                # 更新工厂运行时间
                self.statistics.factory_uptime = datetime.now() - self.factory_start_time
                
                # 更新活跃策略数量
                self.statistics.active_strategies = len([s for s in self._created_strategies.values() 
                                                       if s.status == StrategyStatus.ACTIVE])
                
                # 计算总体性能评分
                if self._created_strategies:
                    total_score = sum([s.get_performance_score() for s in self._created_strategies.values()])
                    self.statistics.total_performance_score = total_score / len(self._created_strategies)
                
                # 清理无效策略实例
                await self._cleanup_inactive_strategies()
                
                # 监控间隔
                await asyncio.sleep(60)  # 每分钟检查一次
                
            except Exception as e:
                self.logger.error(f"工厂监控异常: {str(e)}")
                await asyncio.sleep(30)
    
    async def _cleanup_inactive_strategies(self):
        """清理非活跃策略实例"""
        try:
            inactive_strategies = []
            
            for strategy_id, strategy in self._created_strategies.items():
                # 检查策略是否超时未活动
                if (strategy.status == StrategyStatus.STOPPED and 
                    datetime.now() - strategy.last_update > timedelta(hours=1)):
                    inactive_strategies.append(strategy_id)
            
            # 清理非活跃策略
            for strategy_id in inactive_strategies:
                self.logger.info(f"清理非活跃策略: {strategy_id}")
                await self.remove_strategy(strategy_id)
                
        except Exception as e:
            self.logger.warning(f"清理非活跃策略失败: {str(e)}")
    
    # ==================== 状态和统计 ====================
    
    def get_factory_statistics(self) -> FactoryStatistics:
        """获取工厂统计信息"""
        return self.statistics
    
    def get_factory_status(self) -> Dict[str, Any]:
        """获取工厂状态"""
        return {
            'is_initialized': self.is_initialized,
            'registered_strategy_types': len(self._strategy_registry),
            'created_strategies': len(self._created_strategies),
            'active_strategies': len([s for s in self._created_strategies.values() 
                                    if s.status == StrategyStatus.ACTIVE]),
            'factory_uptime_seconds': (datetime.now() - self.factory_start_time).total_seconds(),
            'average_creation_time': self.statistics.average_creation_time,
            'success_rate': (self.statistics.created_strategies / 
                           (self.statistics.created_strategies + self.statistics.failed_creations) 
                           if self.statistics.created_strategies + self.statistics.failed_creations > 0 else 1.0),
            'registered_types': [st.value for st in self._strategy_registry.keys()]
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            health_status = {
                'service': 'strategy_factory',
                'status': 'healthy' if self.is_initialized else 'unhealthy',
                'timestamp': datetime.now(),
                'registered_strategies': len(self._strategy_registry),
                'active_strategies': len([s for s in self._created_strategies.values() 
                                        if s.status == StrategyStatus.ACTIVE]),
                'factory_uptime': str(datetime.now() - self.factory_start_time),
                'average_performance_score': self.statistics.total_performance_score,
                'creation_success_rate': (
                    self.statistics.created_strategies / 
                    (self.statistics.created_strategies + self.statistics.failed_creations)
                    if self.statistics.created_strategies + self.statistics.failed_creations > 0 else 1.0
                )
            }
            
            return health_status
            
        except Exception as e:
            return {
                'service': 'strategy_factory',
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.now()
            }


# 全局策略工厂实例
production_strategy_factory = ProductionStrategyFactory()


# 便捷访问函数
async def create_strategy(strategy_type: StrategyType, 
                         config: Dict[str, Any], 
                         strategy_id: Optional[str] = None) -> DataResponse[BaseStrategy]:
    """创建策略的便捷函数"""
    if not production_strategy_factory.is_initialized:
        await production_strategy_factory.initialize()
    return await production_strategy_factory.create_strategy(strategy_type, config, strategy_id)


async def get_factory_status() -> Dict[str, Any]:
    """获取工厂状态的便捷函数"""
    return production_strategy_factory.get_factory_status()


def register_strategy_type(strategy_type: StrategyType, 
                          strategy_class: Type[BaseStrategy], 
                          **kwargs) -> bool:
    """注册策略类型的便捷函数"""
    return production_strategy_factory.register_strategy_type(strategy_type, strategy_class, **kwargs)