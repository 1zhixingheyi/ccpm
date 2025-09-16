"""
分层日志记录器
为五层架构的各层提供专用的日志记录器

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (全架构日志管理专用开发者)
Purpose: 为五层架构各层提供专用日志记录器，简化日志记录调用
Dependencies: logging_manager
Status: Development
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
import traceback

from .logging_manager import (
    LayerType, ComponentType, LogLevel,
    log_trace, log_debug, log_info, log_warning, log_error, log_critical
)


class BaseLayerLogger:
    """基础层级日志记录器"""
    
    def __init__(self, layer: LayerType, component: ComponentType):
        self.layer = layer
        self.component = component
        self.context = {}
    
    def set_context(self, **kwargs):
        """设置上下文信息"""
        self.context.update(kwargs)
    
    def clear_context(self):
        """清理上下文信息"""
        self.context.clear()
    
    def _merge_kwargs(self, **kwargs) -> Dict[str, Any]:
        """合并上下文和额外参数"""
        merged = self.context.copy()
        merged.update(kwargs)
        return merged
    
    def trace(self, message: str, **kwargs):
        """记录TRACE级别日志"""
        log_trace(message, self.layer, self.component, **self._merge_kwargs(**kwargs))
    
    def debug(self, message: str, **kwargs):
        """记录DEBUG级别日志"""
        log_debug(message, self.layer, self.component, **self._merge_kwargs(**kwargs))
    
    def info(self, message: str, **kwargs):
        """记录INFO级别日志"""
        log_info(message, self.layer, self.component, **self._merge_kwargs(**kwargs))
    
    def warning(self, message: str, **kwargs):
        """记录WARNING级别日志"""
        log_warning(message, self.layer, self.component, **self._merge_kwargs(**kwargs))
    
    def error(self, message: str, exception: Optional[Exception] = None, **kwargs):
        """记录ERROR级别日志"""
        log_error(message, self.layer, self.component, exception=exception, **self._merge_kwargs(**kwargs))
    
    def critical(self, message: str, exception: Optional[Exception] = None, **kwargs):
        """记录CRITICAL级别日志"""
        log_critical(message, self.layer, self.component, exception=exception, **self._merge_kwargs(**kwargs))
    
    def exception(self, message: str, exception: Optional[Exception] = None, **kwargs):
        """记录异常信息"""
        if exception is None:
            # 自动捕获当前异常
            import sys
            exception = sys.exc_info()[1]
        
        self.error(message, exception=exception, **kwargs)


# UI层日志记录器
class UILayerLogger(BaseLayerLogger):
    """UI层日志记录器"""
    
    def __init__(self, component: ComponentType):
        super().__init__(LayerType.UI, component)
    
    def user_action(self, action: str, user_id: Optional[str] = None, **kwargs):
        """记录用户行为"""
        self.info(f"用户操作: {action}", 
                 event_type="user_action", 
                 user_id=user_id, 
                 **kwargs)
    
    def page_view(self, page: str, user_id: Optional[str] = None, load_time: Optional[float] = None, **kwargs):
        """记录页面访问"""
        self.info(f"页面访问: {page}", 
                 event_type="page_view", 
                 user_id=user_id, 
                 duration=load_time,
                 **kwargs)
    
    def ui_error(self, error_type: str, error_message: str, component_path: Optional[str] = None, **kwargs):
        """记录UI错误"""
        self.error(f"UI错误 [{error_type}]: {error_message}", 
                  error_type=error_type,
                  component_path=component_path,
                  **kwargs)
    
    def performance_metric(self, metric_name: str, value: float, unit: str = "ms", **kwargs):
        """记录性能指标"""
        self.info(f"性能指标 {metric_name}: {value}{unit}", 
                 event_type="performance_metric",
                 metric_name=metric_name,
                 metric_value=value,
                 unit=unit,
                 **kwargs)


# Gateway层日志记录器  
class GatewayLayerLogger(BaseLayerLogger):
    """Gateway层日志记录器"""
    
    def __init__(self, component: ComponentType):
        super().__init__(LayerType.GATEWAY, component)
    
    def api_request(self, method: str, path: str, status_code: int, response_time: float, 
                   user_id: Optional[str] = None, request_id: Optional[str] = None, **kwargs):
        """记录API请求"""
        self.info(f"API请求 {method} {path} - {status_code} ({response_time:.2f}ms)",
                 event_type="api_request",
                 method=method,
                 path=path,
                 status_code=status_code,
                 duration=response_time,
                 user_id=user_id,
                 request_id=request_id,
                 **kwargs)
    
    def auth_event(self, event_type: str, user_id: Optional[str] = None, success: bool = True, 
                   reason: Optional[str] = None, **kwargs):
        """记录认证事件"""
        level = self.info if success else self.warning
        level(f"认证事件: {event_type} - {'成功' if success else '失败'}",
             event_type="auth_event",
             auth_event_type=event_type,
             user_id=user_id,
             success=success,
             reason=reason,
             **kwargs)
    
    def rate_limit_event(self, client_ip: str, endpoint: str, current_rate: int, limit: int, **kwargs):
        """记录限流事件"""
        self.warning(f"限流触发: {client_ip} -> {endpoint} ({current_rate}/{limit})",
                    event_type="rate_limit",
                    client_ip=client_ip,
                    endpoint=endpoint,
                    current_rate=current_rate,
                    limit=limit,
                    **kwargs)
    
    def load_balancer_event(self, event_type: str, upstream_server: str, health_status: str, **kwargs):
        """记录负载均衡事件"""
        self.info(f"负载均衡: {event_type} - {upstream_server} ({health_status})",
                 event_type="load_balancer",
                 lb_event_type=event_type,
                 upstream_server=upstream_server,
                 health_status=health_status,
                 **kwargs)


# Service层日志记录器
class ServiceLayerLogger(BaseLayerLogger):
    """Service层日志记录器"""
    
    def __init__(self, component: ComponentType):
        super().__init__(LayerType.SERVICE, component)
    
    def service_start(self, service_name: str, version: str, **kwargs):
        """记录服务启动"""
        self.info(f"服务启动: {service_name} v{version}",
                 event_type="service_start",
                 service_name=service_name,
                 version=version,
                 **kwargs)
    
    def service_stop(self, service_name: str, reason: Optional[str] = None, **kwargs):
        """记录服务停止"""
        self.info(f"服务停止: {service_name}" + (f" - {reason}" if reason else ""),
                 event_type="service_stop",
                 service_name=service_name,
                 reason=reason,
                 **kwargs)
    
    def business_event(self, event_name: str, entity_id: Optional[str] = None, 
                      details: Optional[Dict[str, Any]] = None, **kwargs):
        """记录业务事件"""
        self.info(f"业务事件: {event_name}" + (f" (ID: {entity_id})" if entity_id else ""),
                 event_type="business_event",
                 business_event_name=event_name,
                 entity_id=entity_id,
                 details=details or {},
                 **kwargs)
    
    def trading_event(self, event_type: str, symbol: str, quantity: float, price: float, 
                     order_id: Optional[str] = None, **kwargs):
        """记录交易事件"""
        self.info(f"交易事件: {event_type} {symbol} {quantity}@{price}",
                 event_type="trading_event",
                 trading_event_type=event_type,
                 symbol=symbol,
                 quantity=quantity,
                 price=price,
                 order_id=order_id,
                 **kwargs)
    
    def strategy_event(self, strategy_name: str, event_type: str, signal: Optional[str] = None, 
                      confidence: Optional[float] = None, **kwargs):
        """记录策略事件"""
        self.info(f"策略事件: {strategy_name} - {event_type}" + (f" ({signal})" if signal else ""),
                 event_type="strategy_event",
                 strategy_name=strategy_name,
                 strategy_event_type=event_type,
                 signal=signal,
                 confidence=confidence,
                 **kwargs)
    
    def risk_event(self, risk_type: str, level: str, description: str, affected_positions: Optional[List[str]] = None, **kwargs):
        """记录风险事件"""
        level_map = {"low": self.info, "medium": self.warning, "high": self.error, "critical": self.critical}
        logger_func = level_map.get(level.lower(), self.warning)
        
        logger_func(f"风险事件 [{level.upper()}]: {risk_type} - {description}",
                   event_type="risk_event",
                   risk_type=risk_type,
                   risk_level=level,
                   description=description,
                   affected_positions=affected_positions or [],
                   **kwargs)


# Adapter层日志记录器
class AdapterLayerLogger(BaseLayerLogger):
    """Adapter层日志记录器"""
    
    def __init__(self, component: ComponentType):
        super().__init__(LayerType.ADAPTER, component)
    
    def adapter_call(self, adapter_name: str, method: str, success: bool, response_time: float, 
                    error_msg: Optional[str] = None, **kwargs):
        """记录适配器调用"""
        level = self.info if success else self.error
        status = "成功" if success else f"失败: {error_msg}"
        
        level(f"适配器调用: {adapter_name}.{method} - {status} ({response_time:.2f}ms)",
             event_type="adapter_call",
             adapter_name=adapter_name,
             method=method,
             success=success,
             duration=response_time,
             error_message=error_msg,
             **kwargs)
    
    def data_source_event(self, source_name: str, event_type: str, records_count: Optional[int] = None, 
                         data_quality: Optional[str] = None, **kwargs):
        """记录数据源事件"""
        message = f"数据源事件: {source_name} - {event_type}"
        if records_count is not None:
            message += f" ({records_count} 条记录)"
        
        self.info(message,
                 event_type="data_source_event",
                 source_name=source_name,
                 data_event_type=event_type,
                 records_count=records_count,
                 data_quality=data_quality,
                 **kwargs)
    
    def fallback_event(self, original_adapter: str, fallback_adapter: str, reason: str, **kwargs):
        """记录降级事件"""
        self.warning(f"适配器降级: {original_adapter} -> {fallback_adapter} (原因: {reason})",
                    event_type="fallback_event",
                    original_adapter=original_adapter,
                    fallback_adapter=fallback_adapter,
                    fallback_reason=reason,
                    **kwargs)
    
    def connection_event(self, target: str, event_type: str, success: bool, latency: Optional[float] = None, **kwargs):
        """记录连接事件"""
        level = self.info if success else self.error
        status = "成功" if success else "失败"
        
        message = f"连接事件: {target} - {event_type} {status}"
        if latency is not None:
            message += f" (延迟: {latency:.2f}ms)"
        
        level(message,
             event_type="connection_event",
             target=target,
             connection_event_type=event_type,
             success=success,
             latency=latency,
             **kwargs)


# Storage层日志记录器
class StorageLayerLogger(BaseLayerLogger):
    """Storage层日志记录器"""
    
    def __init__(self, component: ComponentType):
        super().__init__(LayerType.STORAGE, component)
    
    def storage_operation(self, operation: str, storage_layer: str, key: str, success: bool, 
                         response_time: float, data_size: Optional[int] = None, **kwargs):
        """记录存储操作"""
        level = self.info if success else self.error
        status = "成功" if success else "失败"
        
        message = f"存储操作: {operation} {key} @ {storage_layer} - {status} ({response_time:.2f}ms)"
        if data_size is not None:
            message += f" [{data_size} bytes]"
        
        level(message,
             event_type="storage_operation",
             operation=operation,
             storage_layer=storage_layer,
             key=key,
             success=success,
             duration=response_time,
             data_size=data_size,
             **kwargs)
    
    def routing_decision(self, data_type: str, selected_layer: str, reason: str, 
                        fallback_used: bool = False, **kwargs):
        """记录路由决策"""
        message = f"存储路由: {data_type} -> {selected_layer} (原因: {reason})"
        if fallback_used:
            message += " [使用降级]"
        
        self.debug(message,
                  event_type="routing_decision",
                  data_type=data_type,
                  selected_layer=selected_layer,
                  routing_reason=reason,
                  fallback_used=fallback_used,
                  **kwargs)
    
    def health_check(self, storage_layer: str, status: str, response_time: float, 
                    error_msg: Optional[str] = None, **kwargs):
        """记录健康检查"""
        level_map = {"healthy": self.debug, "degraded": self.warning, "unavailable": self.error}
        logger_func = level_map.get(status, self.info)
        
        message = f"健康检查: {storage_layer} - {status} ({response_time:.2f}ms)"
        if error_msg:
            message += f" - {error_msg}"
        
        logger_func(message,
                   event_type="health_check",
                   storage_layer=storage_layer,
                   health_status=status,
                   duration=response_time,
                   error_message=error_msg,
                   **kwargs)
    
    def data_migration(self, source_layer: str, target_layer: str, data_count: int, 
                      success: bool, duration: float, **kwargs):
        """记录数据迁移"""
        level = self.info if success else self.error
        status = "成功" if success else "失败"
        
        level(f"数据迁移: {source_layer} -> {target_layer} - {status} ({data_count} 条记录, {duration:.2f}s)",
             event_type="data_migration",
             source_layer=source_layer,
             target_layer=target_layer,
             data_count=data_count,
             success=success,
             duration=duration,
             **kwargs)


# 共享组件日志记录器
class SharedComponentLogger(BaseLayerLogger):
    """共享组件日志记录器"""
    
    def __init__(self, component: ComponentType):
        super().__init__(LayerType.SHARED, component)
    
    def config_change(self, config_name: str, key: str, old_value: Any, new_value: Any, **kwargs):
        """记录配置变更"""
        self.info(f"配置变更: {config_name}.{key} {old_value} -> {new_value}",
                 event_type="config_change",
                 config_name=config_name,
                 config_key=key,
                 old_value=str(old_value),
                 new_value=str(new_value),
                 **kwargs)
    
    def health_status_change(self, component: str, old_status: str, new_status: str, **kwargs):
        """记录健康状态变更"""
        level = self.warning if new_status != "healthy" else self.info
        
        level(f"健康状态变更: {component} {old_status} -> {new_status}",
             event_type="health_status_change",
             component=component,
             old_status=old_status,
             new_status=new_status,
             **kwargs)
    
    def metric_collection(self, metric_name: str, value: float, threshold: Optional[float] = None, **kwargs):
        """记录指标收集"""
        message = f"指标收集: {metric_name} = {value}"
        if threshold is not None:
            if value > threshold:
                level = self.warning
                message += f" (超过阈值 {threshold})"
            else:
                level = self.debug
        else:
            level = self.debug
        
        level(message,
             event_type="metric_collection",
             metric_name=metric_name,
             metric_value=value,
             threshold=threshold,
             **kwargs)


# 便捷日志记录器工厂函数
def get_ui_logger(component: ComponentType) -> UILayerLogger:
    """获取UI层日志记录器"""
    return UILayerLogger(component)


def get_gateway_logger(component: ComponentType) -> GatewayLayerLogger:
    """获取Gateway层日志记录器"""
    return GatewayLayerLogger(component)


def get_service_logger(component: ComponentType) -> ServiceLayerLogger:
    """获取Service层日志记录器"""
    return ServiceLayerLogger(component)


def get_adapter_logger(component: ComponentType) -> AdapterLayerLogger:
    """获取Adapter层日志记录器"""
    return AdapterLayerLogger(component)


def get_storage_logger(component: ComponentType) -> StorageLayerLogger:
    """获取Storage层日志记录器"""
    return StorageLayerLogger(component)


def get_shared_logger(component: ComponentType) -> SharedComponentLogger:
    """获取共享组件日志记录器"""
    return SharedComponentLogger(component)