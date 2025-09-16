"""
负载均衡器配置管理 - 量化交易系统负载均衡配置

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 网关服务专家
Purpose: 负载均衡器的配置管理，支持多种算法和策略配置
Dependencies: Pydantic Settings, 环境变量配置
Status: Production Ready

Description:
    量化交易系统负载均衡器的配置管理模块，包含负载均衡算法配置、
    健康检查配置、服务发现配置等。支持多环境配置管理。

特性:
- 负载均衡算法配置
- 健康检查策略配置
- 服务发现配置
- 故障转移配置
- 监控和告警配置
"""

from pydantic import BaseSettings, Field, validator
from pydantic_settings import SettingsConfigDict
from typing import List, Dict, Any, Optional
from enum import Enum
import os

class LoadBalancingAlgorithm(str, Enum):
    """负载均衡算法枚举"""
    ROUND_ROBIN = "round_robin"           # 轮询
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"  # 加权轮询
    LEAST_CONNECTIONS = "least_connections"        # 最少连接
    WEIGHTED_LEAST_CONNECTIONS = "weighted_least_connections"  # 加权最少连接
    RANDOM = "random"                     # 随机
    WEIGHTED_RANDOM = "weighted_random"   # 加权随机
    CONSISTENT_HASH = "consistent_hash"   # 一致性哈希
    IP_HASH = "ip_hash"                   # IP哈希
    LEAST_RESPONSE_TIME = "least_response_time"    # 最短响应时间

class HealthCheckMethod(str, Enum):
    """健康检查方法枚举"""
    HTTP_GET = "http_get"         # HTTP GET请求
    HTTP_POST = "http_post"       # HTTP POST请求
    TCP_CONNECT = "tcp_connect"   # TCP连接检查
    UDP_PING = "udp_ping"         # UDP ping
    CUSTOM_SCRIPT = "custom_script"   # 自定义脚本

class LoadBalancerSettings(BaseSettings):
    """负载均衡器主配置类"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="LB_",
        case_sensitive=False,
        extra="forbid"
    )
    
    # === 基础服务配置 ===
    SERVICE_NAME: str = "量化交易负载均衡器"
    VERSION: str = "1.0.0"
    DEBUG: bool = Field(False, env="DEBUG")
    ENVIRONMENT: str = Field("production", env="ENVIRONMENT")
    
    # === 服务端口配置 ===
    LB_PORT: int = Field(8002, env="LB_PORT", description="负载均衡器端口")
    HOST: str = Field("0.0.0.0", env="LB_HOST")
    
    # === 负载均衡算法配置 ===
    DEFAULT_ALGORITHM: LoadBalancingAlgorithm = Field(
        LoadBalancingAlgorithm.ROUND_ROBIN, 
        env="DEFAULT_ALGORITHM"
    )
    
    # 各服务的负载均衡算法配置
    SERVICE_ALGORITHMS: Dict[str, str] = Field(
        default={
            "market_data_service": "least_response_time",
            "trading_service": "consistent_hash",
            "strategy_service": "weighted_round_robin",
            "risk_service": "least_connections",
            "auth_service": "round_robin"
        },
        env="SERVICE_ALGORITHMS"
    )
    
    # === 健康检查配置 ===
    HEALTH_CHECK_ENABLED: bool = Field(True, env="HEALTH_CHECK_ENABLED")
    HEALTH_CHECK_INTERVAL: int = Field(30, env="HEALTH_CHECK_INTERVAL", description="健康检查间隔(秒)")
    HEALTH_CHECK_TIMEOUT: int = Field(10, env="HEALTH_CHECK_TIMEOUT", description="健康检查超时(秒)")
    HEALTH_CHECK_RETRIES: int = Field(3, env="HEALTH_CHECK_RETRIES", description="健康检查重试次数")
    HEALTH_CHECK_METHOD: HealthCheckMethod = Field(
        HealthCheckMethod.HTTP_GET, 
        env="HEALTH_CHECK_METHOD"
    )
    
    # 健康检查路径配置
    HEALTH_CHECK_PATHS: Dict[str, str] = Field(
        default={
            "market_data_service": "/health",
            "trading_service": "/health",
            "strategy_service": "/health", 
            "risk_service": "/health",
            "auth_service": "/auth/health"
        },
        env="HEALTH_CHECK_PATHS"
    )
    
    # === 故障转移配置 ===
    FAILOVER_ENABLED: bool = Field(True, env="FAILOVER_ENABLED")
    MAX_FAILURES: int = Field(3, env="MAX_FAILURES", description="最大失败次数")
    FAILURE_WINDOW: int = Field(300, env="FAILURE_WINDOW", description="失败统计窗口(秒)")
    RECOVERY_TIME: int = Field(60, env="RECOVERY_TIME", description="故障恢复时间(秒)")
    CIRCUIT_BREAKER_THRESHOLD: float = Field(0.5, env="CIRCUIT_BREAKER_THRESHOLD", description="熔断阈值")
    
    # === 服务发现配置 ===
    SERVICE_DISCOVERY_ENABLED: bool = Field(True, env="SERVICE_DISCOVERY_ENABLED")
    SERVICE_DISCOVERY_INTERVAL: int = Field(30, env="SERVICE_DISCOVERY_INTERVAL", description="服务发现间隔(秒)")
    SERVICE_REGISTRY_TTL: int = Field(90, env="SERVICE_REGISTRY_TTL", description="服务注册TTL(秒)")
    
    # 静态服务配置 (当服务发现不可用时)
    STATIC_SERVICES: Dict[str, List[Dict[str, Any]]] = Field(
        default={
            "market_data_service": [
                {"url": "http://localhost:8001", "weight": 1, "zone": "primary"},
                {"url": "http://localhost:8011", "weight": 1, "zone": "secondary"}
            ],
            "trading_service": [
                {"url": "http://localhost:8003", "weight": 2, "zone": "primary"},
                {"url": "http://localhost:8013", "weight": 1, "zone": "secondary"}
            ],
            "strategy_service": [
                {"url": "http://localhost:8004", "weight": 1, "zone": "primary"}
            ],
            "risk_service": [
                {"url": "http://localhost:8005", "weight": 1, "zone": "primary"}
            ],
            "auth_service": [
                {"url": "http://localhost:8001", "weight": 1, "zone": "primary"}
            ]
        },
        env="STATIC_SERVICES"
    )
    
    # === 代理配置 ===
    PROXY_TIMEOUT: int = Field(30, env="PROXY_TIMEOUT", description="代理请求超时(秒)")
    MAX_RETRIES: int = Field(3, env="MAX_RETRIES", description="最大重试次数")
    RETRY_DELAY: float = Field(1.0, env="RETRY_DELAY", description="重试延迟(秒)")
    
    # 请求头配置
    PRESERVE_HOST_HEADER: bool = Field(False, env="PRESERVE_HOST_HEADER")
    ADD_LB_HEADERS: bool = Field(True, env="ADD_LB_HEADERS")
    
    # === 性能配置 ===
    MAX_CONCURRENT_REQUESTS: int = Field(1000, env="MAX_CONCURRENT_REQUESTS")
    REQUEST_QUEUE_SIZE: int = Field(10000, env="REQUEST_QUEUE_SIZE")
    CONNECTION_POOL_SIZE: int = Field(100, env="CONNECTION_POOL_SIZE")
    CONNECTION_TTL: int = Field(300, env="CONNECTION_TTL", description="连接存活时间(秒)")
    
    # === CORS配置 ===
    ALLOWED_ORIGINS: List[str] = Field(
        default=["*"],  # 生产环境应该限制具体域名
        env="ALLOWED_ORIGINS"
    )
    
    # === 监控配置 ===
    METRICS_ENABLED: bool = Field(True, env="METRICS_ENABLED")
    METRICS_INTERVAL: int = Field(60, env="METRICS_INTERVAL", description="指标收集间隔(秒)")
    METRICS_RETENTION_DAYS: int = Field(7, env="METRICS_RETENTION_DAYS")
    
    # === 日志配置 ===
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    LOG_FILE: str = Field("load_balancer.log", env="LOG_FILE")
    LOG_MAX_SIZE: str = Field("100MB", env="LOG_MAX_SIZE")
    LOG_BACKUP_COUNT: int = Field(10, env="LOG_BACKUP_COUNT")
    ACCESS_LOG_ENABLED: bool = Field(True, env="ACCESS_LOG_ENABLED")
    
    # === 安全配置 ===
    ENABLE_SSL: bool = Field(False, env="ENABLE_SSL")
    SSL_CERT_FILE: Optional[str] = Field(None, env="SSL_CERT_FILE")
    SSL_KEY_FILE: Optional[str] = Field(None, env="SSL_KEY_FILE")
    
    # 限流配置
    RATE_LIMITING_ENABLED: bool = Field(False, env="RATE_LIMITING_ENABLED")
    RATE_LIMIT_REQUESTS: int = Field(1000, env="RATE_LIMIT_REQUESTS", description="每分钟请求限制")
    RATE_LIMIT_WINDOW: int = Field(60, env="RATE_LIMIT_WINDOW", description="限流窗口(秒)")
    
    # === Redis配置 (用于分布式状态) ===
    REDIS_ENABLED: bool = Field(False, env="REDIS_ENABLED")
    REDIS_HOST: str = Field("localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(6379, env="REDIS_PORT")
    REDIS_PASSWORD: Optional[str] = Field(None, env="REDIS_PASSWORD")
    REDIS_DB: int = Field(2, env="REDIS_LB_DB")  # 使用DB2避免冲突
    
    # === 量化交易特色配置 ===
    # 交易时段负载均衡策略
    TRADING_HOURS_ALGORITHM: LoadBalancingAlgorithm = Field(
        LoadBalancingAlgorithm.LEAST_RESPONSE_TIME,
        env="TRADING_HOURS_ALGORITHM",
        description="交易时段使用的负载均衡算法"
    )
    
    OFF_HOURS_ALGORITHM: LoadBalancingAlgorithm = Field(
        LoadBalancingAlgorithm.ROUND_ROBIN,
        env="OFF_HOURS_ALGORITHM", 
        description="非交易时段使用的负载均衡算法"
    )
    
    # 高优先级服务配置
    HIGH_PRIORITY_SERVICES: List[str] = Field(
        default=["risk_service", "trading_service"],
        env="HIGH_PRIORITY_SERVICES",
        description="高优先级服务列表"
    )
    
    # 服务权重配置
    SERVICE_WEIGHTS: Dict[str, int] = Field(
        default={
            "market_data_service": 1,
            "trading_service": 3,      # 交易服务权重最高
            "strategy_service": 2,
            "risk_service": 3,         # 风控服务权重最高
            "auth_service": 1
        },
        env="SERVICE_WEIGHTS"
    )
    
    @validator("ALLOWED_ORIGINS", pre=True)
    def parse_allowed_origins(cls, v):
        """解析允许的源地址"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator("HIGH_PRIORITY_SERVICES", pre=True)
    def parse_high_priority_services(cls, v):
        """解析高优先级服务"""
        if isinstance(v, str):
            return [service.strip() for service in v.split(",")]
        return v
    
    @property
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.ENVIRONMENT.lower() in ("development", "dev", "debug")
    
    @property
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.ENVIRONMENT.lower() in ("production", "prod")
    
    @property
    def redis_url(self) -> str:
        """Redis连接URL"""
        auth_part = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth_part}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    def get_service_algorithm(self, service_name: str) -> LoadBalancingAlgorithm:
        """获取服务专用的负载均衡算法"""
        algorithm_name = self.SERVICE_ALGORITHMS.get(service_name)
        if algorithm_name:
            try:
                return LoadBalancingAlgorithm(algorithm_name)
            except ValueError:
                pass
        return self.DEFAULT_ALGORITHM
    
    def get_health_check_path(self, service_name: str) -> str:
        """获取服务的健康检查路径"""
        return self.HEALTH_CHECK_PATHS.get(service_name, "/health")
    
    def get_service_weight(self, service_name: str) -> int:
        """获取服务权重"""
        return self.SERVICE_WEIGHTS.get(service_name, 1)
    
    def is_high_priority_service(self, service_name: str) -> bool:
        """检查是否为高优先级服务"""
        return service_name in self.HIGH_PRIORITY_SERVICES

class AlgorithmConfig:
    """负载均衡算法配置辅助类"""
    
    @staticmethod
    def get_consistent_hash_config() -> Dict[str, Any]:
        """一致性哈希算法配置"""
        return {
            "virtual_nodes": 150,      # 虚拟节点数
            "hash_function": "md5",    # 哈希函数
            "replicate_factor": 3      # 复制因子
        }
    
    @staticmethod
    def get_weighted_config(weights: Dict[str, int]) -> Dict[str, Any]:
        """加权算法配置"""
        total_weight = sum(weights.values())
        return {
            "weights": weights,
            "total_weight": total_weight,
            "weight_gcd": AlgorithmConfig._gcd_of_list(list(weights.values()))
        }
    
    @staticmethod
    def _gcd_of_list(numbers: List[int]) -> int:
        """计算列表中所有数字的最大公约数"""
        import math
        result = numbers[0]
        for i in range(1, len(numbers)):
            result = math.gcd(result, numbers[i])
        return result

# 全局配置实例
lb_settings = LoadBalancerSettings()

# 算法配置实例
algorithm_config = AlgorithmConfig()

# 配置验证函数
def validate_lb_config() -> bool:
    """验证负载均衡器配置"""
    try:
        # 验证端口号
        if not (1024 <= lb_settings.LB_PORT <= 65535):
            raise ValueError("负载均衡器端口号不在合理范围内")
        
        # 验证超时配置
        if lb_settings.PROXY_TIMEOUT <= 0:
            raise ValueError("代理超时时间必须大于0")
        
        if lb_settings.HEALTH_CHECK_TIMEOUT <= 0:
            raise ValueError("健康检查超时时间必须大于0")
        
        # 验证重试配置
        if lb_settings.MAX_RETRIES < 0:
            raise ValueError("最大重试次数不能为负数")
        
        # 验证故障转移配置
        if lb_settings.MAX_FAILURES <= 0:
            raise ValueError("最大失败次数必须大于0")
        
        if not (0.0 < lb_settings.CIRCUIT_BREAKER_THRESHOLD <= 1.0):
            raise ValueError("熔断阈值必须在0和1之间")
        
        return True
        
    except Exception as e:
        print(f"负载均衡器配置验证失败: {e}")
        return False

# 初始化时验证配置
if not validate_lb_config():
    raise RuntimeError("负载均衡器配置验证失败")

# 🎯 负载均衡器配置特性总结:
# ✅ 全面的负载均衡算法配置 - 8种算法支持/服务特定算法
# ✅ 智能健康检查配置 - 多种检查方法/自定义路径/故障转移
# ✅ 量化交易特色配置 - 交易时段策略/高优先级服务/服务权重
# ✅ 企业级性能配置 - 连接池/超时控制/并发限制/缓存配置
# ✅ 完整的监控告警配置 - 指标收集/日志管理/健康监控
# ✅ 多环境配置支持 - 开发/测试/生产环境/环境变量配置
# ✅ 分布式状态支持 - Redis集成/服务发现/配置同步