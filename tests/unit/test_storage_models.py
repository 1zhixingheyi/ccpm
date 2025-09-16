"""
存储模型单元测试
测试存储层数据模型的验证和功能

File Version: v1.0
Created Date: 2025-08-29
Author: 单元测试专家
Purpose: 测试存储层数据模型
"""

import pytest
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from pydantic import ValidationError
    from storage_router.models.storage_models import (
        StorageRequest, StorageResponse, StorageHealth, 
        RequestPriority, StorageLayer, HealthStatus
    )
    STORAGE_MODELS_AVAILABLE = True
except ImportError:
    STORAGE_MODELS_AVAILABLE = False

@pytest.mark.unit
@pytest.mark.skipif(not STORAGE_MODELS_AVAILABLE, reason="存储模型未安装")
class TestStorageModels:
    """存储模型测试类"""
    
    def test_storage_request_creation(self):
        """测试存储请求模型创建"""
        request_data = {
            'request_id': 'test_123',
            'operation': 'read',
            'data_type': 'market_data',
            'key': 'AAPL_2025_08_29',
            'priority': RequestPriority.HIGH,
            'metadata': {'source': 'test'}
        }
        
        request = StorageRequest(**request_data)
        
        assert request.request_id == 'test_123'
        assert request.operation == 'read'
        assert request.priority == RequestPriority.HIGH
        assert request.metadata['source'] == 'test'
        assert isinstance(request.timestamp, datetime)
    
    def test_storage_request_validation(self):
        """测试存储请求验证"""
        # 测试无效操作
        with pytest.raises(ValidationError):
            StorageRequest(
                request_id='invalid_op',
                operation='invalid_operation',
                data_type='market_data', 
                key='test_key'
            )
        
        # 测试空key
        with pytest.raises(ValidationError):
            StorageRequest(
                request_id='empty_key',
                operation='read',
                data_type='market_data',
                key=''
            )
    
    def test_storage_response_creation(self):
        """测试存储响应模型创建"""
        response_data = {
            'request_id': 'test_123',
            'success': True,
            'data': {'symbol': 'AAPL', 'price': 150.50},
            'source_layer': StorageLayer.HOT,
            'execution_time': 0.005,
            'metadata': {'cache_hit': True}
        }
        
        response = StorageResponse(**response_data)
        
        assert response.request_id == 'test_123'
        assert response.success is True
        assert response.data['price'] == 150.50
        assert response.source_layer == StorageLayer.HOT
        assert response.execution_time == 0.005
    
    def test_storage_health_creation(self):
        """测试存储健康状态模型"""
        health_data = {
            'layer': StorageLayer.WARM,
            'status': HealthStatus.HEALTHY,
            'response_time': 0.025,
            'error_rate': 0.001,
            'connection_pool_usage': 0.65,
            'memory_usage': 0.78,
            'disk_usage': 0.45
        }
        
        health = StorageHealth(**health_data)
        
        assert health.layer == StorageLayer.WARM
        assert health.status == HealthStatus.HEALTHY
        assert health.response_time == 0.025
        assert 0 <= health.error_rate <= 1
        assert 0 <= health.connection_pool_usage <= 1
    
    def test_storage_health_validation(self):
        """测试健康状态验证"""
        # 测试无效的错误率
        with pytest.raises(ValidationError):
            StorageHealth(
                layer=StorageLayer.HOT,
                status=HealthStatus.HEALTHY,
                response_time=0.01,
                error_rate=1.5  # 超过1.0
            )
        
        # 测试负响应时间
        with pytest.raises(ValidationError):
            StorageHealth(
                layer=StorageLayer.COLD,
                status=HealthStatus.DEGRADED,
                response_time=-0.01,  # 负数
                error_rate=0.05
            )
    
    def test_model_serialization(self):
        """测试模型序列化"""
        request = StorageRequest(
            request_id='serialize_test',
            operation='write',
            data_type='strategy_data',
            key='strategy_001',
            data={'config': 'test_config'},
            priority=RequestPriority.MEDIUM
        )
        
        # 测试转换为字典
        request_dict = request.model_dump()
        assert request_dict['request_id'] == 'serialize_test'
        assert request_dict['operation'] == 'write'
        
        # 测试从字典重建
        rebuilt_request = StorageRequest(**request_dict)
        assert rebuilt_request.request_id == request.request_id
        assert rebuilt_request.operation == request.operation
    
    def test_model_json_serialization(self):
        """测试JSON序列化"""
        response = StorageResponse(
            request_id='json_test',
            success=True,
            data={'timestamp': datetime.now().isoformat()},
            source_layer=StorageLayer.WARM,
            execution_time=0.012
        )
        
        # 测试JSON导出
        json_str = response.model_dump_json()
        assert 'json_test' in json_str
        assert 'WARM' in json_str
        
        # 测试JSON导入
        rebuilt_response = StorageResponse.model_validate_json(json_str)
        assert rebuilt_response.request_id == response.request_id
    
    def test_enum_values(self):
        """测试枚举值"""
        # 测试存储层枚举
        assert StorageLayer.HOT.value == 'hot'
        assert StorageLayer.WARM.value == 'warm'
        assert StorageLayer.COOL.value == 'cool'
        assert StorageLayer.COLD.value == 'cold'
        
        # 测试优先级枚举
        assert RequestPriority.LOW.value == 'low'
        assert RequestPriority.MEDIUM.value == 'medium'
        assert RequestPriority.HIGH.value == 'high'
        assert RequestPriority.CRITICAL.value == 'critical'
        
        # 测试健康状态枚举
        assert HealthStatus.HEALTHY.value == 'healthy'
        assert HealthStatus.DEGRADED.value == 'degraded'
        assert HealthStatus.UNHEALTHY.value == 'unhealthy'
    
    def test_data_size_estimation(self):
        """测试数据大小估算"""
        # 小数据
        small_request = StorageRequest(
            request_id='small_data',
            operation='read',
            data_type='config',
            key='small_key',
            data={'value': 'small'}
        )
        estimated_size = small_request.estimate_data_size()
        assert estimated_size > 0
        assert estimated_size < 1000  # 应该小于1KB
        
        # 大数据
        large_data = {'large_array': list(range(10000))}
        large_request = StorageRequest(
            request_id='large_data',
            operation='write',
            data_type='bulk_data',
            key='large_key',
            data=large_data
        )
        large_estimated_size = large_request.estimate_data_size()
        assert large_estimated_size > estimated_size
    
    def test_priority_comparison(self):
        """测试优先级比较"""
        low_req = StorageRequest(
            request_id='low',
            operation='read',
            data_type='test',
            key='key1',
            priority=RequestPriority.LOW
        )
        
        high_req = StorageRequest(
            request_id='high', 
            operation='read',
            data_type='test',
            key='key2',
            priority=RequestPriority.HIGH
        )
        
        critical_req = StorageRequest(
            request_id='critical',
            operation='write',
            data_type='test', 
            key='key3',
            priority=RequestPriority.CRITICAL
        )
        
        # 测试优先级值
        assert low_req.priority.value == 'low'
        assert high_req.priority.value == 'high'
        assert critical_req.priority.value == 'critical'
        
        # 测试优先级排序
        requests = [low_req, high_req, critical_req]
        # 这里可以添加具体的优先级排序逻辑测试

@pytest.mark.unit
class TestStorageModelEdgeCases:
    """存储模型边界测试"""
    
    @pytest.mark.skipif(not STORAGE_MODELS_AVAILABLE, reason="存储模型未安装")
    def test_empty_data_handling(self):
        """测试空数据处理"""
        request = StorageRequest(
            request_id='empty_data',
            operation='read',
            data_type='test',
            key='empty_key',
            data=None
        )
        
        assert request.data is None
        assert request.estimate_data_size() == 0
    
    @pytest.mark.skipif(not STORAGE_MODELS_AVAILABLE, reason="存储模型未安装")
    def test_large_metadata_handling(self):
        """测试大量元数据处理"""
        large_metadata = {f'key_{i}': f'value_{i}' for i in range(1000)}
        
        request = StorageRequest(
            request_id='large_metadata',
            operation='write',
            data_type='test',
            key='meta_key',
            metadata=large_metadata
        )
        
        assert len(request.metadata) == 1000
        assert request.metadata['key_999'] == 'value_999'
    
    @pytest.mark.skipif(not STORAGE_MODELS_AVAILABLE, reason="存储模型未安装")
    def test_unicode_data_handling(self):
        """测试Unicode数据处理"""
        unicode_data = {
            'chinese': '中文测试数据',
            'emoji': '🚀📊💰',
            'special_chars': 'åäöüß'
        }
        
        request = StorageRequest(
            request_id='unicode_test',
            operation='write',
            data_type='i18n_data',
            key='unicode_key',
            data=unicode_data
        )
        
        assert request.data['chinese'] == '中文测试数据'
        assert request.data['emoji'] == '🚀📊💰'
        
        # 测试序列化
        json_str = request.model_dump_json()
        rebuilt = StorageRequest.model_validate_json(json_str)
        assert rebuilt.data['chinese'] == unicode_data['chinese']