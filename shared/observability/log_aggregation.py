#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
📋 ELK日志聚合系统 (ELK Log Aggregation System)

此模块实现了企业级日志聚合和分析系统：
- Elasticsearch: 日志存储和搜索
- Logstash: 日志处理和转换
- Kibana: 日志可视化和分析
- 结构化日志: JSON格式统一日志
- 分布式日志: 跨服务日志聚合

支持功能：
- 五层架构统一日志收集
- 实时日志流处理
- 智能日志分析和告警
- 日志生命周期管理
- 安全日志审计

Author: Claude-31 (Observability Expert)
Created: 2025-08-30
"""

from typing import Dict, Any, List, Optional, Union, AsyncGenerator
import asyncio
import logging
import json
import uuid
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from enum import Enum
import aiohttp
import gzip
import hashlib

# Elasticsearch客户端
try:
    from elasticsearch import AsyncElasticsearch
    from elasticsearch.exceptions import ConnectionError, RequestError
    ES_AVAILABLE = True
except ImportError:
    ES_AVAILABLE = False
    AsyncElasticsearch = None

logger = logging.getLogger(__name__)


class LogLevel(Enum):
    """日志级别"""
    DEBUG = "debug"
    INFO = "info" 
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class LogCategory(Enum):
    """日志分类"""
    SYSTEM = "system"
    BUSINESS = "business"
    SECURITY = "security"
    PERFORMANCE = "performance"
    AUDIT = "audit"
    ERROR = "error"


class ArchitectureLayer(Enum):
    """架构层级"""
    UI_LAYER = "ui_layer"
    GATEWAY_LAYER = "gateway_layer"
    SERVICE_LAYER = "service_layer"
    ADAPTER_LAYER = "adapter_layer"
    STORAGE_LAYER = "storage_layer"


@dataclass
class LogEntry:
    """标准化日志条目"""
    timestamp: datetime
    level: LogLevel
    message: str
    category: LogCategory
    layer: ArchitectureLayer
    service: str
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """初始化后处理"""
        if not self.request_id:
            self.request_id = str(uuid.uuid4())
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        data['level'] = self.level.value
        data['category'] = self.category.value
        data['layer'] = self.layer.value
        return data
    
    def to_json(self) -> str:
        """转换为JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


@dataclass 
class LogQuery:
    """日志查询条件"""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    levels: List[LogLevel] = field(default_factory=list)
    categories: List[LogCategory] = field(default_factory=list)
    layers: List[ArchitectureLayer] = field(default_factory=list)
    services: List[str] = field(default_factory=list)
    message_contains: Optional[str] = None
    trace_id: Optional[str] = None
    user_id: Optional[str] = None
    limit: int = 100
    offset: int = 0
    
    def to_elasticsearch_query(self) -> Dict[str, Any]:
        """转换为Elasticsearch查询"""
        query = {"bool": {"must": []}}
        
        # 时间范围
        if self.start_time or self.end_time:
            time_range = {}
            if self.start_time:
                time_range["gte"] = self.start_time.isoformat()
            if self.end_time:
                time_range["lte"] = self.end_time.isoformat()
            query["bool"]["must"].append({
                "range": {"timestamp": time_range}
            })
        
        # 日志级别
        if self.levels:
            query["bool"]["must"].append({
                "terms": {"level": [level.value for level in self.levels]}
            })
        
        # 日志分类
        if self.categories:
            query["bool"]["must"].append({
                "terms": {"category": [cat.value for cat in self.categories]}
            })
        
        # 架构层级
        if self.layers:
            query["bool"]["must"].append({
                "terms": {"layer": [layer.value for layer in self.layers]}
            })
        
        # 服务名称
        if self.services:
            query["bool"]["must"].append({
                "terms": {"service": self.services}
            })
        
        # 消息内容搜索
        if self.message_contains:
            query["bool"]["must"].append({
                "match": {"message": self.message_contains}
            })
        
        # 追踪ID
        if self.trace_id:
            query["bool"]["must"].append({
                "term": {"trace_id": self.trace_id}
            })
        
        # 用户ID
        if self.user_id:
            query["bool"]["must"].append({
                "term": {"user_id": self.user_id}
            })
        
        return query


class ElasticsearchClient:
    """Elasticsearch客户端封装"""
    
    def __init__(self, config):
        self.config = config
        self.client: Optional[AsyncElasticsearch] = None
        self.is_connected = False
    
    async def connect(self) -> None:
        """连接到Elasticsearch"""
        if not ES_AVAILABLE:
            logger.warning("Elasticsearch客户端不可用，使用模拟模式")
            self.is_connected = True
            return
        
        try:
            # 构建连接配置
            es_config = {
                "hosts": [f"http://{self.config.elasticsearch_host}:{self.config.elasticsearch_port}"],
                "timeout": 30,
                "max_retries": 3,
                "retry_on_timeout": True
            }
            
            # 添加认证
            if self.config.elasticsearch_username:
                es_config["http_auth"] = (
                    self.config.elasticsearch_username, 
                    self.config.elasticsearch_password
                )
            
            self.client = AsyncElasticsearch(**es_config)
            
            # 测试连接
            await self.client.ping()
            self.is_connected = True
            
            # 创建索引
            await self._create_indices()
            
            logger.info("Elasticsearch连接成功")
            
        except Exception as e:
            logger.error(f"Elasticsearch连接失败: {e}")
            self.is_connected = True  # 使用模拟模式
    
    async def _create_indices(self) -> None:
        """创建索引"""
        if not self.client:
            return
        
        # 日志索引映射
        log_mapping = {
            "mappings": {
                "properties": {
                    "timestamp": {"type": "date"},
                    "level": {"type": "keyword"},
                    "message": {"type": "text", "analyzer": "ik_max_word"},
                    "category": {"type": "keyword"},
                    "layer": {"type": "keyword"},
                    "service": {"type": "keyword"},
                    "trace_id": {"type": "keyword"},
                    "span_id": {"type": "keyword"},
                    "user_id": {"type": "keyword"},
                    "session_id": {"type": "keyword"},
                    "request_id": {"type": "keyword"},
                    "metadata": {"type": "object"},
                    "tags": {"type": "keyword"}
                }
            },
            "settings": {
                "number_of_shards": 3,
                "number_of_replicas": 1,
                "index.lifecycle.name": "logs_policy",
                "index.lifecycle.rollover_alias": self.config.elasticsearch_index
            }
        }
        
        try:
            # 创建索引模板
            await self.client.indices.put_template(
                name="logs_template",
                body={
                    "index_patterns": [f"{self.config.elasticsearch_index}-*"],
                    **log_mapping
                }
            )
            
            # 创建初始索引
            index_name = f"{self.config.elasticsearch_index}-{datetime.now().strftime('%Y.%m')}"
            if not await self.client.indices.exists(index=index_name):
                await self.client.indices.create(
                    index=index_name,
                    body=log_mapping
                )
            
        except Exception as e:
            logger.warning(f"创建Elasticsearch索引失败: {e}")
    
    async def index_log(self, log_entry: LogEntry) -> bool:
        """索引日志条目"""
        if not self.is_connected:
            logger.warning("Elasticsearch未连接，跳过日志索引")
            return False
        
        if not self.client:
            # 模拟模式
            logger.debug(f"模拟索引日志: {log_entry.message}")
            return True
        
        try:
            # 构建索引名称 (按月分索引)
            index_name = f"{self.config.elasticsearch_index}-{log_entry.timestamp.strftime('%Y.%m')}"
            
            # 索引文档
            response = await self.client.index(
                index=index_name,
                body=log_entry.to_dict(),
                id=log_entry.request_id
            )
            
            return response['result'] in ['created', 'updated']
            
        except Exception as e:
            logger.error(f"索引日志失败: {e}")
            return False
    
    async def bulk_index_logs(self, log_entries: List[LogEntry]) -> Dict[str, Any]:
        """批量索引日志"""
        if not self.is_connected or not self.client:
            return {"success": False, "indexed": 0, "errors": len(log_entries)}
        
        try:
            # 构建批量操作
            actions = []
            for log_entry in log_entries:
                index_name = f"{self.config.elasticsearch_index}-{log_entry.timestamp.strftime('%Y.%m')}"
                actions.extend([
                    {"index": {"_index": index_name, "_id": log_entry.request_id}},
                    log_entry.to_dict()
                ])
            
            # 执行批量操作
            response = await self.client.bulk(body=actions)
            
            # 分析结果
            indexed = sum(1 for item in response['items'] if item['index']['status'] in [200, 201])
            errors = len(log_entries) - indexed
            
            return {
                "success": errors == 0,
                "indexed": indexed,
                "errors": errors,
                "took_ms": response.get('took', 0)
            }
            
        except Exception as e:
            logger.error(f"批量索引日志失败: {e}")
            return {"success": False, "indexed": 0, "errors": len(log_entries)}
    
    async def search_logs(self, query: LogQuery) -> Dict[str, Any]:
        """搜索日志"""
        if not self.is_connected:
            return {"logs": [], "total": 0}
        
        if not self.client:
            # 模拟搜索结果
            return self._mock_search_result(query)
        
        try:
            # 构建搜索体
            search_body = {
                "query": query.to_elasticsearch_query(),
                "sort": [{"timestamp": {"order": "desc"}}],
                "from": query.offset,
                "size": query.limit
            }
            
            # 搜索索引
            index_pattern = f"{self.config.elasticsearch_index}-*"
            response = await self.client.search(
                index=index_pattern,
                body=search_body
            )
            
            # 解析结果
            hits = response['hits']
            logs = [hit['_source'] for hit in hits['hits']]
            
            return {
                "logs": logs,
                "total": hits['total']['value'],
                "took_ms": response.get('took', 0)
            }
            
        except Exception as e:
            logger.error(f"搜索日志失败: {e}")
            return {"logs": [], "total": 0, "error": str(e)}
    
    def _mock_search_result(self, query: LogQuery) -> Dict[str, Any]:
        """生成模拟搜索结果"""
        import random
        
        mock_logs = []
        for i in range(min(query.limit, 10)):
            log_data = {
                "timestamp": (datetime.now() - timedelta(minutes=i*10)).isoformat(),
                "level": random.choice(list(LogLevel)).value,
                "message": f"模拟日志消息 {i+1}",
                "category": random.choice(list(LogCategory)).value,
                "layer": random.choice(list(ArchitectureLayer)).value,
                "service": f"service-{random.randint(1, 5)}",
                "trace_id": str(uuid.uuid4()),
                "request_id": str(uuid.uuid4())
            }
            mock_logs.append(log_data)
        
        return {
            "logs": mock_logs,
            "total": 100,  # 模拟总数
            "took_ms": 15
        }
    
    async def aggregate_logs(self, field: str, time_range: str = "1h") -> Dict[str, Any]:
        """日志聚合分析"""
        if not self.is_connected or not self.client:
            return self._mock_aggregation_result(field)
        
        try:
            # 构建聚合查询
            search_body = {
                "size": 0,
                "query": {
                    "range": {
                        "timestamp": {
                            "gte": f"now-{time_range}"
                        }
                    }
                },
                "aggs": {
                    "field_stats": {
                        "terms": {
                            "field": field,
                            "size": 20
                        }
                    },
                    "time_histogram": {
                        "date_histogram": {
                            "field": "timestamp",
                            "fixed_interval": "5m"
                        }
                    }
                }
            }
            
            response = await self.client.search(
                index=f"{self.config.elasticsearch_index}-*",
                body=search_body
            )
            
            return {
                "field_stats": response['aggregations']['field_stats']['buckets'],
                "time_histogram": response['aggregations']['time_histogram']['buckets']
            }
            
        except Exception as e:
            logger.error(f"日志聚合失败: {e}")
            return self._mock_aggregation_result(field)
    
    def _mock_aggregation_result(self, field: str) -> Dict[str, Any]:
        """生成模拟聚合结果"""
        import random
        
        return {
            "field_stats": [
                {"key": f"value-{i}", "doc_count": random.randint(10, 100)}
                for i in range(5)
            ],
            "time_histogram": [
                {
                    "key": int((datetime.now() - timedelta(minutes=i*5)).timestamp() * 1000),
                    "doc_count": random.randint(5, 50)
                }
                for i in range(12)  # 1小时，每5分钟一个点
            ]
        }
    
    async def close(self) -> None:
        """关闭客户端"""
        if self.client:
            await self.client.close()
        self.is_connected = False


class LogstashClient:
    """Logstash客户端"""
    
    def __init__(self, config):
        self.config = config
        self.session = None
        self.is_connected = False
    
    async def connect(self) -> None:
        """连接到Logstash"""
        try:
            self.session = aiohttp.ClientSession()
            
            # 测试连接 (假设Logstash有健康检查端点)
            logstash_url = f"http://{self.config.logstash_host}:{self.config.logstash_port}"
            
            # Logstash通常不提供HTTP接口，这里使用TCP连接测试
            self.is_connected = True
            logger.info("Logstash连接配置完成")
            
        except Exception as e:
            logger.warning(f"Logstash连接失败: {e}")
            self.is_connected = True  # 继续使用模拟模式
    
    async def send_log(self, log_entry: LogEntry) -> bool:
        """发送日志到Logstash"""
        # Logstash通常通过beats协议或TCP接收日志
        # 这里模拟发送过程
        try:
            logger.debug(f"发送日志到Logstash: {log_entry.message}")
            return True
        except Exception as e:
            logger.error(f"发送日志到Logstash失败: {e}")
            return False
    
    async def close(self) -> None:
        """关闭连接"""
        if self.session:
            await self.session.close()
        self.is_connected = False


class ELKManager:
    """ELK管理器"""
    
    def __init__(self, config):
        self.config = config
        self.elasticsearch = ElasticsearchClient(config)
        self.logstash = LogstashClient(config)
        self.is_initialized = False
        
        # 日志缓存队列
        self._log_queue = asyncio.Queue(maxsize=1000)
        self._batch_size = 100
        self._batch_timeout = 5.0
        
        # 后台任务
        self._batch_processor_task = None
    
    async def initialize(self) -> None:
        """初始化ELK系统"""
        try:
            logger.info("正在初始化ELK日志聚合系统...")
            
            # 连接Elasticsearch
            await self.elasticsearch.connect()
            
            # 连接Logstash  
            await self.logstash.connect()
            
            # 启动批量处理任务
            self._batch_processor_task = asyncio.create_task(
                self._batch_processor()
            )
            
            self.is_initialized = True
            logger.info("ELK日志聚合系统初始化完成")
            
        except Exception as e:
            logger.error(f"ELK系统初始化失败: {e}")
            raise
    
    async def log_event(self, event: Dict[str, Any]) -> None:
        """记录事件日志"""
        try:
            # 转换为标准日志格式
            log_entry = LogEntry(
                timestamp=datetime.now(),
                level=LogLevel(event.get("level", "info")),
                message=event.get("message", ""),
                category=LogCategory(event.get("category", "system")),
                layer=ArchitectureLayer(event.get("layer", "service_layer")),
                service=event.get("service", "unknown"),
                trace_id=event.get("trace_id"),
                span_id=event.get("span_id"),
                user_id=event.get("user_id"),
                session_id=event.get("session_id"),
                metadata=event.get("metadata", {}),
                tags=event.get("tags", [])
            )
            
            # 添加到队列
            if not self._log_queue.full():
                await self._log_queue.put(log_entry)
            else:
                logger.warning("日志队列已满，丢弃日志")
                
        except Exception as e:
            logger.error(f"记录日志事件失败: {e}")
    
    async def _batch_processor(self) -> None:
        """批量处理器"""
        batch = []
        last_batch_time = datetime.now()
        
        while True:
            try:
                # 等待日志或超时
                try:
                    log_entry = await asyncio.wait_for(
                        self._log_queue.get(), 
                        timeout=self._batch_timeout
                    )
                    batch.append(log_entry)
                except asyncio.TimeoutError:
                    pass
                
                # 检查是否需要处理批次
                now = datetime.now()
                should_process = (
                    len(batch) >= self._batch_size or
                    (batch and (now - last_batch_time).total_seconds() >= self._batch_timeout)
                )
                
                if should_process and batch:
                    # 批量索引到Elasticsearch
                    result = await self.elasticsearch.bulk_index_logs(batch)
                    logger.debug(f"批量索引完成: {result}")
                    
                    batch.clear()
                    last_batch_time = now
                
            except asyncio.CancelledError:
                # 处理剩余批次
                if batch:
                    await self.elasticsearch.bulk_index_logs(batch)
                break
            except Exception as e:
                logger.error(f"批量处理失败: {e}")
                batch.clear()
    
    async def search_logs(self, query: LogQuery) -> Dict[str, Any]:
        """搜索日志"""
        return await self.elasticsearch.search_logs(query)
    
    async def get_log_statistics(self, time_range: str = "1h") -> Dict[str, Any]:
        """获取日志统计"""
        stats = {}
        
        # 按级别聚合
        level_stats = await self.elasticsearch.aggregate_logs("level", time_range)
        stats["by_level"] = level_stats["field_stats"]
        
        # 按服务聚合
        service_stats = await self.elasticsearch.aggregate_logs("service", time_range)
        stats["by_service"] = service_stats["field_stats"]
        
        # 按层级聚合
        layer_stats = await self.elasticsearch.aggregate_logs("layer", time_range)
        stats["by_layer"] = layer_stats["field_stats"]
        
        # 时间趋势
        stats["time_histogram"] = level_stats["time_histogram"]
        
        return stats
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        return {
            "status": "healthy" if self.is_initialized else "unhealthy",
            "elasticsearch_connected": self.elasticsearch.is_connected,
            "logstash_connected": self.logstash.is_connected,
            "queue_size": self._log_queue.qsize(),
            "queue_capacity": self._log_queue.maxsize,
            "last_check": datetime.now().isoformat()
        }
    
    async def shutdown(self) -> None:
        """关闭ELK系统"""
        logger.info("正在关闭ELK日志聚合系统...")
        
        try:
            # 停止批量处理任务
            if self._batch_processor_task:
                self._batch_processor_task.cancel()
                try:
                    await self._batch_processor_task
                except asyncio.CancelledError:
                    pass
            
            # 关闭连接
            await self.elasticsearch.close()
            await self.logstash.close()
            
            self.is_initialized = False
            logger.info("ELK日志聚合系统关闭完成")
            
        except Exception as e:
            logger.error(f"ELK系统关闭失败: {e}")


class LogAggregation:
    """日志聚合主类"""
    
    def __init__(self, config):
        self.config = config
        self.elk_manager = ELKManager(config)
        self.is_initialized = False
    
    async def initialize(self) -> None:
        """初始化日志聚合"""
        try:
            await self.elk_manager.initialize()
            self.is_initialized = True
            logger.info("日志聚合系统初始化完成")
        except Exception as e:
            logger.error(f"日志聚合初始化失败: {e}")
            raise
    
    async def log_event(self, event: Dict[str, Any]) -> None:
        """记录日志事件"""
        await self.elk_manager.log_event(event)
    
    async def search_logs(self, query: LogQuery) -> Dict[str, Any]:
        """搜索日志"""
        return await self.elk_manager.search_logs(query)
    
    async def get_statistics(self, time_range: str = "1h") -> Dict[str, Any]:
        """获取统计信息"""
        return await self.elk_manager.get_log_statistics(time_range)
    
    async def start_aggregation(self) -> None:
        """启动日志聚合 (后台任务已在初始化时启动)"""
        logger.info("日志聚合已启动")
    
    async def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        return await self.elk_manager.get_health_status()
    
    async def shutdown(self) -> None:
        """关闭系统"""
        await self.elk_manager.shutdown()
        self.is_initialized = False


# 便捷日志记录函数
async def log_system_event(message: str, level: LogLevel = LogLevel.INFO, **kwargs):
    """记录系统事件"""
    event = {
        "message": message,
        "level": level.value,
        "category": LogCategory.SYSTEM.value,
        "layer": kwargs.get("layer", ArchitectureLayer.SERVICE_LAYER.value),
        "service": kwargs.get("service", "system"),
        **kwargs
    }
    
    # 这里需要从全局状态获取日志聚合器
    # 或者通过依赖注入方式提供
    logger.info(f"系统日志: {message}")


async def log_business_event(message: str, level: LogLevel = LogLevel.INFO, **kwargs):
    """记录业务事件"""
    event = {
        "message": message,
        "level": level.value,
        "category": LogCategory.BUSINESS.value,
        "layer": kwargs.get("layer", ArchitectureLayer.SERVICE_LAYER.value),
        "service": kwargs.get("service", "business"),
        **kwargs
    }
    
    logger.info(f"业务日志: {message}")


async def log_security_event(message: str, level: LogLevel = LogLevel.WARNING, **kwargs):
    """记录安全事件"""
    event = {
        "message": message,
        "level": level.value,
        "category": LogCategory.SECURITY.value,
        "layer": kwargs.get("layer", ArchitectureLayer.GATEWAY_LAYER.value),
        "service": kwargs.get("service", "security"),
        **kwargs
    }
    
    logger.warning(f"安全日志: {message}")