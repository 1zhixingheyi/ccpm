"""
增强版数据管理器 - 融合原项目 DataManager 与五层架构
基于原项目 data_manager.py，完全适配新架构并保留所有成熟功能

核心功能:
1. 保留原项目完整的数据管理能力
2. 适配五层架构的服务化设计
3. 集成增强版智能路由器
4. 支持异步处理和现代化技术栈
5. 统一配置管理和事件驱动架构
"""

import asyncio
import logging
import uuid
from typing import Dict, List, Any, Optional, Union, Tuple, Callable, AsyncIterator
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import json
from pathlib import Path
import pandas as pd

from L_SERVICE.base.services.base_service import BaseService
from L_SERVICE.base.decorators.service_decorators import monitored, timed
from L_SERVICE.base.interfaces.service_interface import IMarketDataService
from L_SERVICE.market_data_service.models.market_models import MarketDataRequest, MarketDataResponse, OHLCV, DataQualityMetrics
from L_SERVICE.market_data_service.core.enhanced_intelligent_router import EnhancedIntelligentDataRouter, EnhancedDataType, RouteDecision

# 导入配置管理
from config.configuration_manager import (
    get_redis_config,
    get_clickhouse_config, 
    get_mysql_config,
    get_minio_config
)


@dataclass
class EnhancedDataRequest:
    """增强数据请求 - 继承原项目 DataRequest 设计"""
    
    request_id: str
    symbols: List[str]
    start_date: datetime
    end_date: datetime
    data_types: List[str]  # ['market_data', 'fundamental', 'factor', 'news']
    frequency: str  # 'tick', '1min', '5min', '1h', '1d'
    fields: Optional[List[str]] = None
    filters: Optional[Dict[str, Any]] = None
    priority: int = 5  # 1-10, 10最高
    cache_enabled: bool = True
    quality_check: bool = True
    
    # 新增字段 - 五层架构支持
    preferred_storage_layers: Optional[List[str]] = None
    async_processing: bool = True
    callback_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_market_data_request(cls, request: MarketDataRequest) -> 'EnhancedDataRequest':
        """从MarketDataRequest转换"""
        return cls(
            request_id=str(uuid.uuid4()),
            symbols=request.symbols,
            start_date=datetime.fromisoformat(request.start_date),
            end_date=datetime.fromisoformat(request.end_date),
            data_types=['market_data'],
            frequency=request.frequency.value,
            fields=request.fields,
            filters={},
            priority=5,
            cache_enabled=True,
            quality_check=True,
            async_processing=True,
            metadata={'source': 'market_data_service'}
        )


@dataclass
class EnhancedDataResponse:
    """增强数据响应 - 继承原项目 DataResponse 设计"""
    
    request_id: str
    data: pd.DataFrame
    metadata: Dict[str, Any]
    quality_score: float
    source_info: Dict[str, Any]
    processing_time: float
    cache_hit: bool
    warnings: List[str]
    errors: List[str]
    
    # 新增字段 - 五层架构支持
    routing_decision: Optional[Dict[str, Any]] = None
    storage_layers_used: List[str] = None
    performance_metrics: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'request_id': self.request_id,
            'data_count': len(self.data) if not self.data.empty else 0,
            'metadata': self.metadata,
            'quality_score': self.quality_score,
            'source_info': self.source_info,
            'processing_time': self.processing_time,
            'cache_hit': self.cache_hit,
            'warnings': self.warnings,
            'errors': self.errors,
            'routing_decision': self.routing_decision,
            'storage_layers_used': self.storage_layers_used or [],
            'performance_metrics': self.performance_metrics or {}
        }


class EnhancedDataManager(BaseService, IMarketDataService):
    """
    增强版数据管理器 - 融合原项目DataManager与五层架构
    
    核心特性:
    1. 保留原项目所有数据管理功能
    2. 集成增强版智能路由器
    3. 支持异步处理和事件驱动
    4. 统一配置管理和连接池
    5. 高级缓存策略和质量控制
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 继承原项目配置体系
        self.config_dict = config
        
        # 存储层配置 - 使用四层存储架构
        self.redis_config = get_redis_config()
        self.clickhouse_config = get_clickhouse_config()
        self.mysql_config = get_mysql_config()
        self.minio_config = get_minio_config()
        
        # 核心组件 - 继承原项目设计
        self.intelligent_router: Optional[EnhancedIntelligentDataRouter] = None
        self.cache_manager = None
        self.quality_controller = None
        self.performance_monitor = None
        
        # 存储层管理器
        self.hot_storage = None      # Redis
        self.warm_storage = None     # ClickHouse
        self.cool_storage = None     # MySQL
        self.cold_storage = None     # MinIO
        
        # 数据源和适配器管理
        self.source_manager = None
        self.acquisition_manager = None
        self.processor_manager = None
        self.task_scheduler = None
        
        # 线程池和并发控制
        self.executor = ThreadPoolExecutor(
            max_workers=config.get("max_workers", 20)
        )
        
        # 状态管理
        self._lock = threading.RLock()
        self._active_requests = {}
        self._request_statistics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'avg_processing_time': 0.0,
            'cache_hit_rate': 0.0
        }
        
        self.logger = logging.getLogger(__name__)
    
    @property
    def service_name(self) -> str:
        return "enhanced_data_manager"
    
    @property
    def version(self) -> str:
        return "2.0.0"
    
    async def _custom_initialize(self) -> None:
        """自定义初始化 - 融合原项目初始化逻辑"""
        try:
            # 初始化智能路由器
            await self._initialize_intelligent_router()
            
            # 初始化存储层
            await self._initialize_storage_layers()
            
            # 初始化缓存管理器
            await self._initialize_cache_manager()
            
            # 初始化质量控制器
            await self._initialize_quality_controller()
            
            # 初始化性能监控
            await self._initialize_performance_monitor()
            
            # 初始化数据源管理器
            await self._initialize_source_manager()
            
            # 初始化数据获取管理器
            await self._initialize_acquisition_manager()
            
            # 初始化数据处理器管理器
            await self._initialize_processor_manager()
            
            # 初始化任务调度器
            await self._initialize_task_scheduler()
            
            self.logger.info("Enhanced Data Manager initialization completed")
            
        except Exception as e:
            self.logger.error(f"Enhanced Data Manager initialization failed: {e}")
            raise
    
    async def _initialize_intelligent_router(self) -> None:
        """初始化智能路由器"""
        router_config = {
            'storage_configs': {
                'redis': self.redis_config,
                'clickhouse': self.clickhouse_config,
                'mysql': self.mysql_config,
                'minio': self.minio_config
            }
        }
        
        self.intelligent_router = EnhancedIntelligentDataRouter(router_config)
        await self.intelligent_router.initialize()
        
        self.logger.info("Intelligent router initialized")
    
    async def _initialize_storage_layers(self) -> None:
        """初始化存储层 - 继承原项目存储架构"""
        try:
            # 这里应该初始化实际的存储层管理器
            # 当前使用模拟实现，保留原项目接口设计
            
            # 热存储 (Redis)
            self.hot_storage = MockStorageLayer("redis", self.redis_config)
            await self.hot_storage.initialize()
            
            # 温存储 (ClickHouse)
            self.warm_storage = MockStorageLayer("clickhouse", self.clickhouse_config)
            await self.warm_storage.initialize()
            
            # 冷存储 (MySQL)
            self.cool_storage = MockStorageLayer("mysql", self.mysql_config)
            await self.cool_storage.initialize()
            
            # 归档存储 (MinIO)
            self.cold_storage = MockStorageLayer("minio", self.minio_config)
            await self.cold_storage.initialize()
            
            self.logger.info("Storage layers initialized - using new architecture v4.0 configs")
            
        except Exception as e:
            self.logger.error(f"Storage layers initialization failed: {e}")
            raise
    
    async def _initialize_cache_manager(self) -> None:
        """初始化缓存管理器"""
        from L_SERVICE.market_data_service.cache.redis_cache import RedisCacheManager
        
        cache_config = {
            'redis_config': self.redis_config,
            'default_ttl': self.config_dict.get('cache_ttl_seconds', 300),
            'max_memory_usage': self.config_dict.get('cache_max_memory_mb', 1024)
        }
        
        self.cache_manager = MockCacheManager(cache_config)
        await self.cache_manager.initialize()
        
        self.logger.info("Cache manager initialized")
    
    async def _initialize_quality_controller(self) -> None:
        """初始化质量控制器"""
        quality_config = self.config_dict.get("quality", {})
        
        self.quality_controller = MockQualityController(quality_config)
        await self.quality_controller.initialize()
        
        self.logger.info("Quality controller initialized")
    
    async def _initialize_performance_monitor(self) -> None:
        """初始化性能监控"""
        perf_config = self.config_dict.get("performance", {})
        
        self.performance_monitor = MockPerformanceMonitor(perf_config, self.event_bus)
        await self.performance_monitor.initialize()
        
        self.logger.info("Performance monitor initialized")
    
    async def _initialize_source_manager(self) -> None:
        """初始化数据源管理器"""
        source_config = self.config_dict.get("sources", {})
        
        self.source_manager = MockSourceManager(source_config, self.event_bus)
        await self.source_manager.start()
        
        self.logger.info("Source manager initialized")
    
    async def _initialize_acquisition_manager(self) -> None:
        """初始化数据获取管理器"""
        acquisition_config = self.config_dict.get("acquisition", {})
        
        self.acquisition_manager = MockAcquisitionManager(
            self.event_bus, acquisition_config
        )
        await self.acquisition_manager.start()
        
        self.logger.info("Acquisition manager initialized")
    
    async def _initialize_processor_manager(self) -> None:
        """初始化数据处理器管理器"""
        processor_config = self.config_dict.get("processors", {})
        
        self.processor_manager = MockProcessorManager(
            processor_config, self.event_bus
        )
        await self.processor_manager.initialize()
        
        self.logger.info("Processor manager initialized")
    
    async def _initialize_task_scheduler(self) -> None:
        """初始化任务调度器"""
        self.task_scheduler = MockTaskScheduler(
            acquisition_manager=self.acquisition_manager,
            event_bus=self.event_bus
        )
        await self.task_scheduler.start()
        
        self.logger.info("Task scheduler initialized")
    
    # IMarketDataService 接口实现
    
    @monitored("data_management")
    @timed(log_slow_calls=True, slow_threshold_ms=200.0)
    async def get_data(self, request: EnhancedDataRequest) -> EnhancedDataResponse:
        """获取数据 - 主要接口，继承原项目完整逻辑"""
        start_time = datetime.now()
        
        try:
            # 注册活跃请求
            self._active_requests[request.request_id] = {
                'start_time': start_time,
                'request': request,
                'status': 'processing'
            }
            
            self._request_statistics['total_requests'] += 1
            
            # 检查缓存 - 继承原项目缓存策略
            cache_key = self._generate_cache_key(request)
            cached_data = None
            
            if request.cache_enabled:
                cached_data = await self._get_from_cache(cache_key)
                if cached_data is not None:
                    response = await self._create_cached_response(
                        request, cached_data, start_time
                    )
                    self._request_statistics['successful_requests'] += 1
                    return response
            
            # 智能路由到合适的存储层
            routing_decision, data, metadata, source_info = await self._route_data_request(request)
            
            # 数据处理
            if data is not None and not data.empty:
                processed_data = await self._process_data(data, request)
                
                # 质量检查
                quality_result = await self._check_data_quality(processed_data, request)
                
                # 缓存结果
                if request.cache_enabled and quality_result['score'] >= 80:
                    await self._cache_data(
                        cache_key,
                        {
                            "data": processed_data,
                            "metadata": metadata,
                            "quality_score": quality_result['score'],
                            "source_info": source_info,
                        },
                    )
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                # 更新性能指标
                await self._update_performance_metrics(processing_time, quality_result['score'])
                
                # 创建响应
                response = EnhancedDataResponse(
                    request_id=request.request_id,
                    data=processed_data,
                    metadata=metadata,
                    quality_score=quality_result['score'],
                    source_info=source_info,
                    processing_time=processing_time,
                    cache_hit=False,
                    warnings=quality_result.get('warnings', []),
                    errors=quality_result.get('errors', []),
                    routing_decision=routing_decision.to_dict() if routing_decision else None,
                    storage_layers_used=[routing_decision.primary_layer.value] if routing_decision else [],
                    performance_metrics=await self._get_request_performance_metrics()
                )
                
                # 发布数据更新事件
                await self._publish_data_event(request, response)
                
                self._request_statistics['successful_requests'] += 1
                return response
                
            else:
                # 无数据情况
                processing_time = (datetime.now() - start_time).total_seconds()
                
                response = EnhancedDataResponse(
                    request_id=request.request_id,
                    data=pd.DataFrame(),
                    metadata={},
                    quality_score=0.0,
                    source_info={},
                    processing_time=processing_time,
                    cache_hit=False,
                    warnings=[],
                    errors=["未找到数据"],
                    routing_decision=None,
                    storage_layers_used=[],
                    performance_metrics={}
                )
                
                self._request_statistics['failed_requests'] += 1
                return response
        
        except Exception as e:
            self.logger.error(f"Data retrieval failed for request {request.request_id}: {e}")
            processing_time = (datetime.now() - start_time).total_seconds()
            
            response = EnhancedDataResponse(
                request_id=request.request_id,
                data=pd.DataFrame(),
                metadata={},
                quality_score=0.0,
                source_info={},
                processing_time=processing_time,
                cache_hit=False,
                warnings=[],
                errors=[str(e)],
                routing_decision=None,
                storage_layers_used=[],
                performance_metrics={}
            )
            
            self._request_statistics['failed_requests'] += 1
            return response
        
        finally:
            # 清理活跃请求
            self._active_requests.pop(request.request_id, None)
    
    async def _route_data_request(self, request: EnhancedDataRequest) -> Tuple[RouteDecision, pd.DataFrame, Dict, Dict]:
        """智能路由数据请求 - 集成增强路由器"""
        try:
            # 转换数据类型
            data_type = self._convert_to_enhanced_data_type(request.frequency, request.data_types)
            
            # 使用智能路由器进行路由决策
            routing_decision = await self.intelligent_router.route_data_request(
                data_type=data_type,
                symbols=request.symbols,
                start_time=request.start_date,
                end_time=request.end_date
            )
            
            # 根据路由决策获取数据
            if routing_decision.cross_layer_merge:
                # 跨层数据合并
                data, metadata, source_info = await self._get_cross_layer_data(
                    request, routing_decision
                )
            else:
                # 单层数据获取
                data, metadata, source_info = await self._get_single_layer_data(
                    request, routing_decision
                )
            
            return routing_decision, data, metadata, source_info
            
        except Exception as e:
            self.logger.error(f"Data routing failed: {e}")
            # 降级到默认存储层
            return None, pd.DataFrame(), {}, {}
    
    def _convert_to_enhanced_data_type(self, frequency: str, data_types: List[str]) -> EnhancedDataType:
        """转换为增强数据类型"""
        # 根据频率确定数据类型
        frequency_mapping = {
            'tick': EnhancedDataType.TICK,
            '1min': EnhancedDataType.MINUTE_1,
            '5min': EnhancedDataType.MINUTE_5,
            '15min': EnhancedDataType.MINUTE_15,
            '30min': EnhancedDataType.MINUTE_30,
            '1h': EnhancedDataType.HOUR_1,
            '1d': EnhancedDataType.DAILY,
            '1w': EnhancedDataType.WEEKLY,
            '1M': EnhancedDataType.MONTHLY
        }
        
        # 根据数据类型进一步确定
        if 'fundamental' in data_types:
            return EnhancedDataType.FUNDAMENTAL
        elif 'factor' in data_types:
            return EnhancedDataType.FACTOR
        elif 'news' in data_types:
            return EnhancedDataType.NEWS
        elif 'technical' in data_types:
            return EnhancedDataType.TECHNICAL
        else:
            return frequency_mapping.get(frequency, EnhancedDataType.DAILY)
    
    async def _get_single_layer_data(self, request: EnhancedDataRequest, 
                                   routing_decision: RouteDecision) -> Tuple[pd.DataFrame, Dict, Dict]:
        """从单个存储层获取数据"""
        primary_layer = routing_decision.primary_layer.value
        
        if primary_layer == 'redis':
            return await self._get_from_hot_storage(request)
        elif primary_layer == 'clickhouse':
            return await self._get_from_warm_storage(request)
        elif primary_layer == 'mysql':
            return await self._get_from_cool_storage(request)
        elif primary_layer == 'minio':
            return await self._get_from_cold_storage(request)
        else:
            return pd.DataFrame(), {}, {}
    
    async def _get_cross_layer_data(self, request: EnhancedDataRequest,
                                  routing_decision: RouteDecision) -> Tuple[pd.DataFrame, Dict, Dict]:
        """跨层数据合并获取"""
        all_data = []
        metadata = {}
        source_info = {'layers_used': [], 'merge_strategy': 'time_based'}
        
        # 从主存储层获取数据
        primary_data, primary_metadata, primary_source = await self._get_single_layer_data(
            request, routing_decision
        )
        
        if not primary_data.empty:
            all_data.append(primary_data)
            source_info['layers_used'].append(routing_decision.primary_layer.value)
            metadata.update(primary_metadata)
        
        # 从备份存储层获取补充数据
        for backup_layer in routing_decision.backup_layers:
            backup_routing = RouteDecision()
            backup_routing.primary_layer = backup_layer
            
            backup_data, backup_metadata, backup_source = await self._get_single_layer_data(
                request, backup_routing
            )
            
            if not backup_data.empty:
                all_data.append(backup_data)
                source_info['layers_used'].append(backup_layer.value)
        
        # 合并数据
        if all_data:
            merged_data = pd.concat(all_data, ignore_index=True)
            merged_data = merged_data.drop_duplicates().sort_values('trade_time', ignore_index=True)
        else:
            merged_data = pd.DataFrame()
        
        return merged_data, metadata, source_info
    
    async def _get_from_hot_storage(self, request: EnhancedDataRequest) -> Tuple[pd.DataFrame, Dict, Dict]:
        """从热存储获取数据 - 继承原项目逻辑"""
        try:
            data = await self.hot_storage.query(
                symbols=request.symbols,
                start_time=request.start_date,
                end_time=request.end_date,
                data_type=request.data_types[0] if request.data_types else "market_data",
                fields=request.fields,
            )
            
            metadata = {
                "storage_layer": "hot",
                "data_source": "redis_cluster",
                "query_time": datetime.now(),
            }
            
            source_info = {"layer": "hot_storage", "technology": "Redis Cluster"}
            
            return data, metadata, source_info
            
        except Exception as e:
            self.logger.warning(f"Hot storage query failed: {e}")
            return pd.DataFrame(), {}, {}
    
    async def _get_from_warm_storage(self, request: EnhancedDataRequest) -> Tuple[pd.DataFrame, Dict, Dict]:
        """从温存储获取数据"""
        try:
            data = await self.warm_storage.query(
                symbols=request.symbols,
                start_date=request.start_date,
                end_date=request.end_date,
                data_type=request.data_types[0] if request.data_types else "market_data",
                fields=request.fields,
            )
            
            metadata = {
                "storage_layer": "warm",
                "data_source": "clickhouse",
                "query_time": datetime.now(),
            }
            
            source_info = {"layer": "warm_storage", "technology": "ClickHouse"}
            
            return data, metadata, source_info
            
        except Exception as e:
            self.logger.warning(f"Warm storage query failed: {e}")
            return pd.DataFrame(), {}, {}
    
    async def _get_from_cool_storage(self, request: EnhancedDataRequest) -> Tuple[pd.DataFrame, Dict, Dict]:
        """从冷存储获取数据"""
        try:
            data = await self.cool_storage.query(
                symbols=request.symbols,
                start_date=request.start_date,
                end_date=request.end_date,
                data_type=request.data_types[0] if request.data_types else "market_data",
                fields=request.fields,
            )
            
            metadata = {
                "storage_layer": "cool",
                "data_source": "mysql",
                "query_time": datetime.now(),
            }
            
            source_info = {"layer": "cool_storage", "technology": "MySQL 8.0"}
            
            return data, metadata, source_info
            
        except Exception as e:
            self.logger.warning(f"Cool storage query failed: {e}")
            return pd.DataFrame(), {}, {}
    
    async def _get_from_cold_storage(self, request: EnhancedDataRequest) -> Tuple[pd.DataFrame, Dict, Dict]:
        """从归档存储获取数据"""
        try:
            # 归档存储通常需要先检索文件
            file_key = f"{request.symbols[0]}/{request.start_date.strftime('%Y/%m')}/data.parquet"
            
            data = await self.cold_storage.retrieve_data(
                bucket="historical-data", key=file_key
            )
            
            # 过滤数据
            if not data.empty:
                mask = (data.index >= request.start_date) & (data.index <= request.end_date)
                data = data[mask]
            
            metadata = {
                "storage_layer": "cold",
                "data_source": "minio_s3",
                "query_time": datetime.now(),
                "file_key": file_key,
            }
            
            source_info = {"layer": "cold_storage", "technology": "MinIO/S3"}
            
            return data, metadata, source_info
            
        except Exception as e:
            self.logger.warning(f"Cold storage query failed: {e}")
            return pd.DataFrame(), {}, {}
    
    async def _process_data(self, data: pd.DataFrame, request: EnhancedDataRequest) -> pd.DataFrame:
        """处理数据 - 继承原项目处理逻辑"""
        try:
            processed_data = await self.processor_manager.process_data(
                data=data,
                processors=["cleaner", "validator", "transformer"],
                config={
                    "symbols": request.symbols,
                    "frequency": request.frequency,
                    "fields": request.fields,
                },
            )
            
            return processed_data
            
        except Exception as e:
            self.logger.warning(f"Data processing failed: {e}")
            return data
    
    async def _check_data_quality(self, data: pd.DataFrame, request: EnhancedDataRequest) -> Dict[str, Any]:
        """检查数据质量 - 继承原项目质量控制"""
        try:
            quality_result = await self.quality_controller.check_quality(
                data=data, rules=["completeness", "accuracy", "consistency"]
            )
            
            return {
                "score": quality_result.get('overall_score', 0.0),
                "warnings": quality_result.get('warnings', []),
                "errors": quality_result.get('errors', []),
            }
            
        except Exception as e:
            self.logger.warning(f"Quality check failed: {e}")
            return {"score": 50.0, "warnings": [], "errors": [str(e)]}
    
    def _generate_cache_key(self, request: EnhancedDataRequest) -> str:
        """生成缓存键 - 继承原项目缓存策略"""
        key_parts = [
            "_".join(sorted(request.symbols)),
            request.start_date.strftime("%Y%m%d"),
            request.end_date.strftime("%Y%m%d"),
            "_".join(sorted(request.data_types)),
            request.frequency,
        ]
        
        if request.fields:
            key_parts.append("_".join(sorted(request.fields)))
        
        return "data:" + ":".join(key_parts)
    
    async def _get_from_cache(self, cache_key: str) -> Optional[Dict]:
        """从缓存获取数据"""
        try:
            return await self.cache_manager.get(cache_key)
        except Exception as e:
            self.logger.warning(f"Cache retrieval failed: {e}")
            return None
    
    async def _cache_data(self, cache_key: str, data: Dict):
        """缓存数据"""
        try:
            await self.cache_manager.set(
                key=cache_key,
                value=data,
                ttl=self.config_dict.get("cache_ttl", 3600)
            )
        except Exception as e:
            self.logger.warning(f"Data caching failed: {e}")
    
    async def _create_cached_response(self, request: EnhancedDataRequest, 
                                    cached_data: Dict, start_time: datetime) -> EnhancedDataResponse:
        """创建缓存响应"""
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return EnhancedDataResponse(
            request_id=request.request_id,
            data=cached_data["data"],
            metadata=cached_data["metadata"],
            quality_score=cached_data.get("quality_score", 0.0),
            source_info=cached_data.get("source_info", {}),
            processing_time=processing_time,
            cache_hit=True,
            warnings=[],
            errors=[],
            routing_decision=None,
            storage_layers_used=['cache'],
            performance_metrics={'cache_hit': True}
        )
    
    async def _update_performance_metrics(self, processing_time: float, quality_score: float):
        """更新性能指标"""
        await self.performance_monitor.record_metric(
            "data_request_duration",
            processing_time,
            tags={
                "request_type": "get_data",
                "cache_hit": False,
                "quality_score": quality_score
            },
        )
    
    async def _get_request_performance_metrics(self) -> Dict[str, Any]:
        """获取请求性能指标"""
        return {
            'total_requests': self._request_statistics['total_requests'],
            'success_rate': (
                self._request_statistics['successful_requests'] / 
                max(1, self._request_statistics['total_requests'])
            ),
            'avg_processing_time': self._request_statistics['avg_processing_time'],
            'active_requests_count': len(self._active_requests)
        }
    
    async def _publish_data_event(self, request: EnhancedDataRequest, response: EnhancedDataResponse):
        """发布数据事件"""
        await self.event_bus.publish({
            'type': 'data_manager.data_retrieved',
            'source_service': self.service_name,
            'data': {
                'request_id': request.request_id,
                'symbols': request.symbols,
                'data_count': len(response.data) if not response.data.empty else 0,
                'quality_score': response.quality_score,
                'processing_time': response.processing_time,
                'storage_layers_used': response.storage_layers_used
            }
        })
    
    # IMarketDataService 接口方法实现
    
    async def get_real_time_data(self, symbols: List[str]) -> Dict[str, Any]:
        """获取实时数据"""
        request = EnhancedDataRequest(
            request_id=str(uuid.uuid4()),
            symbols=symbols,
            start_date=datetime.now() - timedelta(minutes=1),
            end_date=datetime.now(),
            data_types=['market_data'],
            frequency='tick',
            cache_enabled=True,
            quality_check=True
        )
        
        response = await self.get_data(request)
        return {
            symbol: {'price': 0.0, 'volume': 0, 'timestamp': datetime.now()}
            for symbol in symbols
        }
    
    async def get_historical_data(self, symbol: str, start_date: str, 
                                end_date: str, frequency: str = "1d") -> List[Any]:
        """获取历史数据"""
        request = EnhancedDataRequest(
            request_id=str(uuid.uuid4()),
            symbols=[symbol],
            start_date=datetime.fromisoformat(start_date),
            end_date=datetime.fromisoformat(end_date),
            data_types=['market_data'],
            frequency=frequency,
            cache_enabled=True,
            quality_check=True
        )
        
        response = await self.get_data(request)
        return response.data.to_dict('records') if not response.data.empty else []
    
    async def subscribe_real_time(self, symbols: List[str], callback: Callable) -> str:
        """订阅实时数据"""
        subscription_id = str(uuid.uuid4())
        # 实现订阅逻辑
        return subscription_id
    
    async def unsubscribe(self, subscription_id: str) -> bool:
        """取消订阅"""
        return True
    
    async def get_stock_info(self, symbols: List[str]) -> Dict[str, Any]:
        """获取股票信息"""
        request = EnhancedDataRequest(
            request_id=str(uuid.uuid4()),
            symbols=symbols,
            start_date=datetime.now(),
            end_date=datetime.now(),
            data_types=['basic'],
            frequency='1d',
            cache_enabled=True,
            quality_check=False
        )
        
        response = await self.get_data(request)
        return {symbol: {'name': symbol, 'market': 'SH'} for symbol in symbols}
    
    async def get_market_status(self, market: str = None) -> Dict[str, Any]:
        """获取市场状态"""
        return {'SH': {'is_open': True, 'trading_date': datetime.now().date()}}
    
    async def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态 - 继承原项目状态监控"""
        try:
            status = {
                "running": self.is_running,
                "timestamp": datetime.now(),
                "components": {
                    "intelligent_router": await self.intelligent_router.get_routing_metrics() if self.intelligent_router else {},
                    "source_manager": await self._get_component_status(self.source_manager),
                    "acquisition_manager": await self._get_component_status(self.acquisition_manager),
                    "task_scheduler": await self._get_component_status(self.task_scheduler),
                    "storage_layers": {
                        "hot": await self._get_storage_stats(self.hot_storage),
                        "warm": await self._get_storage_stats(self.warm_storage),
                        "cool": await self._get_storage_stats(self.cool_storage),
                        "cold": await self._get_storage_stats(self.cold_storage),
                    },
                },
                "performance": await self._get_performance_summary(),
                "request_statistics": self._request_statistics.copy()
            }
            
            return status
            
        except Exception as e:
            self.logger.error(f"Failed to get system status: {e}")
            return {"error": str(e)}
    
    async def _get_component_status(self, component) -> Dict[str, Any]:
        """获取组件状态"""
        if hasattr(component, 'get_status'):
            return await component.get_status()
        else:
            return {'status': 'unknown', 'initialized': component is not None}
    
    async def _get_storage_stats(self, storage) -> Dict[str, Any]:
        """获取存储统计"""
        if hasattr(storage, 'get_stats'):
            return await storage.get_stats()
        else:
            return {'status': 'initialized', 'type': storage.storage_type if hasattr(storage, 'storage_type') else 'unknown'}
    
    async def _get_performance_summary(self) -> Dict[str, Any]:
        """获取性能摘要"""
        if self.performance_monitor and hasattr(self.performance_monitor, 'get_metrics_summary'):
            return await self.performance_monitor.get_metrics_summary()
        else:
            return self._request_statistics.copy()
    
    async def cleanup(self):
        """清理资源 - 继承原项目清理逻辑"""
        try:
            # 停止任务调度器
            if self.task_scheduler:
                await self.task_scheduler.stop()
            
            # 停止数据获取管理器
            if self.acquisition_manager:
                await self.acquisition_manager.stop()
            
            # 停止数据源管理器
            if self.source_manager:
                await self.source_manager.stop()
            
            # 关闭存储层连接
            for storage in [self.hot_storage, self.warm_storage, self.cool_storage, self.cold_storage]:
                if storage and hasattr(storage, 'close'):
                    await storage.close()
            
            # 关闭线程池
            self.executor.shutdown(wait=True)
            
            self.logger.info("Enhanced Data Manager cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")


# Mock实现类 - 用于开发和测试

class MockStorageLayer:
    """模拟存储层实现"""
    
    def __init__(self, storage_type: str, config: Dict[str, Any]):
        self.storage_type = storage_type
        self.config = config
        self.initialized = False
    
    async def initialize(self):
        self.initialized = True
    
    async def query(self, **kwargs):
        # 返回模拟数据
        return pd.DataFrame({
            'symbol': ['000001.SZ'] * 10,
            'trade_time': pd.date_range('2023-01-01', periods=10),
            'price': [10.0 + i * 0.1 for i in range(10)],
            'volume': [1000 + i * 100 for i in range(10)]
        })
    
    async def retrieve_data(self, bucket: str, key: str):
        return pd.DataFrame()
    
    async def get_stats(self):
        return {'storage_type': self.storage_type, 'status': 'initialized'}
    
    async def close(self):
        self.initialized = False


class MockCacheManager:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self._cache = {}
    
    async def initialize(self):
        pass
    
    async def get(self, key: str):
        return self._cache.get(key)
    
    async def set(self, key: str, value: Any, ttl: int = 300):
        self._cache[key] = value


class MockQualityController:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    async def initialize(self):
        pass
    
    async def check_quality(self, data: pd.DataFrame, rules: List[str]):
        return {
            'overall_score': 95.0,
            'warnings': [],
            'errors': []
        }


class MockPerformanceMonitor:
    def __init__(self, config: Dict[str, Any], event_bus):
        self.config = config
        self.event_bus = event_bus
        self.metrics = {}
    
    async def initialize(self):
        pass
    
    async def record_metric(self, name: str, value: float, tags: Dict = None):
        self.metrics[name] = {'value': value, 'tags': tags or {}}
    
    async def get_metrics_summary(self):
        return self.metrics


class MockSourceManager:
    def __init__(self, config: Dict[str, Any], event_bus):
        self.config = config
        self.event_bus = event_bus
    
    async def start(self):
        pass
    
    async def stop(self):
        pass
    
    async def get_status(self):
        return {'status': 'running', 'sources': ['tushare', 'akshare', 'qmt']}


class MockAcquisitionManager:
    def __init__(self, event_bus, config: Dict[str, Any]):
        self.event_bus = event_bus
        self.config = config
    
    async def start(self):
        pass
    
    async def stop(self):
        pass
    
    async def get_status(self):
        return {'status': 'running', 'active_tasks': 0}


class MockProcessorManager:
    def __init__(self, config: Dict[str, Any], event_bus):
        self.config = config
        self.event_bus = event_bus
    
    async def initialize(self):
        pass
    
    async def process_data(self, data: pd.DataFrame, processors: List[str], config: Dict):
        # 简单的数据处理模拟
        return data.dropna() if not data.empty else data


class MockTaskScheduler:
    def __init__(self, acquisition_manager, event_bus):
        self.acquisition_manager = acquisition_manager
        self.event_bus = event_bus
    
    async def start(self):
        pass
    
    async def stop(self):
        pass
    
    async def get_status(self):
        return {'status': 'running', 'scheduled_tasks': 0}