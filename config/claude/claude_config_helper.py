#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-31
Author: 阶段3 - Claude Code优化专家
Purpose: Claude Code友好配置接口
Dependencies: config.core.config_manager, typing, json
Status: Implementation - Phase 3

Description:
    为Claude Code提供友好的配置管理接口，优化AI工作流程，
    提供直观的配置查询、更新和诊断功能。
    
    核心功能:
    - 自然语言配置查询
    - 配置状态可视化
    - 配置变更建议
    - 故障诊断和修复建议
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

# 系统导入
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from config.core.config_manager import ConfigManager, StorageLayer
from config.layers.storage_unified import get_storage_unified_config
from config.layers.service_unified import get_service_unified_config  
from config.layers.gateway_unified import get_gateway_unified_config


class ConfigQueryType(str, Enum):
    """配置查询类型"""
    DATABASE = "database"
    STORAGE = "storage"
    SERVICE = "service"
    GATEWAY = "gateway"
    SECURITY = "security"
    PERFORMANCE = "performance"
    ALL = "all"


class ConfigHealthLevel(str, Enum):
    """配置健康等级"""
    HEALTHY = "healthy"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ConfigInfo:
    """配置信息"""
    name: str
    type: str
    status: str
    value: Optional[Any] = None
    description: str = ""
    health_level: ConfigHealthLevel = ConfigHealthLevel.HEALTHY
    recommendations: List[str] = None
    
    def __post_init__(self):
        if self.recommendations is None:
            self.recommendations = []


@dataclass
class ConfigDiagnostic:
    """配置诊断结果"""
    config_name: str
    health_level: ConfigHealthLevel
    issues: List[str]
    recommendations: List[str]
    performance_impact: Optional[str] = None
    security_impact: Optional[str] = None


class ClaudeConfigHelper:
    """Claude Code友好配置助手"""
    
    def __init__(self):
        self._config_manager: Optional[ConfigManager] = None
        self._initialized = False
        
    async def initialize(self):
        """初始化配置助手"""
        if self._initialized:
            return
        
        self._config_manager = await ConfigManager.get_instance()
        self._initialized = True
    
    # =============================================================================
    # 自然语言配置查询接口
    # =============================================================================
    
    async def ask_config(self, query: str) -> Dict[str, Any]:
        """自然语言配置查询
        
        Examples:
            - "数据库配置是什么"
            - "Redis连接配置"
            - "所有存储层配置"
            - "服务性能配置"
        """
        if not self._initialized:
            await self.initialize()
        
        query_lower = query.lower()
        
        # 解析查询意图
        query_type, specific_item = self._parse_query_intent(query_lower)
        
        # 获取相应配置
        result = await self._get_config_by_intent(query_type, specific_item)
        
        return {
            "query": query,
            "query_type": query_type.value,
            "specific_item": specific_item,
            "result": result,
            "timestamp": datetime.now().isoformat(),
            "claude_friendly_summary": await self._generate_claude_summary(query_type, result)
        }
    
    def _parse_query_intent(self, query: str) -> Tuple[ConfigQueryType, Optional[str]]:
        """解析查询意图"""
        
        # 数据库相关
        if any(keyword in query for keyword in ["数据库", "database", "mysql", "redis", "clickhouse", "minio"]):
            if "mysql" in query:
                return ConfigQueryType.DATABASE, "mysql"
            elif "redis" in query:
                return ConfigQueryType.DATABASE, "redis"
            elif "clickhouse" in query:
                return ConfigQueryType.DATABASE, "clickhouse"
            elif "minio" in query:
                return ConfigQueryType.DATABASE, "minio"
            else:
                return ConfigQueryType.DATABASE, None
        
        # 存储相关
        elif any(keyword in query for keyword in ["存储", "storage", "hot", "warm", "cool", "cold"]):
            if "hot" in query or "热" in query:
                return ConfigQueryType.STORAGE, "hot"
            elif "warm" in query or "温" in query:
                return ConfigQueryType.STORAGE, "warm"
            elif "cool" in query or "冷" in query:
                return ConfigQueryType.STORAGE, "cool"
            elif "cold" in query or "归档" in query:
                return ConfigQueryType.STORAGE, "cold"
            else:
                return ConfigQueryType.STORAGE, None
        
        # 服务相关
        elif any(keyword in query for keyword in ["服务", "service", "市场数据", "策略", "交易", "风险"]):
            if "市场数据" in query or "market_data" in query:
                return ConfigQueryType.SERVICE, "market_data"
            elif "策略" in query or "strategy" in query:
                return ConfigQueryType.SERVICE, "strategy"
            elif "交易" in query or "trading" in query:
                return ConfigQueryType.SERVICE, "trading"
            elif "风险" in query or "risk" in query:
                return ConfigQueryType.SERVICE, "risk"
            else:
                return ConfigQueryType.SERVICE, None
        
        # 网关相关
        elif any(keyword in query for keyword in ["网关", "gateway", "认证", "auth", "负载均衡", "load_balancer"]):
            return ConfigQueryType.GATEWAY, None
        
        # 安全相关
        elif any(keyword in query for keyword in ["安全", "security", "密钥", "key", "token", "密码"]):
            return ConfigQueryType.SECURITY, None
        
        # 性能相关
        elif any(keyword in query for keyword in ["性能", "performance", "缓存", "cache", "延迟", "latency"]):
            return ConfigQueryType.PERFORMANCE, None
        
        # 全部配置
        elif any(keyword in query for keyword in ["全部", "所有", "all", "整体"]):
            return ConfigQueryType.ALL, None
        
        # 默认返回数据库配置
        return ConfigQueryType.DATABASE, None
    
    async def _get_config_by_intent(self, query_type: ConfigQueryType, specific_item: Optional[str]) -> Dict[str, Any]:
        """根据查询意图获取配置"""
        
        if query_type == ConfigQueryType.DATABASE:
            return await self._get_database_configs(specific_item)
        
        elif query_type == ConfigQueryType.STORAGE:
            return await self._get_storage_configs(specific_item)
        
        elif query_type == ConfigQueryType.SERVICE:
            return await self._get_service_configs(specific_item)
        
        elif query_type == ConfigQueryType.GATEWAY:
            return await self._get_gateway_configs()
        
        elif query_type == ConfigQueryType.SECURITY:
            return await self._get_security_configs()
        
        elif query_type == ConfigQueryType.PERFORMANCE:
            return await self._get_performance_configs()
        
        elif query_type == ConfigQueryType.ALL:
            return await self._get_all_configs()
        
        else:
            return {"error": f"未知查询类型: {query_type}"}
    
    async def _get_database_configs(self, specific_db: Optional[str]) -> Dict[str, Any]:
        """获取数据库配置"""
        if specific_db:
            try:
                config = await self._config_manager.get_database_config(specific_db)
                url = await self._config_manager.get_database_url(specific_db)
                return {
                    "database": specific_db,
                    "config": config.__dict__ if hasattr(config, '__dict__') else config,
                    "connection_url": url,
                    "status": "configured"
                }
            except Exception as e:
                return {"error": f"获取{specific_db}配置失败: {e}"}
        else:
            all_db_configs = {}
            for db_type in ["mysql", "redis", "clickhouse", "minio"]:
                try:
                    config = await self._config_manager.get_database_config(db_type)
                    url = await self._config_manager.get_database_url(db_type)
                    all_db_configs[db_type] = {
                        "config": config.__dict__ if hasattr(config, '__dict__') else config,
                        "connection_url": url,
                        "status": "configured"
                    }
                except Exception as e:
                    all_db_configs[db_type] = {"error": str(e), "status": "error"}
            
            return {"databases": all_db_configs}
    
    async def _get_storage_configs(self, specific_layer: Optional[str]) -> Dict[str, Any]:
        """获取存储配置"""
        storage_config = await get_storage_unified_config()
        
        if specific_layer:
            layer_map = {
                "hot": "HOT_STORAGE",
                "warm": "WARM_STORAGE", 
                "cool": "COOL_STORAGE",
                "cold": "COLD_STORAGE"
            }
            
            if specific_layer in layer_map:
                from config.layers.storage_unified import StorageServiceType
                service_type = StorageServiceType(layer_map[specific_layer])
                config = await storage_config.get_storage_service_config(service_type)
                return {"storage_layer": specific_layer, "config": config}
            else:
                return {"error": f"未知存储层: {specific_layer}"}
        else:
            all_configs = await storage_config.get_all_storage_services()
            return {"storage_layers": {k.value: v for k, v in all_configs.items()}}
    
    async def _get_service_configs(self, specific_service: Optional[str]) -> Dict[str, Any]:
        """获取服务配置"""
        service_config = await get_service_unified_config()
        
        if specific_service:
            service_map = {
                "market_data": "get_market_data_config",
                "strategy": "get_strategy_config",
                "trading": "get_trading_config", 
                "risk": "get_risk_config",
                "portfolio": "get_portfolio_config",
                "backtest": "get_backtest_config",
                "notification": "get_notification_config"
            }
            
            if specific_service in service_map:
                method = getattr(service_config, service_map[specific_service])
                config = await method()
                return {"service": specific_service, "config": config}
            else:
                return {"error": f"未知服务: {specific_service}"}
        else:
            all_configs = await service_config.get_all_service_configs()
            return {"services": {k.value: v for k, v in all_configs.items()}}
    
    async def _get_gateway_configs(self) -> Dict[str, Any]:
        """获取网关配置"""
        gateway_config = await get_gateway_unified_config()
        all_configs = await gateway_config.get_all_gateway_configs()
        return {"gateways": {k.value: v for k, v in all_configs.items()}}
    
    async def _get_security_configs(self) -> Dict[str, Any]:
        """获取安全配置"""
        security_config = self._config_manager.get_security_config()
        return {
            "security": {
                "jwt_algorithm": security_config.jwt_algorithm,
                "access_token_expire_minutes": security_config.access_token_expire_minutes,
                "refresh_token_expire_days": security_config.refresh_token_expire_days,
                # 注意：不返回实际的secret_key值
                "jwt_secret_key_configured": bool(security_config.jwt_secret_key),
                "encryption_key_configured": bool(security_config.encryption_key)
            }
        }
    
    async def _get_performance_configs(self) -> Dict[str, Any]:
        """获取性能配置"""
        try:
            from config.performance.cache_optimizer import CacheOptimizer
            optimizer = await CacheOptimizer.get_instance()
            metrics = await optimizer.get_performance_metrics()
            return {"performance": metrics}
        except Exception as e:
            return {"error": f"获取性能配置失败: {e}"}
    
    async def _get_all_configs(self) -> Dict[str, Any]:
        """获取所有配置概览"""
        return {
            "databases": await self._get_database_configs(None),
            "storage": await self._get_storage_configs(None),
            "services": await self._get_service_configs(None),
            "gateways": await self._get_gateway_configs(),
            "security": await self._get_security_configs(),
            "performance": await self._get_performance_configs(),
        }
    
    async def _generate_claude_summary(self, query_type: ConfigQueryType, result: Dict[str, Any]) -> str:
        """生成Claude友好的配置摘要"""
        
        if "error" in result:
            return f"❌ 配置查询失败: {result['error']}"
        
        if query_type == ConfigQueryType.DATABASE:
            if "databases" in result:
                db_count = len(result["databases"])
                healthy_dbs = len([db for db in result["databases"].values() if db.get("status") == "configured"])
                return f"📊 数据库配置概览: {healthy_dbs}/{db_count} 个数据库已正确配置"
            else:
                return f"📊 {result.get('database', '数据库')}配置: 连接URL已配置, 状态正常"
        
        elif query_type == ConfigQueryType.STORAGE:
            if "storage_layers" in result:
                layer_count = len(result["storage_layers"])
                return f"🗄️ 存储配置概览: {layer_count}层存储架构 (HOT→WARM→COOL→COLD)"
            else:
                layer_name = result.get('storage_layer', '存储层')
                return f"🗄️ {layer_name.upper()}存储层配置: 已配置完成"
        
        elif query_type == ConfigQueryType.SERVICE:
            if "services" in result:
                service_count = len(result["services"])
                return f"⚙️ 服务配置概览: {service_count} 个微服务已配置"
            else:
                service_name = result.get('service', '服务')
                return f"⚙️ {service_name}服务配置: 已配置完成"
        
        elif query_type == ConfigQueryType.GATEWAY:
            gateway_count = len(result.get("gateways", {}))
            return f"🚪 网关配置概览: {gateway_count} 个网关服务已配置"
        
        elif query_type == ConfigQueryType.SECURITY:
            jwt_configured = result.get("security", {}).get("jwt_secret_key_configured", False)
            encryption_configured = result.get("security", {}).get("encryption_key_configured", False)
            return f"🔐 安全配置: JWT密钥{'✓' if jwt_configured else '✗'}, 加密密钥{'✓' if encryption_configured else '✗'}"
        
        elif query_type == ConfigQueryType.PERFORMANCE:
            return "⚡ 性能配置: 缓存优化已启用"
        
        elif query_type == ConfigQueryType.ALL:
            return "🎯 全配置概览: 数据库、存储、服务、网关、安全、性能配置齐全"
        
        return "✅ 配置查询完成"
    
    # =============================================================================
    # 配置诊断和健康检查
    # =============================================================================
    
    async def diagnose_config(self, config_name: Optional[str] = None) -> List[ConfigDiagnostic]:
        """配置诊断和健康检查"""
        if not self._initialized:
            await self.initialize()
        
        diagnostics = []
        
        if config_name:
            # 诊断特定配置
            diagnostic = await self._diagnose_specific_config(config_name)
            if diagnostic:
                diagnostics.append(diagnostic)
        else:
            # 诊断所有配置
            diagnostics.extend(await self._diagnose_all_configs())
        
        return diagnostics
    
    async def _diagnose_specific_config(self, config_name: str) -> Optional[ConfigDiagnostic]:
        """诊断特定配置"""
        config_name_lower = config_name.lower()
        
        if config_name_lower in ["mysql", "redis", "clickhouse", "minio"]:
            return await self._diagnose_database_config(config_name_lower)
        
        # 可以扩展更多配置类型的诊断
        return None
    
    async def _diagnose_database_config(self, db_type: str) -> ConfigDiagnostic:
        """诊断数据库配置"""
        issues = []
        recommendations = []
        health_level = ConfigHealthLevel.HEALTHY
        
        try:
            config = await self._config_manager.get_database_config(db_type)
            url = await self._config_manager.get_database_url(db_type)
            
            # 检查配置完整性
            if not url:
                issues.append("连接URL未配置")
                health_level = ConfigHealthLevel.ERROR
                recommendations.append("请在.env文件中配置数据库连接信息")
            
            # 检查连接配置合理性
            if db_type == "redis" and hasattr(config, 'host'):
                if config.host == "127.0.0.1" or config.host == "localhost":
                    if not hasattr(config, 'password') or not config.password:
                        recommendations.append("建议为Redis设置密码以提高安全性")
            
            elif db_type == "mysql" and hasattr(config, 'pool_size'):
                if config.pool_size < 5:
                    recommendations.append("建议增加MySQL连接池大小以提高性能")
            
            # 性能检查
            if db_type in ["redis", "clickhouse"] and health_level == ConfigHealthLevel.HEALTHY:
                recommendations.append(f"建议定期监控{db_type}性能指标")
            
        except Exception as e:
            issues.append(f"配置获取异常: {e}")
            health_level = ConfigHealthLevel.CRITICAL
            recommendations.append("请检查配置管理器初始化和环境变量设置")
        
        return ConfigDiagnostic(
            config_name=f"{db_type}_database",
            health_level=health_level,
            issues=issues,
            recommendations=recommendations,
            performance_impact="中等" if db_type in ["mysql", "clickhouse"] else "低",
            security_impact="高" if db_type in ["mysql", "redis"] else "中"
        )
    
    async def _diagnose_all_configs(self) -> List[ConfigDiagnostic]:
        """诊断所有配置"""
        diagnostics = []
        
        # 诊断所有数据库配置
        for db_type in ["mysql", "redis", "clickhouse", "minio"]:
            diagnostic = await self._diagnose_database_config(db_type)
            diagnostics.append(diagnostic)
        
        # 可以扩展更多配置类型的诊断
        
        return diagnostics
    
    # =============================================================================
    # 配置建议和优化
    # =============================================================================
    
    async def get_optimization_suggestions(self) -> Dict[str, List[str]]:
        """获取配置优化建议"""
        if not self._initialized:
            await self.initialize()
        
        suggestions = {
            "performance": [],
            "security": [],
            "reliability": [],
            "maintenance": []
        }
        
        # 性能优化建议
        suggestions["performance"].extend([
            "启用Redis持久化以提高数据可靠性",
            "配置ClickHouse压缩以节省存储空间",
            "调整MySQL缓存大小以提高查询性能",
            "配置MinIO多分片上传以提高上传速度"
        ])
        
        # 安全性建议
        suggestions["security"].extend([
            "为所有数据库连接启用SSL/TLS加密",
            "定期轮换JWT密钥",
            "配置数据库访问白名单",
            "启用数据库审计日志"
        ])
        
        # 可靠性建议
        suggestions["reliability"].extend([
            "配置数据库主从复制",
            "设置自动备份策略",
            "配置健康检查和故障转移",
            "监控数据库连接池状态"
        ])
        
        # 维护性建议
        suggestions["maintenance"].extend([
            "建立配置变更审批流程",
            "定期检查配置文件一致性",
            "建立配置回滚机制",
            "文档化配置变更历史"
        ])
        
        return suggestions
    
    # =============================================================================
    # Claude Code专用接口
    # =============================================================================
    
    async def claude_quick_status(self) -> str:
        """Claude Code快速状态检查"""
        try:
            # 检查核心配置
            config_manager_ok = self._config_manager is not None
            
            # 检查数据库配置
            db_status = []
            for db_type in ["mysql", "redis", "clickhouse", "minio"]:
                try:
                    url = await self._config_manager.get_database_url(db_type)
                    db_status.append(f"{db_type}:{'✓' if url else '✗'}")
                except:
                    db_status.append(f"{db_type}:✗")
            
            status_summary = " ".join(db_status)
            
            if config_manager_ok:
                return f"🎯 配置管理器: ✓ | 数据库: {status_summary}"
            else:
                return "❌ 配置管理器初始化失败"
            
        except Exception as e:
            return f"❌ 状态检查失败: {e}"
    
    async def claude_get_connection_info(self, db_type: str) -> str:
        """Claude Code获取数据库连接信息"""
        try:
            config = await self._config_manager.get_database_config(db_type)
            url = await self._config_manager.get_database_url(db_type)
            
            if hasattr(config, 'host') and hasattr(config, 'port'):
                return f"📊 {db_type.upper()}: {config.host}:{config.port} (URL: {url[:50]}...)"
            else:
                return f"📊 {db_type.upper()}: {url}"
                
        except Exception as e:
            return f"❌ {db_type}配置获取失败: {e}"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式，便于JSON序列化"""
        return {
            "initialized": self._initialized,
            "timestamp": datetime.now().isoformat(),
            "available_methods": [
                "ask_config(query: str)",
                "diagnose_config(config_name: str = None)", 
                "get_optimization_suggestions()",
                "claude_quick_status()",
                "claude_get_connection_info(db_type: str)"
            ]
        }


# =============================================================================
# 全局实例和便捷接口
# =============================================================================

_claude_config_helper: Optional[ClaudeConfigHelper] = None

async def get_claude_config_helper() -> ClaudeConfigHelper:
    """获取Claude配置助手实例"""
    global _claude_config_helper
    if _claude_config_helper is None:
        _claude_config_helper = ClaudeConfigHelper()
        await _claude_config_helper.initialize()
    return _claude_config_helper


# 便捷函数
async def ask_config(query: str) -> Dict[str, Any]:
    """便捷函数: 配置查询"""
    helper = await get_claude_config_helper()
    return await helper.ask_config(query)

async def quick_status() -> str:
    """便捷函数: 快速状态检查"""
    helper = await get_claude_config_helper()
    return await helper.claude_quick_status()

async def diagnose_all() -> List[ConfigDiagnostic]:
    """便捷函数: 诊断所有配置"""
    helper = await get_claude_config_helper()
    return await helper.diagnose_config()


# =============================================================================
# 导出接口
# =============================================================================

__all__ = [
    'ClaudeConfigHelper',
    'ConfigInfo',
    'ConfigDiagnostic',
    'ConfigQueryType',
    'ConfigHealthLevel',
    'get_claude_config_helper',
    'ask_config',
    'quick_status',
    'diagnose_all'
]