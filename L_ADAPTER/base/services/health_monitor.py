"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-05 (Adapter Layer专用开发者)
Purpose: 适配器健康监控服务
Dependencies: asyncio、typing、datetime、logging
Status: Development

Description:
    适配器层的健康监控服务，
    负责监控所有适配器的健康状态和性能指标。

Change History:
- v1.0 (2025-08-28): 初始版本，实现适配器健康监控
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
import logging
from enum import Enum

from L_ADAPTER.base.models.adapter_models import HealthStatus, AdapterInfo
from L_ADAPTER.base.models.response_models import HealthResponse
from L_ADAPTER.base.services.base_adapter import BaseAdapter


class HealthMonitor:
    """适配器健康监控器
    
    负责监控所有适配器的健康状态，
    提供实时监控、告警和自动恢复能力。
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._adapters: Dict[str, BaseAdapter] = {}
        self._health_cache: Dict[str, HealthResponse] = {}
        self._monitoring_task: Optional[asyncio.Task] = None
        self._is_running = False
        
        # 监控配置
        self.check_interval = 30  # 健康检查间隔(秒)
        self.cache_ttl = 60      # 缓存时间(秒)
        self.alert_callbacks: List[Callable] = []
    
    async def start(self) -> None:
        """启动健康监控"""
        if self._is_running:
            return
        
        self._is_running = True
        self._monitoring_task = asyncio.create_task(self._monitor_loop())
        self.logger.info("健康监控服务已启动")
    
    async def stop(self) -> None:
        """停止健康监控"""
        self._is_running = False
        
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("健康监控服务已停止")
    
    def register_adapter(self, name: str, adapter: BaseAdapter) -> None:
        """注册适配器进行监控
        
        Args:
            name: 适配器名称
            adapter: 适配器实例
        """
        self._adapters[name] = adapter
        self.logger.info(f"适配器已注册到健康监控: {name}")
    
    def unregister_adapter(self, name: str) -> None:
        """取消注册适配器
        
        Args:
            name: 适配器名称
        """
        if name in self._adapters:
            del self._adapters[name]
            if name in self._health_cache:
                del self._health_cache[name]
            self.logger.info(f"适配器已从健康监控移除: {name}")
    
    async def check_adapter_health(self, adapter_name: str) -> HealthResponse:
        """检查单个适配器健康状态
        
        Args:
            adapter_name: 适配器名称
            
        Returns:
            HealthResponse: 健康检查结果
        """
        if adapter_name not in self._adapters:
            return HealthResponse(
                adapter_name=adapter_name,
                status=HealthStatus.UNKNOWN,
                timestamp=datetime.now(),
                details={"error": "适配器未注册"}
            )
        
        # 检查缓存
        cached_result = self._get_cached_health(adapter_name)
        if cached_result:
            return cached_result
        
        # 执行健康检查
        adapter = self._adapters[adapter_name]
        try:
            health_response = await adapter.health_check()
            
            # 缓存结果
            self._health_cache[adapter_name] = health_response
            
            return health_response
            
        except Exception as e:
            error_response = HealthResponse(
                adapter_name=adapter_name,
                status=HealthStatus.ERROR,
                timestamp=datetime.now(),
                details={"error": str(e)}
            )
            
            self._health_cache[adapter_name] = error_response
            return error_response
    
    async def check_all_adapters(self) -> Dict[str, HealthResponse]:
        """检查所有适配器健康状态
        
        Returns:
            Dict[str, HealthResponse]: 所有适配器的健康状态
        """
        results = {}
        
        # 并发检查所有适配器
        tasks = []
        for adapter_name in self._adapters.keys():
            task = self.check_adapter_health(adapter_name)
            tasks.append((adapter_name, task))
        
        # 等待所有检查完成
        for adapter_name, task in tasks:
            try:
                results[adapter_name] = await task
            except Exception as e:
                results[adapter_name] = HealthResponse(
                    adapter_name=adapter_name,
                    status=HealthStatus.ERROR,
                    timestamp=datetime.now(),
                    details={"error": str(e)}
                )
        
        return results
    
    async def get_unhealthy_adapters(self) -> List[str]:
        """获取不健康的适配器列表
        
        Returns:
            List[str]: 不健康的适配器名称列表
        """
        all_health = await self.check_all_adapters()
        
        unhealthy = []
        for adapter_name, health_response in all_health.items():
            if health_response.status in [HealthStatus.UNHEALTHY, HealthStatus.ERROR]:
                unhealthy.append(adapter_name)
        
        return unhealthy
    
    def add_alert_callback(self, callback: Callable[[str, HealthResponse], None]) -> None:
        """添加告警回调函数
        
        Args:
            callback: 告警回调函数
        """
        self.alert_callbacks.append(callback)
    
    async def _monitor_loop(self) -> None:
        """监控循环"""
        while self._is_running:
            try:
                # 检查所有适配器
                health_results = await self.check_all_adapters()
                
                # 处理告警
                await self._process_health_alerts(health_results)
                
                # 清理过期缓存
                self._cleanup_cache()
                
                # 等待下次检查
                await asyncio.sleep(self.check_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"健康监控循环错误: {e}")
                await asyncio.sleep(5)  # 错误后短暂等待
    
    async def _process_health_alerts(self, health_results: Dict[str, HealthResponse]) -> None:
        """处理健康告警
        
        Args:
            health_results: 健康检查结果
        """
        for adapter_name, health_response in health_results.items():
            # 检查是否需要告警
            if health_response.status in [HealthStatus.UNHEALTHY, HealthStatus.ERROR]:
                # 触发告警回调
                for callback in self.alert_callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(adapter_name, health_response)
                        else:
                            callback(adapter_name, health_response)
                    except Exception as e:
                        self.logger.error(f"告警回调执行失败: {e}")
    
    def _get_cached_health(self, adapter_name: str) -> Optional[HealthResponse]:
        """获取缓存的健康状态
        
        Args:
            adapter_name: 适配器名称
            
        Returns:
            Optional[HealthResponse]: 缓存的健康状态
        """
        if adapter_name not in self._health_cache:
            return None
        
        cached_response = self._health_cache[adapter_name]
        cache_age = datetime.now() - cached_response.timestamp
        
        # 检查缓存是否过期
        if cache_age.total_seconds() > self.cache_ttl:
            del self._health_cache[adapter_name]
            return None
        
        return cached_response
    
    def _cleanup_cache(self) -> None:
        """清理过期缓存"""
        current_time = datetime.now()
        expired_keys = []
        
        for adapter_name, health_response in self._health_cache.items():
            cache_age = current_time - health_response.timestamp
            if cache_age.total_seconds() > self.cache_ttl:
                expired_keys.append(adapter_name)
        
        for key in expired_keys:
            del self._health_cache[key]
    
    async def get_monitoring_stats(self) -> Dict[str, Any]:
        """获取监控统计信息
        
        Returns:
            Dict[str, Any]: 监控统计数据
        """
        return {
            "monitored_adapters": len(self._adapters),
            "cached_health_checks": len(self._health_cache),
            "is_running": self._is_running,
            "check_interval": self.check_interval,
            "cache_ttl": self.cache_ttl,
            "alert_callbacks": len(self.alert_callbacks)
        }