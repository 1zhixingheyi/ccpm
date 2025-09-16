"""
增强版智能数据路由器 - 融合原项目智能路由能力与五层架构
基于原项目 intelligent_data_router.py，完全适配新架构设计

核心功能:
1. 保留原项目所有智能路由决策逻辑
2. 适配五层架构的服务发现和配置管理
3. 集成新项目的异步处理和监控能力
4. 支持跨层数据合并和智能缓存策略
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Any, Tuple
from enum import Enum
import uuid

from config.configuration_manager import get_mysql_config, get_clickhouse_config, get_redis_config, get_minio_config
from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.base.decorators.service_decorators import monitored, timed
from L_SERVICE.market_data_service.models.market_models import MarketDataRequest, DataFrequency, DataSourceType


class EnhancedDataType(Enum):
    """增强数据类型枚举 - 支持更多数据类型"""
    REALTIME = "realtime"           # 实时行情数据
    TICK = "tick"                   # Tick级别数据
    MINUTE_1 = "minute_1"           # 1分钟数据
    MINUTE_5 = "minute_5"           # 5分钟数据
    MINUTE_15 = "minute_15"         # 15分钟数据
    MINUTE_30 = "minute_30"         # 30分钟数据
    HOUR_1 = "hour_1"              # 1小时数据
    DAILY = "daily"                 # 日线数据
    WEEKLY = "weekly"               # 周线数据
    MONTHLY = "monthly"             # 月线数据
    BASIC = "basic"                 # 基础信息
    FUNDAMENTAL = "fundamental"      # 基本面数据
    TECHNICAL = "technical"         # 技术指标
    NEWS = "news"                   # 新闻数据
    FACTOR = "factor"               # 因子数据
    ALTERNATIVE = "alternative"      # 另类数据


class EnhancedStorageLayer(Enum):
    """增强存储层枚举 - 五层架构适配"""
    HOT = "redis"                   # 热存储层 - Redis (实时数据)
    WARM = "clickhouse"             # 温存储层 - ClickHouse (分析数据)
    COOL = "mysql"                  # 冷存储层 - MySQL (结构化数据)
    COLD = "minio"                  # 冰存储层 - MinIO (归档数据)
    CACHE = "memory"                # 内存缓存层 (服务级缓存)


class RouteDecision:
    """路由决策结果"""
    
    def __init__(self):
        self.decision_id: str = str(uuid.uuid4())
        self.timestamp: datetime = datetime.now()
        self.primary_layer: EnhancedStorageLayer = None
        self.backup_layers: List[EnhancedStorageLayer] = []
        self.ttl_seconds: Optional[int] = None
        self.routing_strategy: str = ""
        self.performance_target: Dict[str, Any] = {}
        self.cross_layer_merge: bool = False
        self.cache_strategy: Dict[str, Any] = {}
        self.connection_config: Dict[str, Any] = {}
        self.table_mapping: Dict[str, str] = {}
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            'decision_id': self.decision_id,
            'timestamp': self.timestamp.isoformat(),
            'primary_layer': self.primary_layer.value if self.primary_layer else None,
            'backup_layers': [layer.value for layer in self.backup_layers],
            'ttl_seconds': self.ttl_seconds,
            'routing_strategy': self.routing_strategy,
            'performance_target': self.performance_target,
            'cross_layer_merge': self.cross_layer_merge,
            'cache_strategy': self.cache_strategy,
            'connection_config': self.connection_config,
            'table_mapping': self.table_mapping
        }


class EnhancedIntelligentDataRouter(BaseService):
    """
    增强版智能数据路由器
    
    融合特性:
    1. 保留原项目所有路由决策逻辑
    2. 集成五层架构服务发现能力
    3. 支持异步处理和性能监控
    4. 智能缓存和跨层数据合并
    5. 动态配置和故障切换
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.logger = logging.getLogger(__name__)
        
        # 存储层配置 - 集成四层存储配置
        self.storage_configs = {}
        self.connection_pools = {}
        
        # 路由规则 - 继承原项目智能路由逻辑
        self.routing_rules = {}
        
        # 性能监控
        self.routing_stats = {
            'total_routes': 0,
            'cache_hits': 0,
            'cross_layer_merges': 0,
            'failover_routes': 0,
            'avg_response_time': 0.0
        }
        
        # 服务发现集成
        self.service_registry = None
        self.health_checker = None
        
    @property
    def service_name(self) -> str:
        return "enhanced_intelligent_data_router"
    
    @property
    def version(self) -> str:
        return "2.0.0"
    
    async def _custom_initialize(self) -> None:
        """初始化增强路由器"""
        try:
            # 初始化存储层配置
            await self._initialize_storage_configs()
            
            # 设置智能路由规则
            await self._setup_enhanced_routing_rules()
            
            # 初始化连接池
            await self._initialize_connection_pools()
            
            # 启动健康检查
            await self._start_health_monitoring()
            
            self.logger.info("Enhanced Intelligent Data Router initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Enhanced router initialization failed: {e}")
            raise
    
    async def _initialize_storage_configs(self) -> None:
        """初始化存储层配置 - 集成四层存储"""
        try:
            self.storage_configs = {
                EnhancedStorageLayer.HOT: {
                    'config': get_redis_config(),
                    'type': 'Redis',
                    'target_latency_ms': 1,
                    'target_qps': 100000,
                    'connection_pool_size': 50
                },
                EnhancedStorageLayer.WARM: {
                    'config': get_clickhouse_config(),
                    'type': 'ClickHouse',
                    'target_latency_ms': 10,
                    'target_qps': 10000,
                    'connection_pool_size': 20
                },
                EnhancedStorageLayer.COOL: {
                    'config': get_mysql_config(),
                    'type': 'MySQL',
                    'target_latency_ms': 100,
                    'target_qps': 5000,
                    'connection_pool_size': 10
                },
                EnhancedStorageLayer.COLD: {
                    'config': get_minio_config(),
                    'type': 'MinIO',
                    'target_latency_ms': 1000,
                    'target_qps': 1000,
                    'connection_pool_size': 5
                }
            }
            
            self.logger.info("Storage layer configurations initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize storage configs: {e}")
            raise
    
    async def _setup_enhanced_routing_rules(self) -> None:
        """设置增强路由规则 - 保留原项目智能逻辑"""
        self.routing_rules = {
            # 实时数据路由规则 - 优先热存储
            EnhancedDataType.REALTIME: {
                'primary_strategy': self._route_realtime_data,
                'backup_layers': [EnhancedStorageLayer.WARM],
                'ttl_seconds': 60,
                'cache_enabled': True,
                'cross_layer_merge': False
            },
            
            # Tick数据路由规则 - 热存储 + 快速归档
            EnhancedDataType.TICK: {
                'primary_strategy': lambda **kwargs: EnhancedStorageLayer.HOT,
                'backup_layers': [EnhancedStorageLayer.WARM],
                'ttl_seconds': 300,
                'cache_enabled': True,
                'cross_layer_merge': False
            },
            
            # 分钟数据路由规则 - 动态路由策略
            EnhancedDataType.MINUTE_1: {
                'primary_strategy': self._route_minute_data,
                'backup_layers': [EnhancedStorageLayer.WARM, EnhancedStorageLayer.COOL],
                'ttl_seconds': 3600,
                'cache_enabled': True,
                'cross_layer_merge': True
            },
            
            # 日线数据路由规则 - 结构化存储
            EnhancedDataType.DAILY: {
                'primary_strategy': lambda **kwargs: EnhancedStorageLayer.COOL,
                'backup_layers': [EnhancedStorageLayer.WARM],
                'ttl_seconds': None,  # 永久存储
                'cache_enabled': True,
                'cross_layer_merge': False
            },
            
            # 基础信息路由规则 - 结构化存储
            EnhancedDataType.BASIC: {
                'primary_strategy': lambda **kwargs: EnhancedStorageLayer.COOL,
                'backup_layers': [],
                'ttl_seconds': None,
                'cache_enabled': True,
                'cross_layer_merge': False
            },
            
            # 技术指标路由规则 - 分析存储
            EnhancedDataType.TECHNICAL: {
                'primary_strategy': lambda **kwargs: EnhancedStorageLayer.WARM,
                'backup_layers': [EnhancedStorageLayer.COOL],
                'ttl_seconds': 86400 * 30,  # 30天TTL
                'cache_enabled': True,
                'cross_layer_merge': False
            },
            
            # 新闻数据路由规则 - 分析存储 + 归档
            EnhancedDataType.NEWS: {
                'primary_strategy': lambda **kwargs: EnhancedStorageLayer.WARM,
                'backup_layers': [EnhancedStorageLayer.COLD],
                'ttl_seconds': 86400 * 7,  # 7天TTL
                'cache_enabled': False,
                'cross_layer_merge': False
            },
            
            # 因子数据路由规则 - 分析存储
            EnhancedDataType.FACTOR: {
                'primary_strategy': lambda **kwargs: EnhancedStorageLayer.WARM,
                'backup_layers': [EnhancedStorageLayer.COOL],
                'ttl_seconds': 86400 * 90,  # 90天TTL
                'cache_enabled': True,
                'cross_layer_merge': True
            }
        }
        
        self.logger.info("Enhanced routing rules configured")
    
    async def _route_realtime_data(self, symbol: str = None, **kwargs) -> EnhancedStorageLayer:
        """实时数据智能路由 - 保留原项目逻辑"""
        # 优先使用热存储，确保最低延迟
        return EnhancedStorageLayer.HOT
    
    async def _route_minute_data(self, symbol: str = None, trade_time: datetime = None, **kwargs) -> EnhancedStorageLayer:
        """分钟数据动态路由逻辑 - 继承原项目智能策略"""
        if not trade_time:
            trade_time = datetime.now()
            
        current_time = datetime.now()
        
        # 最近1天数据 -> MySQL (快速读写)
        if trade_time >= current_time - timedelta(days=1):
            return EnhancedStorageLayer.COOL
        # 最近30天数据 -> ClickHouse (时序分析)
        elif trade_time >= current_time - timedelta(days=30):
            return EnhancedStorageLayer.WARM
        # 历史数据 -> MinIO (归档存储)
        else:
            return EnhancedStorageLayer.COLD
    
    @monitored("data_routing")
    @timed(log_slow_calls=True, slow_threshold_ms=50.0)
    async def route_data_request(self, 
                               data_type: EnhancedDataType,
                               symbols: List[str] = None,
                               start_time: datetime = None,
                               end_time: datetime = None,
                               **kwargs) -> RouteDecision:
        """
        智能数据路由决策 - 核心路由方法
        
        Args:
            data_type: 数据类型
            symbols: 股票代码列表
            start_time: 开始时间
            end_time: 结束时间
            **kwargs: 其他参数
            
        Returns:
            RouteDecision: 路由决策结果
        """
        start_timestamp = datetime.now()
        
        try:
            # 创建路由决策对象
            decision = RouteDecision()
            
            # 获取路由规则
            rule = self.routing_rules.get(data_type)
            if not rule:
                raise ValueError(f"Unsupported data type: {data_type}")
            
            # 执行主路由策略
            primary_strategy = rule['primary_strategy']
            if callable(primary_strategy):
                decision.primary_layer = await self._execute_strategy(
                    primary_strategy, symbols, start_time, end_time, **kwargs
                )
            else:
                decision.primary_layer = primary_strategy
            
            # 设置备份存储层
            decision.backup_layers = rule.get('backup_layers', [])
            
            # 设置TTL
            decision.ttl_seconds = rule.get('ttl_seconds')
            
            # 设置路由策略描述
            decision.routing_strategy = f"{data_type.value}_to_{decision.primary_layer.value}"
            
            # 获取性能目标
            decision.performance_target = self.storage_configs[decision.primary_layer]
            
            # 设置跨层合并策略
            decision.cross_layer_merge = await self._need_cross_layer_merge(
                data_type, start_time, end_time, rule
            )
            
            # 设置缓存策略
            decision.cache_strategy = await self._determine_cache_strategy(
                data_type, rule, symbols, start_time, end_time
            )
            
            # 获取连接配置
            decision.connection_config = self.storage_configs[decision.primary_layer]['config']
            
            # 获取表映射
            decision.table_mapping = await self._get_table_mapping(data_type, decision.primary_layer)
            
            # 更新统计信息
            self.routing_stats['total_routes'] += 1
            processing_time = (datetime.now() - start_timestamp).total_seconds() * 1000
            self._update_avg_response_time(processing_time)
            
            # 发布路由决策事件
            await self.event_bus.publish({
                'type': 'data_routing.decision_made',
                'source_service': self.service_name,
                'data': {
                    'decision_id': decision.decision_id,
                    'data_type': data_type.value,
                    'primary_layer': decision.primary_layer.value,
                    'processing_time_ms': processing_time,
                    'symbols_count': len(symbols) if symbols else 0
                }
            })
            
            self.logger.debug(
                f"Route decision: {data_type.value} -> {decision.primary_layer.value} "
                f"(processing_time: {processing_time:.2f}ms)"
            )
            
            return decision
            
        except Exception as e:
            self.logger.error(f"Routing failed for {data_type}: {e}")
            raise
    
    async def _execute_strategy(self, strategy_func, symbols, start_time, end_time, **kwargs):
        """执行路由策略函数"""
        try:
            if asyncio.iscoroutinefunction(strategy_func):
                return await strategy_func(
                    symbols=symbols, 
                    start_time=start_time, 
                    end_time=end_time, 
                    **kwargs
                )
            else:
                return strategy_func(
                    symbols=symbols, 
                    start_time=start_time, 
                    end_time=end_time, 
                    **kwargs
                )
        except Exception as e:
            self.logger.error(f"Strategy execution failed: {e}")
            # 降级到默认存储层
            return EnhancedStorageLayer.COOL
    
    async def _need_cross_layer_merge(self, 
                                    data_type: EnhancedDataType,
                                    start_time: datetime = None,
                                    end_time: datetime = None,
                                    rule: Dict = None) -> bool:
        """判断是否需要跨层数据合并 - 继承原项目逻辑"""
        if not start_time or not end_time or not rule.get('cross_layer_merge'):
            return False
        
        # 分钟数据跨多天查询需要合并
        if data_type in [EnhancedDataType.MINUTE_1, EnhancedDataType.MINUTE_5]:
            time_span = end_time - start_time
            if time_span.days > 1:
                self.routing_stats['cross_layer_merges'] += 1
                return True
        
        # 因子数据跨月查询需要合并
        if data_type == EnhancedDataType.FACTOR:
            time_span = end_time - start_time
            if time_span.days > 30:
                self.routing_stats['cross_layer_merges'] += 1
                return True
        
        return False
    
    async def _determine_cache_strategy(self, 
                                      data_type: EnhancedDataType,
                                      rule: Dict,
                                      symbols: List[str] = None,
                                      start_time: datetime = None,
                                      end_time: datetime = None) -> Dict[str, Any]:
        """确定缓存策略"""
        cache_strategy = {
            'enabled': rule.get('cache_enabled', False),
            'ttl_seconds': 300,  # 默认5分钟
            'cache_key_pattern': '',
            'cache_level': 'service'
        }
        
        if cache_strategy['enabled']:
            # 根据数据类型设置不同的缓存策略
            if data_type in [EnhancedDataType.REALTIME, EnhancedDataType.TICK]:
                cache_strategy['ttl_seconds'] = 60  # 1分钟
                cache_strategy['cache_level'] = 'redis'
            elif data_type == EnhancedDataType.DAILY:
                cache_strategy['ttl_seconds'] = 3600  # 1小时
                cache_strategy['cache_level'] = 'service'
            elif data_type == EnhancedDataType.BASIC:
                cache_strategy['ttl_seconds'] = 86400  # 1天
                cache_strategy['cache_level'] = 'service'
            
            # 生成缓存键模式
            if symbols:
                symbols_key = ':'.join(sorted(symbols[:5]))  # 限制符号数量
            else:
                symbols_key = 'all'
            
            cache_strategy['cache_key_pattern'] = f"{data_type.value}:{symbols_key}"
            
            if start_time and end_time:
                date_range = f"{start_time.strftime('%Y%m%d')}_{end_time.strftime('%Y%m%d')}"
                cache_strategy['cache_key_pattern'] += f":{date_range}"
        
        return cache_strategy
    
    async def _get_table_mapping(self, 
                               data_type: EnhancedDataType, 
                               storage_layer: EnhancedStorageLayer) -> Dict[str, str]:
        """获取表映射关系 - 继承原项目表结构"""
        table_mappings = {
            # MySQL表映射 (COOL层)
            (EnhancedDataType.DAILY, EnhancedStorageLayer.COOL): {
                'table': 'stock_daily',
                'database': 'lianghua_mysql',
                'primary_key': 'symbol,trade_date'
            },
            (EnhancedDataType.MINUTE_1, EnhancedStorageLayer.COOL): {
                'table': 'stock_minute_qmt',
                'database': 'lianghua_mysql',
                'primary_key': 'symbol,trade_time'
            },
            (EnhancedDataType.BASIC, EnhancedStorageLayer.COOL): {
                'table': 'stock_basic',
                'database': 'lianghua_mysql',
                'primary_key': 'symbol'
            },
            (EnhancedDataType.FUNDAMENTAL, EnhancedStorageLayer.COOL): {
                'table': 'stock_fundamental',
                'database': 'lianghua_mysql',
                'primary_key': 'symbol,report_date'
            },
            
            # ClickHouse表映射 (WARM层)
            (EnhancedDataType.DAILY, EnhancedStorageLayer.WARM): {
                'table': 'stock_daily_ts',
                'database': 'lianghua_clickhouse',
                'partition_key': 'toYYYYMM(trade_date)'
            },
            (EnhancedDataType.MINUTE_1, EnhancedStorageLayer.WARM): {
                'table': 'stock_minute_ts',
                'database': 'lianghua_clickhouse',
                'partition_key': 'toYYYYMM(trade_time)'
            },
            (EnhancedDataType.TECHNICAL, EnhancedStorageLayer.WARM): {
                'table': 'technical_indicators',
                'database': 'lianghua_clickhouse',
                'partition_key': 'toYYYYMM(trade_date)'
            },
            (EnhancedDataType.FACTOR, EnhancedStorageLayer.WARM): {
                'table': 'factor_data',
                'database': 'lianghua_clickhouse',
                'partition_key': 'toYYYYMM(trade_date)'
            },
            
            # Redis键映射 (HOT层)
            (EnhancedDataType.REALTIME, EnhancedStorageLayer.HOT): {
                'key_pattern': 'stock:realtime:{symbol}',
                'database': 0,
                'data_structure': 'hash'
            },
            (EnhancedDataType.TICK, EnhancedStorageLayer.HOT): {
                'key_pattern': 'stock:tick:{symbol}:{date}',
                'database': 0,
                'data_structure': 'sorted_set'
            },
            
            # MinIO对象映射 (COLD层)
            (EnhancedDataType.NEWS, EnhancedStorageLayer.COLD): {
                'bucket': 'financial-news',
                'key_pattern': 'news/{symbol}/{year}/{month}/data.parquet',
                'content_type': 'application/parquet'
            },
            (EnhancedDataType.MINUTE_1, EnhancedStorageLayer.COLD): {
                'bucket': 'historical-data',
                'key_pattern': 'minute/{symbol}/{year}/{month}/data.parquet',
                'content_type': 'application/parquet'
            }
        }
        
        return table_mappings.get((data_type, storage_layer), {})
    
    async def _initialize_connection_pools(self) -> None:
        """初始化连接池"""
        for layer, config in self.storage_configs.items():
            pool_size = config.get('connection_pool_size', 10)
            self.connection_pools[layer] = {
                'size': pool_size,
                'active_connections': 0,
                'created_at': datetime.now()
            }
        
        self.logger.info("Connection pools initialized")
    
    async def _start_health_monitoring(self) -> None:
        """启动健康监控"""
        # 创建健康检查任务
        asyncio.create_task(self._health_check_loop())
        self.logger.info("Health monitoring started")
    
    async def _health_check_loop(self) -> None:
        """健康检查循环"""
        while self.is_running:
            try:
                for layer, config in self.storage_configs.items():
                    # 检查存储层健康状态
                    health_status = await self._check_storage_health(layer)
                    if not health_status:
                        self.logger.warning(f"Storage layer {layer.value} health check failed")
                        self.routing_stats['failover_routes'] += 1
                
                await asyncio.sleep(30)  # 30秒检查一次
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health check error: {e}")
                await asyncio.sleep(30)
    
    async def _check_storage_health(self, layer: EnhancedStorageLayer) -> bool:
        """检查存储层健康状态"""
        try:
            # 这里应该实现实际的健康检查逻辑
            # 当前返回True作为示例
            return True
        except Exception:
            return False
    
    def _update_avg_response_time(self, processing_time_ms: float) -> None:
        """更新平均响应时间"""
        total_routes = self.routing_stats['total_routes']
        current_avg = self.routing_stats['avg_response_time']
        
        # 计算新的平均值
        new_avg = (current_avg * (total_routes - 1) + processing_time_ms) / total_routes
        self.routing_stats['avg_response_time'] = new_avg
    
    async def get_routing_metrics(self) -> Dict[str, Any]:
        """获取路由指标"""
        return {
            'routing_stats': self.routing_stats.copy(),
            'storage_layers_config': {
                layer.value: {
                    'type': config['type'],
                    'target_latency_ms': config['target_latency_ms'],
                    'target_qps': config['target_qps'],
                    'connection_pool_size': config['connection_pool_size']
                }
                for layer, config in self.storage_configs.items()
            },
            'supported_data_types': [dt.value for dt in EnhancedDataType],
            'routing_rules_count': len(self.routing_rules),
            'connection_pools_status': self.connection_pools
        }
    
    async def optimize_routing_rules(self, performance_data: Dict[str, Any]) -> None:
        """基于性能数据优化路由规则"""
        try:
            # 分析性能数据并调整路由规则
            for data_type, rule in self.routing_rules.items():
                type_perf = performance_data.get(data_type.value, {})
                avg_latency = type_perf.get('avg_latency_ms', 0)
                
                # 如果延迟过高，考虑调整路由策略
                if avg_latency > rule.get('target_latency_ms', 100):
                    self.logger.info(f"Optimizing routing rule for {data_type.value}")
                    # 这里可以实现具体的优化逻辑
                    
            self.logger.info("Routing rules optimization completed")
            
        except Exception as e:
            self.logger.error(f"Routing optimization failed: {e}")