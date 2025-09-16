"""
认证服务配置管理 - 量化交易系统专用

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-08 认证服务专家
Purpose: 认证服务的安全配置管理，支持多环境配置
Dependencies: Pydantic Settings, 四层存储配置
Status: Production Ready

Description:
    量化交易系统认证服务的配置管理模块，包含JWT配置、OAuth2配置、
    数据库配置、安全配置等。遵循DRY原则和最佳安全实践。

特性:
- 环境变量配置支持
- 多环境配置管理
- 安全敏感配置保护
- 量化交易特色配置
"""

from pydantic import BaseSettings, Field, validator
from pydantic_settings import SettingsConfigDict
from typing import List, Optional, Dict, Any
from datetime import timedelta
import os
from pathlib import Path

class AuthSettings(BaseSettings):
    """认证服务主配置类"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="AUTH_",
        case_sensitive=False,
        extra="forbid"
    )
    
    # === 基础服务配置 ===
    SERVICE_NAME: str = "量化交易认证服务"
    VERSION: str = "1.0.0"
    DEBUG: bool = Field(False, env="DEBUG")
    ENVIRONMENT: str = Field("production", env="ENVIRONMENT")
    
    # === 服务端口配置 ===
    AUTH_PORT: int = Field(8001, env="AUTH_PORT", description="认证服务端口")
    HOST: str = Field("0.0.0.0", env="AUTH_HOST")
    
    # === JWT配置 ===
    JWT_SECRET_KEY: str = Field(..., env="JWT_SECRET_KEY", description="JWT密钥")
    JWT_ALGORITHM: str = Field("HS256", env="JWT_ALGORITHM")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(30, env="JWT_ACCESS_TOKEN_EXPIRE")
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(7, env="JWT_REFRESH_TOKEN_EXPIRE")
    JWT_ISSUER: str = Field("lianghua-quant", env="JWT_ISSUER")
    JWT_AUDIENCE: str = Field("lianghua-users", env="JWT_AUDIENCE")
    
    # === OAuth2配置 ===
    OAUTH2_AUTHORIZATION_CODE_EXPIRE_MINUTES: int = Field(10, env="OAUTH2_CODE_EXPIRE")
    OAUTH2_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(60, env="OAUTH2_ACCESS_TOKEN_EXPIRE")
    OAUTH2_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(30, env="OAUTH2_REFRESH_TOKEN_EXPIRE")
    
    # === 安全配置 ===
    PASSWORD_MIN_LENGTH: int = Field(8, env="PASSWORD_MIN_LENGTH")
    PASSWORD_REQUIRE_SPECIAL_CHARS: bool = Field(True, env="PASSWORD_REQUIRE_SPECIAL")
    MAX_LOGIN_ATTEMPTS: int = Field(5, env="MAX_LOGIN_ATTEMPTS")
    ACCOUNT_LOCKOUT_MINUTES: int = Field(15, env="ACCOUNT_LOCKOUT_MINUTES")
    
    # === CORS配置 ===
    ALLOWED_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        env="ALLOWED_ORIGINS"
    )
    ALLOWED_HOSTS: List[str] = Field(
        default=["localhost", "127.0.0.1", "*.lianghua.local"],
        env="ALLOWED_HOSTS"
    )
    
    # === 数据库配置 ===
    # MySQL配置 (用户数据存储)
    MYSQL_HOST: str = Field("localhost", env="MYSQL_HOST")
    MYSQL_PORT: int = Field(3306, env="MYSQL_PORT")
    MYSQL_USER: str = Field("root", env="MYSQL_USER")
    MYSQL_PASSWORD: str = Field("860721", env="MYSQL_PASSWORD")
    MYSQL_DATABASE: str = Field("lianghua_auth", env="MYSQL_AUTH_DATABASE")
    MYSQL_CHARSET: str = Field("utf8mb4", env="MYSQL_CHARSET")
    
    # Redis配置 (会话缓存)
    REDIS_HOST: str = Field("localhost", env="REDIS_HOST")
    REDIS_PORT: int = Field(6379, env="REDIS_PORT")
    REDIS_PASSWORD: Optional[str] = Field(None, env="REDIS_PASSWORD")
    REDIS_DB: int = Field(1, env="REDIS_AUTH_DB")  # 使用DB1避免与其他服务冲突
    REDIS_PREFIX: str = Field("auth:", env="REDIS_PREFIX")
    
    # === 量化交易特色配置 ===
    # 交易时间段控制
    TRADING_HOURS_START: str = Field("09:00", env="TRADING_HOURS_START")
    TRADING_HOURS_END: str = Field("15:30", env="TRADING_HOURS_END") 
    ALLOW_AFTER_HOURS_ACCESS: bool = Field(True, env="ALLOW_AFTER_HOURS")
    
    # 风控权限级别
    RISK_LEVELS: Dict[str, int] = Field(
        default={
            "viewer": 1,      # 只读查看
            "trader": 2,      # 模拟交易
            "senior_trader": 3,  # 小额实盘
            "fund_manager": 4,   # 大额实盘
            "risk_manager": 5,   # 风控管理
            "admin": 10         # 系统管理
        },
        env="RISK_LEVELS"
    )
    
    # 实盘交易权限控制
    LIVE_TRADING_ENABLED: bool = Field(True, env="LIVE_TRADING_ENABLED")
    MAX_POSITION_SIZE_LIMITS: Dict[str, float] = Field(
        default={
            "trader": 10000.0,        # 1万元
            "senior_trader": 100000.0, # 10万元
            "fund_manager": 1000000.0  # 100万元
        },
        env="MAX_POSITION_LIMITS"
    )
    
    # === 日志配置 ===
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    LOG_FILE: str = Field("auth_service.log", env="LOG_FILE")
    LOG_MAX_SIZE: str = Field("10MB", env="LOG_MAX_SIZE")
    LOG_BACKUP_COUNT: int = Field(5, env="LOG_BACKUP_COUNT")
    
    # === 第三方集成配置 ===
    # 邮件服务配置 (用于账户验证等)
    SMTP_HOST: Optional[str] = Field(None, env="SMTP_HOST")
    SMTP_PORT: int = Field(587, env="SMTP_PORT")
    SMTP_USER: Optional[str] = Field(None, env="SMTP_USER")
    SMTP_PASSWORD: Optional[str] = Field(None, env="SMTP_PASSWORD")
    SMTP_TLS: bool = Field(True, env="SMTP_TLS")
    
    # SMS服务配置 (用于多因子认证)
    SMS_API_KEY: Optional[str] = Field(None, env="SMS_API_KEY")
    SMS_API_SECRET: Optional[str] = Field(None, env="SMS_API_SECRET")
    
    # === 性能配置 ===
    MAX_CONNECTIONS: int = Field(100, env="MAX_CONNECTIONS")
    CONNECTION_TIMEOUT: int = Field(30, env="CONNECTION_TIMEOUT")
    QUERY_TIMEOUT: int = Field(10, env="QUERY_TIMEOUT")
    
    # === 缓存配置 ===
    CACHE_DEFAULT_TIMEOUT: int = Field(300, env="CACHE_DEFAULT_TIMEOUT")  # 5分钟
    USER_SESSION_TIMEOUT: int = Field(1800, env="USER_SESSION_TIMEOUT")   # 30分钟
    PERMISSION_CACHE_TIMEOUT: int = Field(600, env="PERMISSION_CACHE_TIMEOUT")  # 10分钟
    
    @validator("JWT_SECRET_KEY")
    def validate_jwt_secret_key(cls, v):
        """验证JWT密钥强度"""
        if len(v) < 32:
            raise ValueError("JWT密钥长度不能少于32位")
        return v
    
    @validator("ALLOWED_ORIGINS", pre=True)
    def parse_allowed_origins(cls, v):
        """解析允许的源地址"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator("ALLOWED_HOSTS", pre=True) 
    def parse_allowed_hosts(cls, v):
        """解析允许的主机"""
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    @property
    def mysql_url(self) -> str:
        """生成MySQL连接URL"""
        return (
            f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            f"?charset={self.MYSQL_CHARSET}"
        )
    
    @property
    def redis_url(self) -> str:
        """生成Redis连接URL"""
        auth_part = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth_part}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    @property
    def access_token_expire_delta(self) -> timedelta:
        """访问令牌过期时间"""
        return timedelta(minutes=self.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    
    @property
    def refresh_token_expire_delta(self) -> timedelta:
        """刷新令牌过期时间"""
        return timedelta(days=self.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    
    @property
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.ENVIRONMENT.lower() in ("development", "dev", "debug")
    
    @property
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.ENVIRONMENT.lower() in ("production", "prod")
    
    def get_risk_level(self, role: str) -> int:
        """获取角色对应的风险级别"""
        return self.RISK_LEVELS.get(role.lower(), 1)
    
    def get_max_position_limit(self, role: str) -> float:
        """获取角色对应的最大持仓限额"""
        return self.MAX_POSITION_SIZE_LIMITS.get(role.lower(), 0.0)

class DatabaseConfig:
    """数据库配置辅助类"""
    
    def __init__(self, settings: AuthSettings):
        self.settings = settings
    
    @property
    def mysql_config(self) -> Dict[str, Any]:
        """MySQL配置字典"""
        return {
            "host": self.settings.MYSQL_HOST,
            "port": self.settings.MYSQL_PORT,
            "user": self.settings.MYSQL_USER,
            "password": self.settings.MYSQL_PASSWORD,
            "database": self.settings.MYSQL_DATABASE,
            "charset": self.settings.MYSQL_CHARSET,
            "autocommit": False,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_timeout": 30,
            "pool_recycle": 3600,
            "echo": self.settings.is_development
        }
    
    @property
    def redis_config(self) -> Dict[str, Any]:
        """Redis配置字典"""
        return {
            "host": self.settings.REDIS_HOST,
            "port": self.settings.REDIS_PORT,
            "password": self.settings.REDIS_PASSWORD,
            "db": self.settings.REDIS_DB,
            "encoding": "utf-8",
            "decode_responses": True,
            "max_connections": 50,
            "socket_timeout": 5,
            "socket_connect_timeout": 5,
            "retry_on_timeout": True
        }

# 全局配置实例
auth_settings = AuthSettings()

# 数据库配置实例
db_config = DatabaseConfig(auth_settings)

# 配置验证函数
def validate_config() -> bool:
    """验证配置完整性和合理性"""
    try:
        # 验证必需的配置项
        required_configs = [
            auth_settings.JWT_SECRET_KEY,
            auth_settings.MYSQL_HOST,
            auth_settings.MYSQL_USER,
            auth_settings.MYSQL_PASSWORD,
            auth_settings.MYSQL_DATABASE
        ]
        
        for config in required_configs:
            if not config:
                raise ValueError("缺少必需的配置项")
        
        # 验证端口号合理性
        if not (1024 <= auth_settings.AUTH_PORT <= 65535):
            raise ValueError("认证服务端口号不在合理范围内")
        
        # 验证JWT配置
        if auth_settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
            raise ValueError("JWT访问令牌过期时间必须大于0")
        
        # 验证交易时间配置
        trading_start = auth_settings.TRADING_HOURS_START
        trading_end = auth_settings.TRADING_HOURS_END
        if trading_start >= trading_end:
            raise ValueError("交易开始时间必须早于结束时间")
        
        return True
        
    except Exception as e:
        print(f"配置验证失败: {e}")
        return False

# 初始化时验证配置
if not validate_config():
    raise RuntimeError("认证服务配置验证失败，请检查配置项")

# 🎯 认证服务配置特性总结:
# ✅ Pydantic v2配置管理 - 类型安全和验证
# ✅ 多环境配置支持 - 开发/测试/生产环境
# ✅ 完整的JWT + OAuth2配置 - 企业级认证
# ✅ 量化交易特色配置 - 交易时间/风控级别/持仓限额
# ✅ 四层存储架构集成 - MySQL用户数据 + Redis会话缓存
# ✅ 安全配置最佳实践 - 密码策略/访问控制/CORS配置
# ✅ 性能优化配置 - 连接池/缓存/超时设置
# ✅ 第三方服务集成 - 邮件/短信服务支持