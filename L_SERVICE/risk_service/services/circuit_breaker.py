"""
风险熔断器
实现多级熔断机制和自动恢复策略
"""

import asyncio
import time
from typing import Dict, List, Optional, Any, Callable, Awaitable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict, deque


class CircuitState(Enum):
    """熔断器状态"""
    CLOSED = "closed"        # 正常状态，允许通过
    OPEN = "open"           # 熔断状态，阻止通过
    HALF_OPEN = "half_open" # 半开状态，试探性允许部分通过


class TriggerType(Enum):
    """熔断触发类型"""
    FAILURE_RATE = "failure_rate"           # 失败率触发
    RESPONSE_TIME = "response_time"         # 响应时间触发
    ERROR_COUNT = "error_count"             # 错误次数触发
    CUSTOM_METRIC = "custom_metric"         # 自定义指标触发
    RISK_THRESHOLD = "risk_threshold"       # 风险阈值触发
    VOLUME_THRESHOLD = "volume_threshold"   # 交易量阈值触发


@dataclass
class CircuitBreakerConfig:
    """熔断器配置"""
    name: str
    failure_threshold: int = 5              # 失败次数阈值
    failure_rate_threshold: float = 0.5     # 失败率阈值
    response_time_threshold: float = 1.0    # 响应时间阈值（秒）
    time_window: int = 60                   # 统计窗口（秒）
    open_timeout: int = 60                  # 熔断超时时间（秒）
    half_open_max_calls: int = 3            # 半开状态最大尝试次数
    recovery_timeout: int = 300             # 恢复超时时间（秒）
    
    # 风险特定配置
    risk_score_threshold: float = 80.0      # 风险评分阈值
    var_threshold: float = -0.10            # VaR阈值
    drawdown_threshold: float = -0.15       # 回撤阈值
    volume_threshold: float = 1000000       # 交易量阈值
    
    # 高级配置
    adaptive_thresholds: bool = True        # 自适应阈值调整
    escalation_enabled: bool = True         # 升级机制
    auto_recovery: bool = True              # 自动恢复
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'failure_threshold': self.failure_threshold,
            'failure_rate_threshold': self.failure_rate_threshold,
            'response_time_threshold': self.response_time_threshold,
            'time_window': self.time_window,
            'open_timeout': self.open_timeout,
            'half_open_max_calls': self.half_open_max_calls,
            'recovery_timeout': self.recovery_timeout,
            'risk_score_threshold': self.risk_score_threshold,
            'var_threshold': self.var_threshold,
            'drawdown_threshold': self.drawdown_threshold,
            'volume_threshold': self.volume_threshold
        }


@dataclass
class CircuitBreakerMetrics:
    """熔断器指标"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    blocked_requests: int = 0
    average_response_time: float = 0.0
    failure_rate: float = 0.0
    last_failure_time: Optional[datetime] = None
    state_changes: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'total_requests': self.total_requests,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'blocked_requests': self.blocked_requests,
            'average_response_time': self.average_response_time,
            'failure_rate': self.failure_rate,
            'last_failure_time': self.last_failure_time.isoformat() if self.last_failure_time else None,
            'state_changes': self.state_changes
        }


class CircuitBreaker:
    """
    风险熔断器
    
    实现多级熔断机制，用于风险管理系统的自动保护：
    - 交易熔断：阻止高风险交易
    - 系统熔断：保护系统过载
    - 风险熔断：基于风险指标的动态熔断
    """
    
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitState.CLOSED
        self.logger = logging.getLogger(__name__)
        
        # 统计数据
        self.metrics = CircuitBreakerMetrics()
        self.call_history = deque(maxlen=1000)  # 最近1000次调用
        self.failure_history = deque(maxlen=100)  # 最近100次失败
        
        # 状态管理
        self.state_change_time = datetime.now()
        self.half_open_calls = 0
        
        # 自适应阈值
        self.adaptive_thresholds = {
            'failure_rate': config.failure_rate_threshold,
            'response_time': config.response_time_threshold,
            'risk_score': config.risk_score_threshold
        }
        
        # 回调函数
        self.state_change_callbacks: List[Callable] = []
        
    async def call(self, func: Callable[..., Awaitable], *args, **kwargs) -> Any:
        """
        通过熔断器调用函数
        
        Args:
            func: 要调用的异步函数
            *args, **kwargs: 函数参数
            
        Returns:
            函数执行结果
            
        Raises:
            CircuitBreakerOpenException: 熔断器开启时
        """
        # 检查熔断器状态
        if not await self._can_execute():
            self.metrics.blocked_requests += 1
            raise CircuitBreakerOpenException(f"熔断器 {self.config.name} 处于开启状态")
        
        start_time = time.time()
        success = False
        result = None
        error = None
        
        try:
            # 执行函数
            result = await func(*args, **kwargs)
            success = True
            
        except Exception as e:
            error = e
            success = False
            
        finally:
            # 记录调用结果
            end_time = time.time()
            response_time = end_time - start_time
            
            await self._record_call(success, response_time, error)
            
            # 检查状态转换
            await self._check_state_transition()
        
        if not success:
            raise error
        
        return result
    
    async def check_risk_thresholds(self, risk_metrics: Dict[str, Any]) -> bool:
        """
        检查风险阈值，判断是否需要触发熔断
        
        Args:
            risk_metrics: 当前风险指标
            
        Returns:
            是否触发熔断
        """
        try:
            # 检查各种风险阈值
            triggers = []
            
            # 风险评分检查
            risk_score = risk_metrics.get('overall_risk_score', 0)
            if risk_score > self.adaptive_thresholds['risk_score']:
                triggers.append(f"风险评分 {risk_score:.1f} 超过阈值 {self.adaptive_thresholds['risk_score']:.1f}")
            
            # VaR检查
            var_95 = risk_metrics.get('max_var_95', 0)
            if var_95 < self.config.var_threshold:
                triggers.append(f"VaR {var_95:.3f} 超过阈值 {self.config.var_threshold:.3f}")
            
            # 回撤检查
            current_drawdown = risk_metrics.get('current_drawdown', 0)
            if current_drawdown < self.config.drawdown_threshold:
                triggers.append(f"当前回撤 {current_drawdown:.3f} 超过阈值 {self.config.drawdown_threshold:.3f}")
            
            # 交易量检查
            daily_volume = risk_metrics.get('daily_volume', 0)
            if daily_volume > self.config.volume_threshold:
                triggers.append(f"日交易量 {daily_volume} 超过阈值 {self.config.volume_threshold}")
            
            if triggers:
                # 触发熔断
                await self._trigger_circuit_break(triggers)
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"风险阈值检查失败: {e}")
            return False
    
    async def _can_execute(self) -> bool:
        """检查是否可以执行"""
        current_time = datetime.now()
        
        if self.state == CircuitState.CLOSED:
            return True
        elif self.state == CircuitState.OPEN:
            # 检查是否超过开启超时时间
            if current_time - self.state_change_time > timedelta(seconds=self.config.open_timeout):
                await self._transition_to_half_open()
                return True
            return False
        elif self.state == CircuitState.HALF_OPEN:
            # 半开状态，限制调用次数
            return self.half_open_calls < self.config.half_open_max_calls
        
        return False
    
    async def _record_call(self, success: bool, response_time: float, error: Optional[Exception]):
        """记录函数调用结果"""
        current_time = datetime.now()
        
        # 更新基础指标
        self.metrics.total_requests += 1
        
        if success:
            self.metrics.successful_requests += 1
        else:
            self.metrics.failed_requests += 1
            self.metrics.last_failure_time = current_time
            
            # 记录失败历史
            self.failure_history.append({
                'timestamp': current_time,
                'response_time': response_time,
                'error': str(error) if error else 'Unknown error'
            })
        
        # 记录调用历史
        self.call_history.append({
            'timestamp': current_time,
            'success': success,
            'response_time': response_time
        })
        
        # 更新统计指标
        await self._update_statistics()
        
        # 半开状态计数
        if self.state == CircuitState.HALF_OPEN:
            self.half_open_calls += 1
    
    async def _update_statistics(self):
        """更新统计指标"""
        current_time = datetime.now()
        time_window = timedelta(seconds=self.config.time_window)
        
        # 过滤时间窗口内的调用
        recent_calls = [
            call for call in self.call_history
            if current_time - call['timestamp'] <= time_window
        ]
        
        if not recent_calls:
            return
        
        # 计算失败率
        failed_calls = [call for call in recent_calls if not call['success']]
        self.metrics.failure_rate = len(failed_calls) / len(recent_calls)
        
        # 计算平均响应时间
        response_times = [call['response_time'] for call in recent_calls]
        self.metrics.average_response_time = sum(response_times) / len(response_times)
        
        # 自适应阈值调整
        if self.config.adaptive_thresholds:
            await self._adjust_adaptive_thresholds(recent_calls)
    
    async def _adjust_adaptive_thresholds(self, recent_calls: List[Dict[str, Any]]):
        """自适应阈值调整"""
        try:
            if len(recent_calls) < 20:  # 需要足够的数据
                return
            
            # 计算响应时间分位数
            response_times = [call['response_time'] for call in recent_calls]
            p95_response_time = np.percentile(response_times, 95)
            
            # 动态调整响应时间阈值
            if p95_response_time > 0:
                new_threshold = p95_response_time * 1.5  # 95分位数的1.5倍
                self.adaptive_thresholds['response_time'] = min(new_threshold, self.config.response_time_threshold * 2)
            
            # 动态调整失败率阈值（基于历史表现）
            if len(recent_calls) >= 100:
                historical_failure_rate = sum(1 for call in recent_calls if not call['success']) / len(recent_calls)
                if historical_failure_rate < self.config.failure_rate_threshold:
                    # 如果历史表现良好，可以稍微降低阈值
                    self.adaptive_thresholds['failure_rate'] = max(
                        historical_failure_rate * 2,
                        self.config.failure_rate_threshold * 0.8
                    )
            
        except Exception as e:
            self.logger.error(f"自适应阈值调整失败: {e}")
    
    async def _check_state_transition(self):
        """检查状态转换"""
        current_time = datetime.now()
        
        if self.state == CircuitState.CLOSED:
            # 检查是否需要开启熔断
            if await self._should_open():
                await self._transition_to_open()
                
        elif self.state == CircuitState.HALF_OPEN:
            # 检查半开状态的结果
            if self.half_open_calls >= self.config.half_open_max_calls:
                recent_half_open_calls = [
                    call for call in self.call_history
                    if call['timestamp'] > self.state_change_time
                ]
                
                if recent_half_open_calls:
                    success_rate = sum(1 for call in recent_half_open_calls if call['success']) / len(recent_half_open_calls)
                    
                    if success_rate >= 0.8:  # 成功率足够高
                        await self._transition_to_closed()
                    else:
                        await self._transition_to_open()
        
        elif self.state == CircuitState.OPEN:
            # 检查是否超过恢复超时时间
            if current_time - self.state_change_time > timedelta(seconds=self.config.recovery_timeout):
                await self._transition_to_half_open()
    
    async def _should_open(self) -> bool:
        """检查是否应该开启熔断"""
        current_time = datetime.now()
        time_window = timedelta(seconds=self.config.time_window)
        
        # 获取时间窗口内的调用
        recent_calls = [
            call for call in self.call_history
            if current_time - call['timestamp'] <= time_window
        ]
        
        if not recent_calls:
            return False
        
        # 检查失败率
        failed_calls = [call for call in recent_calls if not call['success']]
        failure_rate = len(failed_calls) / len(recent_calls)
        
        if failure_rate >= self.adaptive_thresholds['failure_rate']:
            return True
        
        # 检查失败次数
        if len(failed_calls) >= self.config.failure_threshold:
            return True
        
        # 检查响应时间
        if self.metrics.average_response_time > self.adaptive_thresholds['response_time']:
            return True
        
        return False
    
    async def _transition_to_open(self):
        """转换到开启状态"""
        old_state = self.state
        self.state = CircuitState.OPEN
        self.state_change_time = datetime.now()
        self.half_open_calls = 0
        
        await self._record_state_change(old_state, CircuitState.OPEN, "阈值触发")
        self.logger.warning(f"熔断器 {self.config.name} 已开启")
        
        # 触发状态变更回调
        await self._trigger_state_change_callbacks(old_state, CircuitState.OPEN)
    
    async def _transition_to_closed(self):
        """转换到关闭状态"""
        old_state = self.state
        self.state = CircuitState.CLOSED
        self.state_change_time = datetime.now()
        self.half_open_calls = 0
        
        await self._record_state_change(old_state, CircuitState.CLOSED, "恢复正常")
        self.logger.info(f"熔断器 {self.config.name} 已恢复正常")
        
        # 触发状态变更回调
        await self._trigger_state_change_callbacks(old_state, CircuitState.CLOSED)
    
    async def _transition_to_half_open(self):
        """转换到半开状态"""
        old_state = self.state
        self.state = CircuitState.HALF_OPEN
        self.state_change_time = datetime.now()
        self.half_open_calls = 0
        
        await self._record_state_change(old_state, CircuitState.HALF_OPEN, "尝试恢复")
        self.logger.info(f"熔断器 {self.config.name} 进入半开状态")
        
        # 触发状态变更回调
        await self._trigger_state_change_callbacks(old_state, CircuitState.HALF_OPEN)
    
    async def _record_state_change(self, old_state: CircuitState, new_state: CircuitState, reason: str):
        """记录状态变更"""
        state_change = {
            'timestamp': datetime.now().isoformat(),
            'from_state': old_state.value,
            'to_state': new_state.value,
            'reason': reason,
            'metrics_at_change': self.metrics.to_dict()
        }
        
        self.metrics.state_changes.append(state_change)
        
        # 保持状态变更历史记录数量
        if len(self.metrics.state_changes) > 100:
            self.metrics.state_changes = self.metrics.state_changes[-50:]
    
    async def _trigger_state_change_callbacks(self, old_state: CircuitState, new_state: CircuitState):
        """触发状态变更回调"""
        for callback in self.state_change_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(self.config.name, old_state, new_state, self.metrics)
                else:
                    callback(self.config.name, old_state, new_state, self.metrics)
            except Exception as e:
                self.logger.error(f"状态变更回调执行失败: {e}")
    
    async def _trigger_circuit_break(self, reasons: List[str]):
        """手动触发熔断"""
        if self.state != CircuitState.OPEN:
            reason_text = "; ".join(reasons)
            await self._transition_to_open()
            
            # 记录手动触发原因
            self.metrics.state_changes[-1]['manual_trigger_reasons'] = reasons
            
            self.logger.warning(f"手动触发熔断器 {self.config.name}: {reason_text}")
    
    def add_state_change_callback(self, callback: Callable):
        """添加状态变更回调"""
        self.state_change_callbacks.append(callback)
    
    def remove_state_change_callback(self, callback: Callable):
        """移除状态变更回调"""
        if callback in self.state_change_callbacks:
            self.state_change_callbacks.remove(callback)
    
    async def force_open(self, reason: str = "手动开启"):
        """强制开启熔断器"""
        await self._transition_to_open()
        self.metrics.state_changes[-1]['force_reason'] = reason
        self.logger.warning(f"强制开启熔断器 {self.config.name}: {reason}")
    
    async def force_close(self, reason: str = "手动恢复"):
        """强制关闭熔断器"""
        await self._transition_to_closed()
        self.metrics.state_changes[-1]['force_reason'] = reason
        self.logger.info(f"强制恢复熔断器 {self.config.name}: {reason}")
    
    def get_current_state(self) -> Dict[str, Any]:
        """获取当前状态"""
        return {
            'name': self.config.name,
            'state': self.state.value,
            'state_change_time': self.state_change_time.isoformat(),
            'metrics': self.metrics.to_dict(),
            'config': self.config.to_dict(),
            'adaptive_thresholds': self.adaptive_thresholds,
            'time_in_current_state': (datetime.now() - self.state_change_time).total_seconds()
        }
    
    async def reset_metrics(self):
        """重置统计指标"""
        self.metrics = CircuitBreakerMetrics()
        self.call_history.clear()
        self.failure_history.clear()
        self.logger.info(f"熔断器 {self.config.name} 统计指标已重置")


class CircuitBreakerOpenException(Exception):
    """熔断器开启异常"""
    pass


class RiskCircuitBreakerManager:
    """
    风险熔断器管理器
    
    管理多个熔断器，实现分级熔断策略
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.global_metrics = defaultdict(int)
        
        # 初始化默认熔断器
        self._initialize_default_breakers()
        
        # 监控任务
        self.monitoring_task: Optional[asyncio.Task] = None
        self.is_monitoring = False
    
    def _initialize_default_breakers(self):
        """初始化默认熔断器"""
        # 交易熔断器 - 最严格
        trading_config = CircuitBreakerConfig(
            name="trading_breaker",
            failure_threshold=3,
            failure_rate_threshold=0.3,
            response_time_threshold=0.5,
            time_window=30,
            open_timeout=300,  # 5分钟
            risk_score_threshold=70.0,
            var_threshold=-0.08,
            drawdown_threshold=-0.12
        )
        
        # 风险计算熔断器 - 中等严格
        risk_calculation_config = CircuitBreakerConfig(
            name="risk_calculation_breaker",
            failure_threshold=5,
            failure_rate_threshold=0.4,
            response_time_threshold=2.0,
            time_window=60,
            open_timeout=120,  # 2分钟
            risk_score_threshold=80.0,
            var_threshold=-0.10,
            drawdown_threshold=-0.15
        )
        
        # 数据获取熔断器 - 相对宽松
        data_access_config = CircuitBreakerConfig(
            name="data_access_breaker",
            failure_threshold=10,
            failure_rate_threshold=0.6,
            response_time_threshold=5.0,
            time_window=120,
            open_timeout=60,   # 1分钟
            risk_score_threshold=90.0
        )
        
        # 系统保护熔断器 - 最后防线
        system_protection_config = CircuitBreakerConfig(
            name="system_protection_breaker",
            failure_threshold=20,
            failure_rate_threshold=0.8,
            response_time_threshold=10.0,
            time_window=300,
            open_timeout=600,  # 10分钟
            risk_score_threshold=95.0
        )
        
        # 创建熔断器实例
        configs = [trading_config, risk_calculation_config, data_access_config, system_protection_config]
        
        for config in configs:
            breaker = CircuitBreaker(config)
            self.circuit_breakers[config.name] = breaker
            
            # 添加状态变更回调
            breaker.add_state_change_callback(self._on_breaker_state_change)
    
    async def _on_breaker_state_change(self, breaker_name: str, old_state: CircuitState, 
                                     new_state: CircuitState, metrics: CircuitBreakerMetrics):
        """熔断器状态变更回调"""
        self.logger.info(f"熔断器状态变更: {breaker_name} {old_state.value} -> {new_state.value}")
        
        # 更新全局指标
        self.global_metrics[f'{breaker_name}_state_changes'] += 1
        
        if new_state == CircuitState.OPEN:
            self.global_metrics['total_circuit_breaks'] += 1
            
            # 如果是交易熔断器开启，需要特殊处理
            if breaker_name == "trading_breaker":
                await self._handle_trading_circuit_break()
    
    async def _handle_trading_circuit_break(self):
        """处理交易熔断器开启"""
        try:
            self.logger.critical("交易熔断器已开启，所有交易将被阻止")
            
            # 发送紧急通知
            # TODO: 集成通知服务
            
            # 记录紧急事件
            emergency_event = {
                'event_type': 'trading_circuit_break',
                'timestamp': datetime.now().isoformat(),
                'severity': 'critical',
                'message': '交易熔断器已开启，系统处于保护模式'
            }
            
            # TODO: 发布事件到事件总线
            
        except Exception as e:
            self.logger.error(f"处理交易熔断失败: {e}")
    
    def get_breaker(self, name: str) -> Optional[CircuitBreaker]:
        """获取指定熔断器"""
        return self.circuit_breakers.get(name)
    
    async def check_all_risk_thresholds(self, risk_metrics: Dict[str, Any]) -> Dict[str, bool]:
        """检查所有熔断器的风险阈值"""
        results = {}
        
        for name, breaker in self.circuit_breakers.items():
            try:
                triggered = await breaker.check_risk_thresholds(risk_metrics)
                results[name] = triggered
                
                if triggered:
                    self.logger.warning(f"熔断器 {name} 风险阈值触发")
                    
            except Exception as e:
                self.logger.error(f"熔断器 {name} 风险检查失败: {e}")
                results[name] = False
        
        return results
    
    async def get_system_status(self) -> Dict[str, Any]:
        """获取系统熔断状态"""
        status = {
            'timestamp': datetime.now().isoformat(),
            'total_breakers': len(self.circuit_breakers),
            'breaker_states': {},
            'global_metrics': dict(self.global_metrics),
            'system_protection_level': 'normal'
        }
        
        # 统计各状态的熔断器数量
        state_counts = defaultdict(int)
        
        for name, breaker in self.circuit_breakers.items():
            breaker_status = breaker.get_current_state()
            status['breaker_states'][name] = breaker_status
            state_counts[breaker_status['state']] += 1
        
        status['state_summary'] = dict(state_counts)
        
        # 评估系统保护级别
        open_count = state_counts.get('open', 0)
        total_count = len(self.circuit_breakers)
        
        if open_count == 0:
            status['system_protection_level'] = 'normal'
        elif open_count / total_count < 0.3:
            status['system_protection_level'] = 'partial'
        elif open_count / total_count < 0.7:
            status['system_protection_level'] = 'high'
        else:
            status['system_protection_level'] = 'critical'
        
        return status
    
    async def start_monitoring(self):
        """启动熔断器监控"""
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        self.logger.info("熔断器监控已启动")
    
    async def stop_monitoring(self):
        """停止熔断器监控"""
        self.is_monitoring = False
        
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("熔断器监控已停止")
    
    async def _monitoring_loop(self):
        """监控循环"""
        try:
            while self.is_monitoring:
                # 检查所有熔断器状态
                for name, breaker in self.circuit_breakers.items():
                    try:
                        await breaker._check_state_transition()
                    except Exception as e:
                        self.logger.error(f"熔断器 {name} 状态检查失败: {e}")
                
                # 清理过期数据
                await self._cleanup_expired_data()
                
                # 等待下次检查
                await asyncio.sleep(10)  # 每10秒检查一次
                
        except asyncio.CancelledError:
            self.logger.info("熔断器监控循环已取消")
        except Exception as e:
            self.logger.error(f"熔断器监控循环异常: {e}")
    
    async def _cleanup_expired_data(self):
        """清理过期数据"""
        try:
            current_time = datetime.now()
            retention_period = timedelta(hours=24)  # 保留24小时数据
            
            for breaker in self.circuit_breakers.values():
                # 清理过期的调用历史
                while (breaker.call_history and 
                       current_time - breaker.call_history[0]['timestamp'] > retention_period):
                    breaker.call_history.popleft()
                
                # 清理过期的失败历史
                while (breaker.failure_history and 
                       current_time - breaker.failure_history[0]['timestamp'] > retention_period):
                    breaker.failure_history.popleft()
                
                # 清理过期的状态变更记录
                breaker.metrics.state_changes = [
                    change for change in breaker.metrics.state_changes
                    if current_time - datetime.fromisoformat(change['timestamp'].replace('Z', '+00:00')) < retention_period
                ]
                
        except Exception as e:
            self.logger.error(f"清理过期数据失败: {e}")
    
    async def force_open_all(self, reason: str = "系统保护"):
        """强制开启所有熔断器"""
        self.logger.critical(f"强制开启所有熔断器: {reason}")
        
        for name, breaker in self.circuit_breakers.items():
            await breaker.force_open(f"全局保护 - {reason}")
    
    async def force_close_all(self, reason: str = "手动恢复"):
        """强制关闭所有熔断器"""
        self.logger.info(f"强制恢复所有熔断器: {reason}")
        
        for name, breaker in self.circuit_breakers.items():
            await breaker.force_close(f"全局恢复 - {reason}")
    
    async def get_breaker_statistics(self) -> Dict[str, Any]:
        """获取熔断器统计信息"""
        stats = {
            'total_breakers': len(self.circuit_breakers),
            'global_metrics': dict(self.global_metrics),
            'breaker_details': {},
            'system_summary': {}
        }
        
        # 收集各熔断器详细统计
        total_requests = 0
        total_blocks = 0
        total_failures = 0
        
        for name, breaker in self.circuit_breakers.items():
            breaker_stats = breaker.get_current_state()
            stats['breaker_details'][name] = breaker_stats
            
            metrics = breaker_stats['metrics']
            total_requests += metrics['total_requests']
            total_blocks += metrics['blocked_requests']
            total_failures += metrics['failed_requests']
        
        # 系统级汇总
        stats['system_summary'] = {
            'total_requests_all_breakers': total_requests,
            'total_blocked_requests': total_blocks,
            'total_failed_requests': total_failures,
            'overall_block_rate': total_blocks / total_requests if total_requests > 0 else 0,
            'overall_failure_rate': total_failures / total_requests if total_requests > 0 else 0
        }
        
        return stats