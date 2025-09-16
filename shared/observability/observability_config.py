#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
⚙️ 统一可观测性平台配置管理

此模块管理可观测性平台的所有配置，包括：
- 分布式追踪配置 (Jaeger)
- 日志聚合配置 (ELK)  
- 指标收集配置 (Prometheus)
- 智能告警配置 (AI Alert)
- 仪表板配置 (Dashboard)

Author: Claude-31 (Observability Expert)
Created: 2025-08-30
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
import os


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class TracingMode(Enum):
    """追踪模式枚举"""
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TESTING = "testing"


@dataclass
class TracingConfig:
    """分布式追踪配置"""
    enabled: bool = True
    jaeger_host: str = "localhost"
    jaeger_port: int = 14268
    jaeger_agent_host: str = "localhost"
    jaeger_agent_port: int = 6831
    service_name: str = "lianghua-trading"
    sampling_rate: float = 0.1  # 生产环境采样率
    mode: TracingMode = TracingMode.DEVELOPMENT
    tags: Dict[str, str] = field(default_factory=lambda: {
        "version": "1.0.0",
        "environment": "development"
    })
    
    # OpenTelemetry配置
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_exporter_jaeger_endpoint: str = "http://localhost:14250"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "enabled": self.enabled,
            "jaeger": {
                "host": self.jaeger_host,
                "port": self.jaeger_port,
                "agent_host": self.jaeger_agent_host,
                "agent_port": self.jaeger_agent_port
            },
            "service_name": self.service_name,
            "sampling_rate": self.sampling_rate,
            "mode": self.mode.value,
            "tags": self.tags,
            "opentelemetry": {
                "otlp_endpoint": self.otel_exporter_otlp_endpoint,
                "jaeger_endpoint": self.otel_exporter_jaeger_endpoint
            }
        }


@dataclass
class LoggingConfig:
    """日志聚合配置"""
    enabled: bool = True
    
    # Elasticsearch配置
    elasticsearch_host: str = "localhost"
    elasticsearch_port: int = 9200
    elasticsearch_index: str = "lianghua-logs"
    elasticsearch_username: Optional[str] = None
    elasticsearch_password: Optional[str] = None
    
    # Logstash配置
    logstash_host: str = "localhost"
    logstash_port: int = 5044
    
    # Kibana配置
    kibana_host: str = "localhost"
    kibana_port: int = 5601
    
    # 日志配置
    log_level: LogLevel = LogLevel.INFO
    log_format: str = "json"  # json, text
    log_rotation_size: str = "100MB"
    log_retention_days: int = 30
    
    # 结构化日志字段
    additional_fields: Dict[str, str] = field(default_factory=lambda: {
        "service": "lianghua-trading",
        "version": "1.0.0",
        "environment": "development"
    })
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "enabled": self.enabled,
            "elasticsearch": {
                "host": self.elasticsearch_host,
                "port": self.elasticsearch_port,
                "index": self.elasticsearch_index,
                "username": self.elasticsearch_username,
                "password": self.elasticsearch_password
            },
            "logstash": {
                "host": self.logstash_host,
                "port": self.logstash_port
            },
            "kibana": {
                "host": self.kibana_host,
                "port": self.kibana_port
            },
            "logging": {
                "level": self.log_level.value,
                "format": self.log_format,
                "rotation_size": self.log_rotation_size,
                "retention_days": self.log_retention_days,
                "additional_fields": self.additional_fields
            }
        }


@dataclass
class MetricsConfig:
    """指标收集配置"""
    enabled: bool = True
    
    # Prometheus配置
    prometheus_host: str = "localhost"
    prometheus_port: int = 9090
    prometheus_pushgateway_host: str = "localhost"
    prometheus_pushgateway_port: int = 9091
    
    # 指标配置
    metrics_port: int = 8000  # 指标暴露端口
    metrics_path: str = "/metrics"
    collection_interval: int = 15  # 秒
    
    # 自定义指标前缀
    metrics_prefix: str = "lianghua_trading"
    
    # 指标保留时间
    retention_period: str = "15d"
    
    # 五层架构指标配置
    layer_metrics: Dict[str, List[str]] = field(default_factory=lambda: {
        "ui_layer": [
            "http_requests_total",
            "http_request_duration_seconds",
            "active_users_total"
        ],
        "gateway_layer": [
            "api_requests_total", 
            "api_request_duration_seconds",
            "rate_limit_exceeded_total"
        ],
        "service_layer": [
            "business_operations_total",
            "business_operation_duration_seconds",
            "circuit_breaker_state"
        ],
        "adapter_layer": [
            "external_api_calls_total",
            "external_api_call_duration_seconds",
            "adapter_errors_total"
        ],
        "storage_layer": [
            "storage_operations_total",
            "storage_operation_duration_seconds",
            "storage_connection_pool_size"
        ]
    })
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "enabled": self.enabled,
            "prometheus": {
                "host": self.prometheus_host,
                "port": self.prometheus_port,
                "pushgateway_host": self.prometheus_pushgateway_host,
                "pushgateway_port": self.prometheus_pushgateway_port
            },
            "metrics": {
                "port": self.metrics_port,
                "path": self.metrics_path,
                "collection_interval": self.collection_interval,
                "prefix": self.metrics_prefix,
                "retention_period": self.retention_period
            },
            "layer_metrics": self.layer_metrics
        }


@dataclass
class AlertingConfig:
    """智能告警配置"""
    enabled: bool = True
    
    # AI告警配置
    ai_enabled: bool = True
    ai_model: str = "anomaly_detection"
    ai_sensitivity: float = 0.8  # 异常检测灵敏度
    ai_learning_enabled: bool = True
    
    # 告警渠道配置
    channels: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {
        "email": {
            "enabled": True,
            "smtp_host": "smtp.qq.com",
            "smtp_port": 587,
            "username": "",  # 从环境变量读取
            "password": "",  # 从环境变量读取
            "recipients": ["admin@lianghua.com"]
        },
        "webhook": {
            "enabled": True,
            "url": "http://localhost:8080/alerts",
            "timeout": 30
        },
        "slack": {
            "enabled": False,
            "webhook_url": "",
            "channel": "#alerts"
        }
    })
    
    # 告警规则配置
    alert_rules: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {
        "high_cpu": {
            "metric": "cpu_usage_percent",
            "threshold": 80.0,
            "duration": "5m",
            "severity": "warning"
        },
        "high_memory": {
            "metric": "memory_usage_percent",
            "threshold": 85.0,
            "duration": "3m",
            "severity": "warning"
        },
        "storage_error": {
            "metric": "storage_errors_rate",
            "threshold": 0.01,
            "duration": "1m",
            "severity": "critical"
        },
        "api_latency": {
            "metric": "api_response_time_p99",
            "threshold": 1.0,
            "duration": "2m",
            "severity": "warning"
        }
    })
    
    # 告警抑制配置
    suppression: Dict[str, Any] = field(default_factory=lambda: {
        "enabled": True,
        "max_alerts_per_minute": 10,
        "similar_alert_suppression_window": "5m",
        "maintenance_mode_enabled": False
    })
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "enabled": self.enabled,
            "ai": {
                "enabled": self.ai_enabled,
                "model": self.ai_model,
                "sensitivity": self.ai_sensitivity,
                "learning_enabled": self.ai_learning_enabled
            },
            "channels": self.channels,
            "alert_rules": self.alert_rules,
            "suppression": self.suppression
        }


@dataclass
class DashboardConfig:
    """统一仪表板配置"""
    enabled: bool = True
    
    # Web界面配置
    web_host: str = "localhost"
    web_port: int = 3000
    web_path: str = "/dashboard"
    
    # Grafana集成
    grafana_enabled: bool = True
    grafana_host: str = "localhost"
    grafana_port: int = 3001
    grafana_admin_user: str = "admin"
    grafana_admin_password: str = "admin"
    
    # 仪表板配置
    refresh_interval: int = 30  # 秒
    data_retention: str = "7d"
    
    # 五层架构仪表板
    layer_dashboards: Dict[str, Dict[str, Any]] = field(default_factory=lambda: {
        "overview": {
            "title": "系统总览",
            "panels": ["system_health", "request_rate", "error_rate", "latency"]
        },
        "ui_layer": {
            "title": "用户界面层",
            "panels": ["user_sessions", "page_views", "ui_errors", "response_times"]
        },
        "gateway_layer": {
            "title": "API网关层", 
            "panels": ["api_calls", "rate_limiting", "auth_requests", "proxy_latency"]
        },
        "service_layer": {
            "title": "业务服务层",
            "panels": ["business_metrics", "service_health", "circuit_breaker", "cache_hit_rate"]
        },
        "adapter_layer": {
            "title": "适配器层",
            "panels": ["external_apis", "adapter_errors", "connection_pools", "timeout_rates"]
        },
        "storage_layer": {
            "title": "存储层",
            "panels": ["storage_metrics", "query_performance", "connection_status", "disk_usage"]
        }
    })
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "enabled": self.enabled,
            "web": {
                "host": self.web_host,
                "port": self.web_port,
                "path": self.web_path
            },
            "grafana": {
                "enabled": self.grafana_enabled,
                "host": self.grafana_host,
                "port": self.grafana_port,
                "admin_user": self.grafana_admin_user,
                "admin_password": self.grafana_admin_password
            },
            "dashboard": {
                "refresh_interval": self.refresh_interval,
                "data_retention": self.data_retention
            },
            "layer_dashboards": self.layer_dashboards
        }


@dataclass
class ObservabilityConfig:
    """统一可观测性平台配置"""
    
    # 基础配置
    environment: str = "development"  # development, staging, production
    debug: bool = True
    
    # 组件配置
    tracing_config: TracingConfig = field(default_factory=TracingConfig)
    logging_config: LoggingConfig = field(default_factory=LoggingConfig)
    metrics_config: MetricsConfig = field(default_factory=MetricsConfig)
    alerting_config: AlertingConfig = field(default_factory=AlertingConfig)
    dashboard_config: DashboardConfig = field(default_factory=DashboardConfig)
    
    def __post_init__(self):
        """初始化后处理"""
        # 根据环境调整配置
        if self.environment == "production":
            self._configure_for_production()
        elif self.environment == "testing":
            self._configure_for_testing()
    
    def _configure_for_production(self):
        """生产环境配置"""
        self.debug = False
        self.tracing_config.sampling_rate = 0.01  # 降低采样率
        self.tracing_config.mode = TracingMode.PRODUCTION
        self.logging_config.log_level = LogLevel.WARNING
        self.alerting_config.ai_sensitivity = 0.9  # 提高灵敏度
        
    def _configure_for_testing(self):
        """测试环境配置"""
        self.debug = True
        self.tracing_config.sampling_rate = 1.0  # 全采样
        self.tracing_config.mode = TracingMode.TESTING
        self.logging_config.log_level = LogLevel.DEBUG
        self.alerting_config.enabled = False  # 测试时禁用告警
    
    @classmethod
    def from_env(cls) -> 'ObservabilityConfig':
        """从环境变量创建配置"""
        config = cls()
        
        # 基础配置
        config.environment = os.getenv("OBSERVABILITY_ENV", "development")
        config.debug = os.getenv("OBSERVABILITY_DEBUG", "true").lower() == "true"
        
        # 追踪配置
        config.tracing_config.jaeger_host = os.getenv("JAEGER_HOST", "localhost")
        config.tracing_config.jaeger_port = int(os.getenv("JAEGER_PORT", "14268"))
        config.tracing_config.sampling_rate = float(os.getenv("JAEGER_SAMPLING_RATE", "0.1"))
        
        # 日志配置
        config.logging_config.elasticsearch_host = os.getenv("ELASTICSEARCH_HOST", "localhost")
        config.logging_config.elasticsearch_port = int(os.getenv("ELASTICSEARCH_PORT", "9200"))
        config.logging_config.elasticsearch_username = os.getenv("ELASTICSEARCH_USERNAME")
        config.logging_config.elasticsearch_password = os.getenv("ELASTICSEARCH_PASSWORD")
        
        # 指标配置
        config.metrics_config.prometheus_host = os.getenv("PROMETHEUS_HOST", "localhost")
        config.metrics_config.prometheus_port = int(os.getenv("PROMETHEUS_PORT", "9090"))
        
        # 告警配置
        if config.alerting_config.channels.get("email"):
            config.alerting_config.channels["email"]["username"] = os.getenv("ALERT_EMAIL_USERNAME", "")
            config.alerting_config.channels["email"]["password"] = os.getenv("ALERT_EMAIL_PASSWORD", "")
        
        return config
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "environment": self.environment,
            "debug": self.debug,
            "tracing": self.tracing_config.to_dict(),
            "logging": self.logging_config.to_dict(),
            "metrics": self.metrics_config.to_dict(),
            "alerting": self.alerting_config.to_dict(),
            "dashboard": self.dashboard_config.to_dict()
        }
    
    def save_to_file(self, file_path: str) -> None:
        """保存配置到文件"""
        import json
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
    
    @classmethod
    def load_from_file(cls, file_path: str) -> 'ObservabilityConfig':
        """从文件加载配置"""
        import json
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 这里可以添加更复杂的反序列化逻辑
        config = cls()
        config.environment = data.get("environment", "development")
        config.debug = data.get("debug", True)
        
        return config


# 默认配置实例
default_config = ObservabilityConfig()

# 从环境变量加载的配置实例
env_config = ObservabilityConfig.from_env()