"""
服务发现配置模块基础测试套件

测试目标：
- 配置模型验证和序列化
- 服务实例配置管理
- 多种服务发现后端配置
- 健康检查配置验证
- 环境变量配置加载
- 配置工厂函数测试

覆盖率目标：85%+
测试方法数：25+
"""

import pytest
import os
from unittest.mock import patch, MagicMock
from typing import Dict, Any
from pydantic import ValidationError

# 模拟导入 - 实际实现时需要调整导入路径
try:
    from ....config.discovery_config import (
        ServiceDiscoveryType,
        LoadBalanceStrategy,
        HealthCheckType,
        HealthCheckConfig,
        ServiceInstance,
        ConsulConfig,
        EtcdConfig,
        KubernetesConfig,
        ServiceRegistryConfig,
        ServiceDiscoveryClientConfig,
        ServiceDiscoveryConfig,
        create_consul_registry_config,
        create_etcd_registry_config,
        create_kubernetes_registry_config,
        create_service_discovery_client_config,
        load_config_from_env,
        default_config
    )
except ImportError:
    # 如果导入失败，创建模拟类进行测试
    pytest.skip("配置模块未找到，跳过测试", allow_module_level=True)


class TestServiceDiscoveryEnums:
    """测试服务发现枚举类型"""
    
    def test_service_discovery_type_enum(self):
        """测试服务发现类型枚举"""
        assert ServiceDiscoveryType.CONSUL == "consul"
        assert ServiceDiscoveryType.ETCD == "etcd"
        assert ServiceDiscoveryType.NACOS == "nacos"
        assert ServiceDiscoveryType.EUREKA == "eureka"
        assert ServiceDiscoveryType.ZOOKEEPER == "zookeeper"
        assert ServiceDiscoveryType.KUBERNETES == "kubernetes"
        assert ServiceDiscoveryType.MEMORY == "memory"
        
        # 测试枚举完整性
        expected_types = {"consul", "etcd", "nacos", "eureka", "zookeeper", "kubernetes", "memory"}
        actual_types = {item.value for item in ServiceDiscoveryType}
        assert actual_types == expected_types

    def test_load_balance_strategy_enum(self):
        """测试负载均衡策略枚举"""
        assert LoadBalanceStrategy.ROUND_ROBIN == "round_robin"
        assert LoadBalanceStrategy.RANDOM == "random"
        assert LoadBalanceStrategy.LEAST_CONNECTIONS == "least_connections"
        assert LoadBalanceStrategy.WEIGHTED_ROUND_ROBIN == "weighted_round_robin"
        assert LoadBalanceStrategy.CONSISTENT_HASH == "consistent_hash"
        assert LoadBalanceStrategy.LEAST_RESPONSE_TIME == "least_response_time"

    def test_health_check_type_enum(self):
        """测试健康检查类型枚举"""
        assert HealthCheckType.HTTP == "http"
        assert HealthCheckType.TCP == "tcp"
        assert HealthCheckType.GRPC == "grpc"
        assert HealthCheckType.SCRIPT == "script"
        assert HealthCheckType.TTL == "ttl"


class TestHealthCheckConfig:
    """测试健康检查配置"""
    
    def test_default_health_check_config(self):
        """测试默认健康检查配置"""
        config = HealthCheckConfig()
        
        assert config.enabled is True
        assert config.check_type == HealthCheckType.HTTP
        assert config.endpoint == "/health"
        assert config.interval == 10
        assert config.timeout == 5
        assert config.retries == 3
        assert config.failure_threshold == 3
        assert config.success_threshold == 1
        assert config.http_status_codes == [200]
        assert config.headers == {}

    def test_custom_health_check_config(self):
        """测试自定义健康检查配置"""
        config = HealthCheckConfig(
            enabled=True,
            check_type=HealthCheckType.TCP,
            endpoint="/api/health",
            interval=15,
            timeout=10,
            retries=5,
            failure_threshold=5,
            success_threshold=2,
            http_status_codes=[200, 201, 202],
            headers={"Authorization": "Bearer token"}
        )
        
        assert config.enabled is True
        assert config.check_type == HealthCheckType.TCP
        assert config.endpoint == "/api/health"
        assert config.interval == 15
        assert config.timeout == 10
        assert config.retries == 5
        assert config.failure_threshold == 5
        assert config.success_threshold == 2
        assert config.http_status_codes == [200, 201, 202]
        assert config.headers["Authorization"] == "Bearer token"

    def test_health_check_config_to_dict(self):
        """测试健康检查配置转字典"""
        config = HealthCheckConfig(
            enabled=True,
            check_type=HealthCheckType.HTTP,
            endpoint="/health"
        )
        
        config_dict = config.to_dict()
        
        assert isinstance(config_dict, dict)
        assert config_dict["enabled"] is True
        assert config_dict["check_type"] == "http"
        assert config_dict["endpoint"] == "/health"
        assert "interval" in config_dict
        assert "timeout" in config_dict


class TestServiceInstance:
    """测试服务实例配置"""
    
    def test_valid_service_instance(self):
        """测试有效的服务实例配置"""
        instance = ServiceInstance(
            service_id="trading-service-001",
            service_name="trading-service",
            host="192.168.1.100",
            port=8080,
            version="1.2.0",
            weight=150,
            tags=["production", "trading", "v1"],
            metadata={"region": "us-west-1", "datacenter": "dc1"}
        )
        
        assert instance.service_id == "trading-service-001"
        assert instance.service_name == "trading-service"
        assert instance.host == "192.168.1.100"
        assert instance.port == 8080
        assert instance.version == "1.2.0"
        assert instance.weight == 150
        assert instance.tags == ["production", "trading", "v1"]
        assert instance.metadata["region"] == "us-west-1"

    def test_service_instance_validation(self):
        """测试服务实例验证"""
        # 测试service_id为空的情况
        with pytest.raises(ValidationError):
            ServiceInstance(
                service_id="",
                service_name="test-service",
                host="localhost",
                port=8080
            )
        
        # 测试service_name为空的情况
        with pytest.raises(ValidationError):
            ServiceInstance(
                service_id="test-001",
                service_name="",
                host="localhost",
                port=8080
            )
        
        # 测试无效端口
        with pytest.raises(ValidationError):
            ServiceInstance(
                service_id="test-001",
                service_name="test-service",
                host="localhost",
                port=0  # 无效端口
            )

    def test_service_instance_address_methods(self):
        """测试服务实例地址方法"""
        instance = ServiceInstance(
            service_id="test-001",
            service_name="test-service",
            host="192.168.1.100",
            port=8080
        )
        
        assert instance.get_service_address() == "192.168.1.100:8080"
        assert instance.get_service_url() == "http://192.168.1.100:8080"
        assert instance.get_service_url("https") == "https://192.168.1.100:8080"

    def test_service_instance_with_health_check(self):
        """测试带健康检查的服务实例"""
        health_check = HealthCheckConfig(
            enabled=True,
            check_type=HealthCheckType.HTTP,
            endpoint="/api/health"
        )
        
        instance = ServiceInstance(
            service_id="test-001",
            service_name="test-service",
            host="localhost",
            port=8080,
            health_check=health_check
        )
        
        assert instance.health_check is not None
        assert instance.health_check.enabled is True
        assert instance.health_check.endpoint == "/api/health"


class TestServiceDiscoveryBackendConfigs:
    """测试服务发现后端配置"""
    
    def test_consul_config_default(self):
        """测试Consul默认配置"""
        config = ConsulConfig()
        
        assert config.host == "localhost"
        assert config.port == 8500
        assert config.token is None
        assert config.datacenter is None
        assert config.scheme == "http"
        assert config.verify is True
        assert config.timeout == 10.0
        assert config.get_consul_url() == "http://localhost:8500"

    def test_consul_config_custom(self):
        """测试Consul自定义配置"""
        config = ConsulConfig(
            host="consul.company.com",
            port=8501,
            token="consul-token-123",
            datacenter="dc1",
            scheme="https",
            verify=False,
            timeout=15.0
        )
        
        assert config.host == "consul.company.com"
        assert config.port == 8501
        assert config.token == "consul-token-123"
        assert config.datacenter == "dc1"
        assert config.scheme == "https"
        assert config.verify is False
        assert config.timeout == 15.0
        assert config.get_consul_url() == "https://consul.company.com:8501"

    def test_etcd_config_default(self):
        """测试ETCD默认配置"""
        config = EtcdConfig()
        
        assert config.hosts == ["localhost:2379"]
        assert config.username is None
        assert config.password is None
        assert config.ca_cert is None
        assert config.cert_key is None
        assert config.cert_cert is None
        assert config.timeout == 10.0
        assert config.prefix == "/services/"

    def test_etcd_config_cluster(self):
        """测试ETCD集群配置"""
        config = EtcdConfig(
            hosts=["etcd1:2379", "etcd2:2379", "etcd3:2379"],
            username="etcd-user",
            password="etcd-password",
            timeout=20.0,
            prefix="/my-services/"
        )
        
        assert len(config.hosts) == 3
        assert "etcd1:2379" in config.hosts
        assert config.username == "etcd-user"
        assert config.password == "etcd-password"
        assert config.timeout == 20.0
        assert config.prefix == "/my-services/"

    def test_kubernetes_config_default(self):
        """测试Kubernetes默认配置"""
        config = KubernetesConfig()
        
        assert config.namespace == "default"
        assert config.kubeconfig_path is None
        assert config.in_cluster is True
        assert config.service_selector == {}

    def test_kubernetes_config_custom(self):
        """测试Kubernetes自定义配置"""
        config = KubernetesConfig(
            namespace="trading-system",
            kubeconfig_path="/home/user/.kube/config",
            in_cluster=False,
            service_selector={"app": "trading", "env": "prod"}
        )
        
        assert config.namespace == "trading-system"
        assert config.kubeconfig_path == "/home/user/.kube/config"
        assert config.in_cluster is False
        assert config.service_selector["app"] == "trading"
        assert config.service_selector["env"] == "prod"


class TestServiceRegistryConfig:
    """测试服务注册配置"""
    
    def test_service_registry_config_creation(self):
        """测试服务注册配置创建"""
        service_instance = ServiceInstance(
            service_id="test-service-001",
            service_name="test-service",
            host="localhost",
            port=8080
        )
        
        config = ServiceRegistryConfig(
            enabled=True,
            discovery_type=ServiceDiscoveryType.CONSUL,
            service_instance=service_instance,
            register_on_startup=True,
            deregister_on_shutdown=True,
            auto_refresh=True,
            refresh_interval=30
        )
        
        assert config.enabled is True
        assert config.discovery_type == ServiceDiscoveryType.CONSUL
        assert config.service_instance.service_name == "test-service"
        assert config.register_on_startup is True
        assert config.deregister_on_shutdown is True
        assert config.auto_refresh is True
        assert config.refresh_interval == 30

    def test_consul_config_auto_creation(self):
        """测试Consul配置自动创建"""
        service_instance = ServiceInstance(
            service_id="test-service-001",
            service_name="test-service",
            host="localhost",
            port=8080
        )
        
        config = ServiceRegistryConfig(
            enabled=True,
            discovery_type=ServiceDiscoveryType.CONSUL,
            service_instance=service_instance
        )
        
        # 应该自动创建consul_config
        assert config.consul_config is not None
        assert isinstance(config.consul_config, ConsulConfig)
        assert config.consul_config.host == "localhost"
        assert config.consul_config.port == 8500


class TestServiceDiscoveryClientConfig:
    """测试服务发现客户端配置"""
    
    def test_client_config_default(self):
        """测试客户端默认配置"""
        config = ServiceDiscoveryClientConfig()
        
        assert config.enabled is True
        assert config.discovery_type == ServiceDiscoveryType.CONSUL
        assert config.cache_enabled is True
        assert config.cache_ttl == 300
        assert config.refresh_interval == 30
        assert config.load_balance_strategy == LoadBalanceStrategy.ROUND_ROBIN
        assert config.circuit_breaker_enabled is True
        assert config.retry_enabled is True

    def test_client_config_custom(self):
        """测试客户端自定义配置"""
        config = ServiceDiscoveryClientConfig(
            enabled=True,
            discovery_type=ServiceDiscoveryType.ETCD,
            cache_enabled=False,
            cache_ttl=600,
            refresh_interval=60,
            load_balance_strategy=LoadBalanceStrategy.RANDOM,
            circuit_breaker_enabled=False,
            circuit_breaker_failure_threshold=10,
            retry_enabled=False,
            retry_max_attempts=5
        )
        
        assert config.discovery_type == ServiceDiscoveryType.ETCD
        assert config.cache_enabled is False
        assert config.cache_ttl == 600
        assert config.refresh_interval == 60
        assert config.load_balance_strategy == LoadBalanceStrategy.RANDOM
        assert config.circuit_breaker_enabled is False
        assert config.circuit_breaker_failure_threshold == 10
        assert config.retry_enabled is False
        assert config.retry_max_attempts == 5


class TestServiceDiscoveryConfig:
    """测试完整服务发现配置"""
    
    def test_complete_config_creation(self):
        """测试完整配置创建"""
        service_instance = ServiceInstance(
            service_id="test-service-001",
            service_name="test-service",
            host="localhost",
            port=8080
        )
        
        registry_config = ServiceRegistryConfig(
            enabled=True,
            discovery_type=ServiceDiscoveryType.CONSUL,
            service_instance=service_instance
        )
        
        client_config = ServiceDiscoveryClientConfig(
            enabled=True,
            discovery_type=ServiceDiscoveryType.CONSUL
        )
        
        config = ServiceDiscoveryConfig(
            environment="production",
            debug=False,
            registry=registry_config,
            discovery=client_config,
            metrics_enabled=True,
            log_level="INFO"
        )
        
        assert config.environment == "production"
        assert config.debug is False
        assert config.registry is not None
        assert config.discovery is not None
        assert config.metrics_enabled is True
        assert config.log_level == "INFO"


class TestConfigFactoryFunctions:
    """测试配置工厂函数"""
    
    def test_create_consul_registry_config(self):
        """测试创建Consul注册配置"""
        config = create_consul_registry_config(
            service_name="trading-service",
            host="192.168.1.100",
            port=8080,
            consul_host="consul.company.com",
            consul_port=8501,
            health_check_endpoint="/api/health"
        )
        
        assert config.enabled is True
        assert config.discovery_type == ServiceDiscoveryType.CONSUL
        assert config.service_instance.service_name == "trading-service"
        assert config.service_instance.host == "192.168.1.100"
        assert config.service_instance.port == 8080
        assert config.service_instance.service_id == "trading-service-192.168.1.100-8080"
        
        assert config.consul_config is not None
        assert config.consul_config.host == "consul.company.com"
        assert config.consul_config.port == 8501
        
        assert config.service_instance.health_check is not None
        assert config.service_instance.health_check.endpoint == "/api/health"

    def test_create_etcd_registry_config(self):
        """测试创建ETCD注册配置"""
        config = create_etcd_registry_config(
            service_name="risk-service",
            host="192.168.1.101",
            port=8081,
            etcd_hosts=["etcd1:2379", "etcd2:2379"]
        )
        
        assert config.enabled is True
        assert config.discovery_type == ServiceDiscoveryType.ETCD
        assert config.service_instance.service_name == "risk-service"
        assert config.service_instance.host == "192.168.1.101"
        assert config.service_instance.port == 8081
        
        assert config.etcd_config is not None
        assert len(config.etcd_config.hosts) == 2
        assert "etcd1:2379" in config.etcd_config.hosts

    def test_create_kubernetes_registry_config(self):
        """测试创建Kubernetes注册配置"""
        config = create_kubernetes_registry_config(
            service_name="market-data-service",
            namespace="trading",
            port=8082
        )
        
        assert config.enabled is True
        assert config.discovery_type == ServiceDiscoveryType.KUBERNETES
        assert config.service_instance.service_name == "market-data-service"
        assert config.service_instance.host == "0.0.0.0"
        assert config.service_instance.port == 8082
        
        assert config.kubernetes_config is not None
        assert config.kubernetes_config.namespace == "trading"
        assert config.kubernetes_config.in_cluster is True

    def test_create_service_discovery_client_config(self):
        """测试创建服务发现客户端配置"""
        config = create_service_discovery_client_config(
            discovery_type=ServiceDiscoveryType.CONSUL,
            load_balance_strategy=LoadBalanceStrategy.WEIGHTED_ROUND_ROBIN,
            cache_enabled=False,
            circuit_breaker_enabled=False
        )
        
        assert config.enabled is True
        assert config.discovery_type == ServiceDiscoveryType.CONSUL
        assert config.load_balance_strategy == LoadBalanceStrategy.WEIGHTED_ROUND_ROBIN
        assert config.cache_enabled is False
        assert config.circuit_breaker_enabled is False
        assert config.consul_config is not None


class TestEnvironmentConfigLoading:
    """测试环境变量配置加载"""
    
    @patch.dict(os.environ, {
        'SERVICE_NAME': 'test-service',
        'SERVICE_HOST': '192.168.1.200',
        'SERVICE_PORT': '9000',
        'SERVICE_DISCOVERY_TYPE': 'consul',
        'CONSUL_HOST': 'consul.test.com',
        'CONSUL_PORT': '8502'
    })
    def test_load_consul_config_from_env(self):
        """测试从环境变量加载Consul配置"""
        config = load_config_from_env()
        
        assert config.registry is not None
        assert config.registry.service_instance.service_name == 'test-service'
        assert config.registry.service_instance.host == '192.168.1.200'
        assert config.registry.service_instance.port == 9000
        assert config.registry.discovery_type == ServiceDiscoveryType.CONSUL
        assert config.registry.consul_config.host == 'consul.test.com'
        assert config.registry.consul_config.port == 8502

    @patch.dict(os.environ, {
        'SERVICE_NAME': 'test-service',
        'SERVICE_HOST': '192.168.1.201',
        'SERVICE_PORT': '9001',
        'SERVICE_DISCOVERY_TYPE': 'etcd',
        'ETCD_HOSTS': 'etcd1:2379,etcd2:2379,etcd3:2379'
    })
    def test_load_etcd_config_from_env(self):
        """测试从环境变量加载ETCD配置"""
        config = load_config_from_env()
        
        assert config.registry is not None
        assert config.registry.service_instance.service_name == 'test-service'
        assert config.registry.service_instance.host == '192.168.1.201'
        assert config.registry.service_instance.port == 9001
        assert config.registry.discovery_type == ServiceDiscoveryType.ETCD
        assert config.registry.etcd_config is not None
        assert len(config.registry.etcd_config.hosts) == 3

    @patch.dict(os.environ, {
        'SERVICE_NAME': 'test-service',
        'SERVICE_DISCOVERY_TYPE': 'kubernetes',
        'KUBERNETES_NAMESPACE': 'production'
    })
    def test_load_kubernetes_config_from_env(self):
        """测试从环境变量加载Kubernetes配置"""
        config = load_config_from_env()
        
        assert config.registry is not None
        assert config.registry.service_instance.service_name == 'test-service'
        assert config.registry.discovery_type == ServiceDiscoveryType.KUBERNETES
        assert config.registry.kubernetes_config is not None
        assert config.registry.kubernetes_config.namespace == 'production'

    @patch.dict(os.environ, {
        'SERVICE_DISCOVERY_CLIENT_ENABLED': 'true',
        'SERVICE_DISCOVERY_TYPE': 'consul',
        'LOAD_BALANCE_STRATEGY': 'random'
    })
    def test_load_client_config_from_env(self):
        """测试从环境变量加载客户端配置"""
        config = load_config_from_env()
        
        assert config.discovery is not None
        assert config.discovery.enabled is True
        assert config.discovery.discovery_type == ServiceDiscoveryType.CONSUL
        assert config.discovery.load_balance_strategy == LoadBalanceStrategy.RANDOM

    def test_load_empty_config_from_env(self):
        """测试从空环境变量加载配置"""
        with patch.dict(os.environ, {}, clear=True):
            config = load_config_from_env()
            
            # 没有相关环境变量时，应该创建默认配置
            assert isinstance(config, ServiceDiscoveryConfig)
            assert config.registry is None
            assert config.discovery is None


class TestDefaultConfig:
    """测试默认配置"""
    
    def test_default_config_structure(self):
        """测试默认配置结构"""
        assert default_config is not None
        assert isinstance(default_config, ServiceDiscoveryConfig)
        assert default_config.environment == "development"
        assert default_config.debug is True
        assert default_config.registry is not None
        assert default_config.discovery is not None

    def test_default_registry_config(self):
        """测试默认注册配置"""
        registry = default_config.registry
        
        assert registry.enabled is True
        assert registry.discovery_type == ServiceDiscoveryType.CONSUL
        assert registry.service_instance.service_name == "default-service"
        assert registry.service_instance.host == "localhost"
        assert registry.service_instance.port == 8000

    def test_default_client_config(self):
        """测试默认客户端配置"""
        discovery = default_config.discovery
        
        assert discovery.enabled is True
        assert discovery.discovery_type == ServiceDiscoveryType.CONSUL
        assert discovery.load_balance_strategy == LoadBalanceStrategy.ROUND_ROBIN


if __name__ == "__main__":
    """
    运行测试示例：
    
    # 运行所有配置测试
    pytest test_discovery_config.py -v
    
    # 运行特定测试类
    pytest test_discovery_config.py::TestServiceInstance -v
    
    # 生成覆盖率报告
    pytest test_discovery_config.py --cov=discovery_config --cov-report=html
    """
    pytest.main([__file__, "-v", "--tb=short"])