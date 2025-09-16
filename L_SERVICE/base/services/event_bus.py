"""
事件总线实现

提供高性能的异步事件发布订阅机制，支持：
1. 事件异步发布和批量处理
2. 灵活的订阅管理和过滤
3. 事件持久化和历史查询
4. 事件重放和故障恢复
5. 性能监控和指标收集
"""

import asyncio
import json
import logging
from collections import defaultdict
from typing import Dict, List, Set, Optional, Callable, Any
from datetime import datetime, timedelta
import uuid

from L_SERVICE.base.interfaces.event_interface import (
    IEventBus, Event, EventType, EventPriority, EventHandler, AsyncEventHandler
)
from L_SERVICE.base.models.event_models import EventSubscription, EventProcessingResult


class EventProcessingError(Exception):
    """事件处理异常"""
    pass


class EventBus(IEventBus):
    """事件总线实现
    
    基于asyncio的高性能事件总线，支持：
    - 异步事件发布和订阅
    - 事件过滤和路由
    - 事件持久化和重放
    - 性能监控和错误处理
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        
        # 订阅管理
        self.subscriptions: Dict[str, EventSubscription] = {}
        self.handlers: Dict[EventType, List[Dict]] = defaultdict(list)
        
        # 事件队列和处理
        self.event_queue: asyncio.Queue = asyncio.Queue(maxsize=10000)
        self.dead_letter_queue: List[Event] = []
        self.processing_tasks: Set[asyncio.Task] = set()
        
        # 事件持久化
        self.persistence_enabled = self.config.get('persistence_enabled', True)
        self.event_history: List[Event] = []  # 简化实现，实际应使用外部存储
        self.max_history_size = self.config.get('max_history_size', 100000)
        
        # 性能监控
        self.metrics = {
            'total_published': 0,
            'total_processed': 0,
            'failed_events': 0,
            'active_subscriptions': 0,
            'avg_processing_time': 0.0,
            'queue_depth': 0
        }
        
        # 配置
        self.batch_size = self.config.get('batch_size', 100)
        self.worker_count = self.config.get('worker_count', 4)
        self.max_retries = self.config.get('max_retries', 3)
        
        self.logger = logging.getLogger(f"{__name__}.EventBus")
        self._running = False
    
    async def initialize(self) -> None:
        """初始化事件总线"""
        self.logger.info("Initializing EventBus...")
        
        # 启动事件处理器
        for i in range(self.worker_count):
            worker = asyncio.create_task(self._event_processor_worker(f"worker-{i}"))
            self.processing_tasks.add(worker)
        
        # 启动批量处理器
        batch_processor = asyncio.create_task(self._batch_processor())
        self.processing_tasks.add(batch_processor)
        
        # 启动死信处理器
        dlq_processor = asyncio.create_task(self._dead_letter_processor())
        self.processing_tasks.add(dlq_processor)
        
        self._running = True
        self.logger.info("EventBus initialized with {} workers".format(self.worker_count))
    
    async def shutdown(self) -> None:
        """关闭事件总线"""
        self.logger.info("Shutting down EventBus...")
        self._running = False
        
        # 等待队列清空
        while not self.event_queue.empty():
            await asyncio.sleep(0.1)
        
        # 取消处理任务
        for task in self.processing_tasks:
            task.cancel()
        
        # 等待任务完成
        if self.processing_tasks:
            await asyncio.gather(*self.processing_tasks, return_exceptions=True)
        
        self.logger.info("EventBus shutdown complete")
    
    async def publish(self, event: Event) -> bool:
        """发布单个事件"""
        try:
            # 验证事件
            if not event.type:
                raise ValueError("Event type is required")
            
            # 设置事件ID和时间戳
            if not event.id:
                event.id = str(uuid.uuid4())
            if not event.timestamp:
                event.timestamp = datetime.now()
            
            # 添加到队列
            await self.event_queue.put(event)
            
            # 更新指标
            self.metrics['total_published'] += 1
            self.metrics['queue_depth'] = self.event_queue.qsize()
            
            # 持久化事件
            if self.persistence_enabled:
                await self._persist_event(event)
            
            self.logger.debug(f"Published event: {event.type} from {event.source_service}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to publish event: {e}")
            return False
    
    async def publish_batch(self, events: List[Event]) -> int:
        """批量发布事件"""
        successful_count = 0
        
        for event in events:
            success = await self.publish(event)
            if success:
                successful_count += 1
        
        self.logger.info(f"Batch published: {successful_count}/{len(events)} events")
        return successful_count
    
    async def subscribe(self, event_type: EventType, handler: AsyncEventHandler,
                       filter_func: Optional[Callable[[Event], bool]] = None) -> str:
        """订阅事件"""
        subscription_id = str(uuid.uuid4())
        
        # 创建订阅记录
        subscription = EventSubscription(
            subscription_id=subscription_id,
            subscriber_service="unknown",  # 实际应从调用上下文获取
            event_types=[event_type],
            handler_method=handler.__name__ if hasattr(handler, '__name__') else "unknown"
        )
        
        self.subscriptions[subscription_id] = subscription
        
        # 注册处理器
        handler_info = {
            'subscription_id': subscription_id,
            'handler': handler,
            'filter_func': filter_func,
            'created_at': datetime.now()
        }
        
        self.handlers[event_type].append(handler_info)
        self.metrics['active_subscriptions'] += 1
        
        self.logger.info(f"Subscribed to {event_type} with ID: {subscription_id}")
        return subscription_id
    
    async def unsubscribe(self, subscription_id: str) -> bool:
        """取消订阅"""
        try:
            if subscription_id not in self.subscriptions:
                return False
            
            subscription = self.subscriptions[subscription_id]
            
            # 从处理器中移除
            for event_type in subscription.event_types:
                self.handlers[event_type] = [
                    handler for handler in self.handlers[event_type]
                    if handler['subscription_id'] != subscription_id
                ]
            
            # 删除订阅记录
            del self.subscriptions[subscription_id]
            self.metrics['active_subscriptions'] -= 1
            
            self.logger.info(f"Unsubscribed: {subscription_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to unsubscribe {subscription_id}: {e}")
            return False
    
    async def get_event_history(self, event_type: EventType,
                              start_time: datetime,
                              end_time: datetime,
                              limit: int = 1000) -> List[Event]:
        """获取事件历史"""
        filtered_events = [
            event for event in self.event_history
            if (event.type == event_type and
                start_time <= event.timestamp <= end_time)
        ]
        
        # 按时间排序并限制数量
        filtered_events.sort(key=lambda e: e.timestamp, reverse=True)
        return filtered_events[:limit]
    
    async def replay_events(self, event_ids: List[str]) -> int:
        """重放事件"""
        replayed_count = 0
        
        for event_id in event_ids:
            event = next((e for e in self.event_history if e.id == event_id), None)
            if event:
                # 重置事件信息
                event.id = str(uuid.uuid4())
                event.timestamp = datetime.now()
                event.retry_count = 0
                
                success = await self.publish(event)
                if success:
                    replayed_count += 1
        
        self.logger.info(f"Replayed {replayed_count}/{len(event_ids)} events")
        return replayed_count
    
    # 内部处理方法
    
    async def _event_processor_worker(self, worker_name: str) -> None:
        """事件处理器工作进程"""
        self.logger.info(f"Event processor {worker_name} started")
        
        while self._running:
            try:
                # 从队列获取事件
                event = await asyncio.wait_for(
                    self.event_queue.get(),
                    timeout=1.0
                )
                
                # 处理事件
                await self._process_single_event(event)
                self.event_queue.task_done()
                
            except asyncio.TimeoutError:
                # 超时继续下一次循环
                continue
            except Exception as e:
                self.logger.error(f"Event processor {worker_name} error: {e}")
                await asyncio.sleep(1)
    
    async def _process_single_event(self, event: Event) -> None:
        """处理单个事件"""
        start_time = time.time()
        
        try:
            # 检查事件是否过期
            if event.is_expired:
                self.logger.warning(f"Event {event.id} has expired, skipping")
                return
            
            # 获取订阅的处理器
            handlers = self.handlers.get(event.type, [])
            if not handlers:
                self.logger.debug(f"No handlers for event type: {event.type}")
                return
            
            # 并行处理所有订阅者
            processing_tasks = []
            for handler_info in handlers:
                task = asyncio.create_task(
                    self._execute_handler(event, handler_info)
                )
                processing_tasks.append(task)
            
            # 等待所有处理器完成
            if processing_tasks:
                results = await asyncio.gather(*processing_tasks, return_exceptions=True)
                
                # 统计处理结果
                success_count = sum(1 for r in results if not isinstance(r, Exception))
                self.metrics['total_processed'] += success_count
                
                if success_count < len(results):
                    self.metrics['failed_events'] += (len(results) - success_count)
            
        except Exception as e:
            self.logger.error(f"Failed to process event {event.id}: {e}")
            await self._handle_failed_event(event, str(e))
        finally:
            # 更新处理时间统计
            processing_time = (time.time() - start_time) * 1000
            current_avg = self.metrics['avg_processing_time']
            total_processed = self.metrics['total_processed']
            
            if total_processed > 0:
                self.metrics['avg_processing_time'] = (
                    (current_avg * (total_processed - 1) + processing_time) / total_processed
                )
    
    async def _execute_handler(self, event: Event, handler_info: Dict) -> None:
        """执行事件处理器"""
        subscription_id = handler_info['subscription_id']
        handler = handler_info['handler']
        filter_func = handler_info.get('filter_func')
        
        try:
            # 应用过滤器
            if filter_func and not filter_func(event):
                return
            
            # 执行处理器
            await handler(event)
            
            # 更新订阅统计
            if subscription_id in self.subscriptions:
                subscription = self.subscriptions[subscription_id]
                subscription.processed_count += 1
                subscription.last_processed = datetime.now()
                
        except Exception as e:
            # 更新错误统计
            if subscription_id in self.subscriptions:
                subscription = self.subscriptions[subscription_id]
                subscription.error_count += 1
            
            self.logger.error(f"Handler execution failed for {subscription_id}: {e}")
            raise
    
    async def _handle_failed_event(self, event: Event, error_message: str) -> None:
        """处理失败的事件"""
        event.retry_count += 1
        
        if event.can_retry:
            # 重新放入队列
            await asyncio.sleep(event.retry_count)  # 指数退避
            await self.event_queue.put(event)
            self.logger.info(f"Retrying event {event.id} (attempt {event.retry_count})")
        else:
            # 放入死信队列
            self.dead_letter_queue.append(event)
            self.logger.warning(f"Event {event.id} moved to dead letter queue after {event.retry_count} retries")
    
    async def _persist_event(self, event: Event) -> None:
        """持久化事件"""
        try:
            # 添加到历史记录
            self.event_history.append(event)
            
            # 清理旧事件（保持历史大小限制）
            if len(self.event_history) > self.max_history_size:
                self.event_history = self.event_history[-self.max_history_size:]
                
        except Exception as e:
            self.logger.error(f"Failed to persist event {event.id}: {e}")
    
    async def _batch_processor(self) -> None:
        """批量事件处理器"""
        while self._running:
            try:
                # 收集批量事件
                batch_events = []
                batch_start = time.time()
                
                while len(batch_events) < self.batch_size and time.time() - batch_start < 1.0:
                    try:
                        event = await asyncio.wait_for(self.event_queue.get(), timeout=0.1)
                        batch_events.append(event)
                    except asyncio.TimeoutError:
                        break
                
                # 处理批量事件
                if batch_events:
                    await self._process_event_batch(batch_events)
                    
                    # 标记任务完成
                    for _ in batch_events:
                        self.event_queue.task_done()
                
                await asyncio.sleep(0.01)  # 短暂休眠
                
            except Exception as e:
                self.logger.error(f"Batch processor error: {e}")
                await asyncio.sleep(1)
    
    async def _process_event_batch(self, events: List[Event]) -> None:
        """处理事件批次"""
        # 按事件类型分组
        events_by_type = defaultdict(list)
        for event in events:
            events_by_type[event.type].append(event)
        
        # 为每个事件类型启动处理任务
        processing_tasks = []
        for event_type, type_events in events_by_type.items():
            task = asyncio.create_task(
                self._process_events_of_type(event_type, type_events)
            )
            processing_tasks.append(task)
        
        # 等待所有批次处理完成
        if processing_tasks:
            await asyncio.gather(*processing_tasks, return_exceptions=True)
    
    async def _process_events_of_type(self, event_type: EventType, events: List[Event]) -> None:
        """处理同类型事件批次"""
        handlers = self.handlers.get(event_type, [])
        if not handlers:
            return
        
        # 为每个处理器启动任务
        handler_tasks = []
        for handler_info in handlers:
            for event in events:
                task = asyncio.create_task(
                    self._execute_handler(event, handler_info)
                )
                handler_tasks.append(task)
        
        # 并行执行所有处理器
        if handler_tasks:
            await asyncio.gather(*handler_tasks, return_exceptions=True)
    
    async def _dead_letter_processor(self) -> None:
        """死信队列处理器"""
        while self._running:
            try:
                if self.dead_letter_queue:
                    # 定期清理老旧的死信事件
                    cutoff_time = datetime.now() - timedelta(hours=24)
                    self.dead_letter_queue = [
                        event for event in self.dead_letter_queue
                        if event.timestamp > cutoff_time
                    ]
                    
                    self.logger.info(f"Dead letter queue size: {len(self.dead_letter_queue)}")
                
                await asyncio.sleep(300)  # 5分钟检查一次
                
            except Exception as e:
                self.logger.error(f"Dead letter processor error: {e}")
                await asyncio.sleep(60)
    
    def get_subscription_stats(self) -> Dict[str, Any]:
        """获取订阅统计"""
        stats = {
            'total_subscriptions': len(self.subscriptions),
            'active_subscriptions': len([s for s in self.subscriptions.values() if s.is_active]),
            'subscriptions_by_type': defaultdict(int),
            'total_processed': sum(s.processed_count for s in self.subscriptions.values()),
            'total_errors': sum(s.error_count for s in self.subscriptions.values())
        }
        
        for subscription in self.subscriptions.values():
            for event_type in subscription.event_types:
                stats['subscriptions_by_type'][event_type] += 1
        
        return stats
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """获取队列统计"""
        return {
            'queue_size': self.event_queue.qsize(),
            'max_queue_size': self.event_queue.maxsize,
            'dead_letter_count': len(self.dead_letter_queue),
            'worker_count': self.worker_count,
            'running_workers': len([t for t in self.processing_tasks if not t.done()])
        }
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        return {
            **self.metrics,
            'subscription_stats': self.get_subscription_stats(),
            'queue_stats': self.get_queue_stats(),
            'timestamp': datetime.now()
        }


class EventProcessor:
    """事件处理器辅助类"""
    
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self.logger = logging.getLogger(f"{__name__}.EventProcessor")
    
    async def process_trading_event(self, event: Event) -> None:
        """处理交易事件"""
        self.logger.info(f"Processing trading event: {event.type}")
        # 具体业务逻辑由子类实现
    
    async def process_risk_event(self, event: Event) -> None:
        """处理风险事件"""
        self.logger.info(f"Processing risk event: {event.type}")
        # 具体业务逻辑由子类实现
    
    async def process_data_event(self, event: Event) -> None:
        """处理数据事件"""
        self.logger.info(f"Processing data event: {event.type}")
        # 具体业务逻辑由子类实现