"""
Mock服务管理器

提供Service Layer测试所需的完整Mock服务实现：
1. 各个核心服务的Mock实现
2. 外部依赖的Mock适配器
3. 测试数据生成和管理
4. 服务间交互模拟

Author: Claude-06 (Service Layer Developer)
Created: 2025-08-28  
Version: v1.0
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List, Optional, Callable
from unittest.mock import AsyncMock, MagicMock
import json
import random


class MockServiceRegistry:
    """Mock服务注册中心"""
    
    def __init__(self):
        self._services = {}
        self._health_status = {}
    
    async def register_service(self, service_info: Dict[str, Any]) -> bool:
        """注册服务"""
        service_name = service_info['service_name']
        self._services[service_name] = service_info
        self._health_status[service_name] = 'healthy'
        return True
    
    async def unregister_service(self, service_name: str) -> bool:
        """注销服务"""
        self._services.pop(service_name, None)
        self._health_status.pop(service_name, None)
        return True
    
    async def discover_service(self, service_name: str) -> Optional[Dict[str, Any]]:
        """发现服务"""
        return self._services.get(service_name)
    
    async def get_all_services(self) -> List[Dict[str, Any]]:
        """获取所有服务"""
        return list(self._services.values())
    
    async def update_health_status(self, service_name: str, status: str):
        """更新健康状态"""
        if service_name in self._services:
            self._health_status[service_name] = status
    
    async def get_healthy_services(self) -> List[str]:
        """获取健康的服务"""
        return [
            name for name, status in self._health_status.items() 
            if status == 'healthy'
        ]


class MockEventBus:
    """Mock事件总线"""
    
    def __init__(self):
        self._subscribers = {}
        self._published_events = []
        self._event_history = []
    
    async def publish(self, event_type: str, data: Dict[str, Any], priority: int = 1):
        """发布事件"""
        event = {
            'event_id': str(uuid.uuid4()),
            'event_type': event_type,
            'data': data,
            'priority': priority,
            'timestamp': datetime.now(),
            'published_by': 'test_publisher'
        }
        
        self._published_events.append(event)
        self._event_history.append(event)
        
        # 通知订阅者
        if event_type in self._subscribers:
            for handler in self._subscribers[event_type]:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(event)
                    else:
                        handler(event)
                except Exception as e:
                    print(f"事件处理器错误: {e}")
        
        return event['event_id']
    
    async def subscribe(self, event_type: str, handler: Callable):
        """订阅事件"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        
        self._subscribers[event_type].append(handler)
        return f"sub_{uuid.uuid4().hex[:8]}"
    
    async def unsubscribe(self, subscription_id: str):
        """取消订阅"""
        # 简化实现：实际应该根据subscription_id移除特定订阅者
        return True
    
    def get_published_events(self, event_type: Optional[str] = None) -> List[Dict]:
        """获取已发布的事件"""
        if event_type:
            return [e for e in self._published_events if e['event_type'] == event_type]
        return self._published_events.copy()
    
    def clear_events(self):
        """清理事件历史"""
        self._published_events.clear()
    
    def get_subscriber_count(self, event_type: str) -> int:
        """获取订阅者数量"""
        return len(self._subscribers.get(event_type, []))


class MockRedisCache:
    """Mock Redis缓存"""
    
    def __init__(self):
        self._data = {}
        self._expiry = {}
    
    async def get(self, key: str) -> Optional[str]:
        """获取缓存值"""
        if key in self._expiry and datetime.now() > self._expiry[key]:
            # 过期清理
            self._data.pop(key, None)
            self._expiry.pop(key, None)
            return None
        
        return self._data.get(key)
    
    async def set(self, key: str, value: str, expire: Optional[int] = None) -> bool:
        """设置缓存值"""
        self._data[key] = value
        
        if expire:
            self._expiry[key] = datetime.now() + timedelta(seconds=expire)
        
        return True
    
    async def delete(self, key: str) -> bool:
        """删除缓存值"""
        deleted = key in self._data
        self._data.pop(key, None)
        self._expiry.pop(key, None)
        return deleted
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        if key in self._expiry and datetime.now() > self._expiry[key]:
            self._data.pop(key, None)
            self._expiry.pop(key, None)
            return False
        
        return key in self._data
    
    async def flushdb(self) -> bool:
        """清空数据库"""
        self._data.clear()
        self._expiry.clear()
        return True
    
    async def keys(self, pattern: str = "*") -> List[str]:
        """获取匹配的键"""
        # 简化实现：返回所有键
        return list(self._data.keys())
    
    async def ttl(self, key: str) -> int:
        """获取键的TTL"""
        if key not in self._expiry:
            return -1  # 永不过期
        
        remaining = self._expiry[key] - datetime.now()
        return max(0, int(remaining.total_seconds()))


class MockDatabase:
    """Mock数据库连接"""
    
    def __init__(self):
        self._tables = {
            'market_data': {},
            'strategies': {},
            'portfolios': {},
            'trades': {},
            'risk_metrics': {},
            'notifications': {}
        }
    
    async def execute_query(self, query: str, params: Optional[Dict] = None) -> List[Dict]:
        """执行查询"""
        # 简化的查询模拟
        if 'SELECT' in query.upper():
            if 'market_data' in query:
                return list(self._tables['market_data'].values())
            elif 'strategies' in query:
                return list(self._tables['strategies'].values())
            # 其他表类似处理
        
        return []
    
    async def execute_insert(self, table: str, data: Dict[str, Any]) -> str:
        """执行插入"""
        record_id = str(uuid.uuid4())
        
        if table not in self._tables:
            self._tables[table] = {}
        
        record = {
            'id': record_id,
            'created_at': datetime.now(),
            **data
        }
        
        self._tables[table][record_id] = record
        return record_id
    
    async def execute_update(self, table: str, record_id: str, data: Dict[str, Any]) -> bool:
        """执行更新"""
        if table in self._tables and record_id in self._tables[table]:
            self._tables[table][record_id].update({
                **data,
                'updated_at': datetime.now()
            })
            return True
        return False
    
    async def execute_delete(self, table: str, record_id: str) -> bool:
        """执行删除"""
        if table in self._tables and record_id in self._tables[table]:
            del self._tables[table][record_id]
            return True
        return False
    
    async def get_table_count(self, table: str) -> int:
        """获取表记录数"""
        return len(self._tables.get(table, {}))
    
    async def clear_table(self, table: str):
        """清空表"""
        if table in self._tables:
            self._tables[table].clear()


class MockExternalDataProvider:
    """Mock外部数据提供商"""
    
    def __init__(self, provider_name: str = "test_provider"):
        self.provider_name = provider_name
        self._data_cache = {}
        self._request_count = 0
        self._error_rate = 0.0  # 错误率模拟
    
    async def fetch_real_time_data(self, symbol: str) -> Dict[str, Any]:
        """获取实时数据"""
        self._request_count += 1
        
        # 模拟错误
        if random.random() < self._error_rate:
            raise Exception(f"{self.provider_name}数据源临时不可用")
        
        # 模拟网络延迟
        await asyncio.sleep(random.uniform(0.01, 0.05))
        
        return {
            'symbol': symbol,
            'price': Decimal(str(10.00 + random.uniform(-0.5, 0.5))),
            'volume': random.randint(800000, 1200000),
            'timestamp': datetime.now(),
            'source': self.provider_name
        }
    
    async def fetch_historical_data(
        self, 
        symbol: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """获取历史数据"""
        self._request_count += 1
        
        # 模拟错误
        if random.random() < self._error_rate:
            raise Exception(f"{self.provider_name}历史数据服务异常")
        
        # 生成模拟历史数据
        data = []
        current_date = start_date
        base_price = Decimal('10.00')
        
        while current_date <= end_date:
            change = Decimal(str(random.uniform(-0.05, 0.05)))
            price = base_price * (1 + change)
            
            data.append({
                'symbol': symbol,
                'date': current_date,
                'open': base_price,
                'high': max(base_price, price) * Decimal('1.02'),
                'low': min(base_price, price) * Decimal('0.98'),
                'close': price,
                'volume': random.randint(500000, 1500000),
                'source': self.provider_name
            })
            
            base_price = price
            current_date += timedelta(days=1)
        
        return data
    
    def set_error_rate(self, error_rate: float):
        """设置错误率"""
        self._error_rate = max(0.0, min(1.0, error_rate))
    
    def get_request_count(self) -> int:
        """获取请求次数"""
        return self._request_count
    
    def reset_stats(self):
        """重置统计"""
        self._request_count = 0


class MockWorkflowEngine:
    """Mock工作流引擎"""
    
    def __init__(self):
        self._workflows = {}
        self._running_workflows = {}
    
    async def register_workflow(self, workflow_id: str, workflow_definition: Dict[str, Any]):
        """注册工作流"""
        self._workflows[workflow_id] = workflow_definition
    
    async def start_workflow(self, workflow_id: str, input_data: Dict[str, Any]) -> str:
        """启动工作流"""
        if workflow_id not in self._workflows:
            raise ValueError(f"工作流不存在: {workflow_id}")
        
        instance_id = str(uuid.uuid4())
        self._running_workflows[instance_id] = {
            'workflow_id': workflow_id,
            'status': 'running',
            'input_data': input_data,
            'started_at': datetime.now(),
            'current_step': 0
        }
        
        return instance_id
    
    async def get_workflow_status(self, instance_id: str) -> Dict[str, Any]:
        """获取工作流状态"""
        return self._running_workflows.get(instance_id, {})
    
    async def complete_workflow(self, instance_id: str, result: Dict[str, Any]):
        """完成工作流"""
        if instance_id in self._running_workflows:
            self._running_workflows[instance_id].update({
                'status': 'completed',
                'result': result,
                'completed_at': datetime.now()
            })


class MockTradingAdapter:
    """Mock交易适配器"""
    
    def __init__(self):
        self._orders = {}
        self._positions = {}
        self._account_info = {
            'account_id': '8886163456',
            'total_assets': Decimal('1000000.00'),
            'available_cash': Decimal('500000.00'),
            'frozen_cash': Decimal('0.00'),
            'market_value': Decimal('500000.00')
        }
    
    async def place_order(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        """下单"""
        order_id = str(uuid.uuid4())
        
        order = {
            'order_id': order_id,
            'symbol': order_data['symbol'],
            'side': order_data['side'],
            'quantity': order_data['quantity'],
            'price': order_data.get('price'),
            'order_type': order_data.get('order_type', 'LIMIT'),
            'status': 'ACCEPTED',
            'created_at': datetime.now(),
            'broker_order_id': f"broker_{order_id[:8]}"
        }
        
        self._orders[order_id] = order
        
        # 模拟异步成交
        asyncio.create_task(self._simulate_order_execution(order_id))
        
        return {
            'order_id': order_id,
            'status': 'ACCEPTED',
            'broker_order_id': order['broker_order_id']
        }
    
    async def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if order_id in self._orders:
            order = self._orders[order_id]
            if order['status'] in ['ACCEPTED', 'PARTIAL_FILLED']:
                order['status'] = 'CANCELLED'
                order['cancelled_at'] = datetime.now()
                return True
        return False
    
    async def get_order_status(self, order_id: str) -> Dict[str, Any]:
        """查询订单状态"""
        return self._orders.get(order_id, {})
    
    async def get_positions(self) -> List[Dict[str, Any]]:
        """获取持仓"""
        return list(self._positions.values())
    
    async def get_account_info(self) -> Dict[str, Any]:
        """获取账户信息"""
        return self._account_info.copy()
    
    async def _simulate_order_execution(self, order_id: str):
        """模拟订单执行"""
        await asyncio.sleep(random.uniform(0.1, 2.0))  # 模拟执行延迟
        
        if order_id in self._orders:
            order = self._orders[order_id]
            
            # 90%概率成交
            if random.random() < 0.9:
                order['status'] = 'FILLED'
                order['filled_quantity'] = order['quantity']
                order['filled_price'] = order.get('price', Decimal('10.20'))
                order['filled_at'] = datetime.now()
                
                # 更新持仓
                self._update_position(order)
            else:
                order['status'] = 'REJECTED'
                order['reject_reason'] = '市场流动性不足'
    
    def _update_position(self, order: Dict[str, Any]):
        """更新持仓"""
        symbol = order['symbol']
        
        if symbol not in self._positions:
            self._positions[symbol] = {
                'symbol': symbol,
                'quantity': 0,
                'avg_cost': Decimal('0.00'),
                'market_value': Decimal('0.00'),
                'unrealized_pnl': Decimal('0.00')
            }
        
        position = self._positions[symbol]
        
        if order['side'] == 'BUY':
            new_quantity = position['quantity'] + order['quantity']
            total_cost = (position['avg_cost'] * position['quantity'] + 
                         order['filled_price'] * order['quantity'])
            position['avg_cost'] = total_cost / new_quantity if new_quantity > 0 else Decimal('0.00')
            position['quantity'] = new_quantity
        elif order['side'] == 'SELL':
            position['quantity'] -= order['quantity']
            
        # 更新市值（使用当前价格）
        current_price = order['filled_price']
        position['market_value'] = current_price * position['quantity']
        position['unrealized_pnl'] = (current_price - position['avg_cost']) * position['quantity']


class MockRiskCalculator:
    """Mock风险计算器"""
    
    def __init__(self):
        self._risk_models = {}
    
    async def calculate_var(
        self, 
        portfolio_data: Dict[str, Any],
        confidence: float = 0.95,
        horizon: int = 1,
        method: str = 'historical'
    ) -> Dict[str, Any]:
        """计算VaR"""
        portfolio_value = portfolio_data.get('total_value', Decimal('1000000'))
        
        # 根据方法计算不同的VaR
        if method == 'historical':
            var_rate = Decimal('0.02')  # 2%
        elif method == 'parametric':
            var_rate = Decimal('0.018') # 1.8%
        elif method == 'monte_carlo':
            var_rate = Decimal('0.022') # 2.2%
        else:
            var_rate = Decimal('0.02')
        
        var_amount = portfolio_value * var_rate
        cvar_amount = var_amount * Decimal('1.3')  # CVaR通常比VaR高30%
        
        return {
            'var_1d': var_amount,
            'cvar_1d': cvar_amount,
            'confidence': confidence,
            'horizon_days': horizon,
            'method': method,
            'portfolio_value': portfolio_value,
            'calculated_at': datetime.now()
        }
    
    async def calculate_component_var(self, positions: List[Dict]) -> Dict[str, Any]:
        """计算成分VaR"""
        component_vars = {}
        
        for position in positions:
            symbol = position['symbol']
            position_value = position.get('market_value', Decimal('100000'))
            component_var = position_value * Decimal('0.025')  # 2.5%
            
            component_vars[symbol] = {
                'var': component_var,
                'contribution_pct': float(component_var / position_value),
                'position_value': position_value
            }
        
        return {
            'components': component_vars,
            'calculated_at': datetime.now()
        }
    
    async def stress_test(self, portfolio_data: Dict, scenarios: List[Dict]) -> Dict[str, Any]:
        """压力测试"""
        results = {}
        
        for i, scenario in enumerate(scenarios):
            scenario_name = scenario.get('name', f'scenario_{i+1}')
            portfolio_value = portfolio_data.get('total_value', Decimal('1000000'))
            
            # 模拟不同市场情景下的损失
            market_shock = scenario.get('market_shock', -0.1)  # 默认-10%
            potential_loss = portfolio_value * Decimal(str(abs(market_shock)))
            
            results[scenario_name] = {
                'potential_loss': potential_loss,
                'return_rate': Decimal(str(market_shock)),
                'probability': scenario.get('probability', 0.05),
                'scenario_description': scenario.get('description', '市场压力情景')
            }
        
        return {
            'stress_test_results': results,
            'worst_case_loss': max(r['potential_loss'] for r in results.values()),
            'calculated_at': datetime.now()
        }


class MockNotificationProvider:
    """Mock通知提供商"""
    
    def __init__(self, provider_type: str = "email"):
        self.provider_type = provider_type
        self._sent_notifications = []
        self._delivery_success_rate = 0.95
    
    async def send_notification(self, notification_data: Dict[str, Any]) -> bool:
        """发送通知"""
        # 模拟发送延迟
        await asyncio.sleep(random.uniform(0.1, 0.5))
        
        notification = {
            'notification_id': str(uuid.uuid4()),
            'provider_type': self.provider_type,
            'recipient': notification_data.get('recipient'),
            'subject': notification_data.get('subject'),
            'content': notification_data.get('content'),
            'priority': notification_data.get('priority', 'normal'),
            'sent_at': datetime.now(),
            'delivery_status': 'sent'
        }
        
        # 模拟发送成功率
        if random.random() < self._delivery_success_rate:
            notification['delivery_status'] = 'delivered'
            notification['delivered_at'] = datetime.now()
        else:
            notification['delivery_status'] = 'failed'
            notification['error_reason'] = '发送失败'
        
        self._sent_notifications.append(notification)
        
        return notification['delivery_status'] == 'delivered'
    
    async def get_delivery_status(self, notification_id: str) -> Dict[str, Any]:
        """获取发送状态"""
        for notification in self._sent_notifications:
            if notification['notification_id'] == notification_id:
                return notification
        return {}
    
    def get_sent_notifications(self) -> List[Dict]:
        """获取已发送通知列表"""
        return self._sent_notifications.copy()
    
    def clear_notifications(self):
        """清空通知记录"""
        self._sent_notifications.clear()
    
    def set_delivery_success_rate(self, rate: float):
        """设置发送成功率"""
        self._delivery_success_rate = max(0.0, min(1.0, rate))


class ServiceMockFactory:
    """服务Mock工厂"""
    
    @staticmethod
    def create_full_service_environment() -> Dict[str, Any]:
        """创建完整的Mock服务环境"""
        return {
            'service_registry': MockServiceRegistry(),
            'event_bus': MockEventBus(),
            'redis_cache': MockRedisCache(),
            'database': MockDatabase(),
            'external_data_providers': [
                MockExternalDataProvider("tushare"),
                MockExternalDataProvider("akshare"),
                MockExternalDataProvider("qmt")
            ],
            'trading_adapter': MockTradingAdapter(),
            'risk_calculator': MockRiskCalculator(),
            'notification_providers': [
                MockNotificationProvider("email"),
                MockNotificationProvider("sms"),
                MockNotificationProvider("webhook")
            ]
        }
    
    @staticmethod
    def create_error_prone_environment() -> Dict[str, Any]:
        """创建易出错的Mock环境（用于容错测试）"""
        env = ServiceMockFactory.create_full_service_environment()
        
        # 设置高错误率
        for provider in env['external_data_providers']:
            provider.set_error_rate(0.3)  # 30%错误率
        
        for provider in env['notification_providers']:
            provider.set_delivery_success_rate(0.7)  # 70%成功率
        
        return env
    
    @staticmethod
    def create_high_performance_environment() -> Dict[str, Any]:
        """创建高性能Mock环境（用于性能测试）"""
        env = ServiceMockFactory.create_full_service_environment()
        
        # 设置最优性能参数
        for provider in env['external_data_providers']:
            provider.set_error_rate(0.01)  # 1%错误率
        
        return env


# 全局Mock环境管理器
class MockEnvironmentManager:
    """Mock环境管理器"""
    
    def __init__(self):
        self._environments = {}
    
    async def create_environment(self, env_name: str, env_type: str = "standard") -> Dict[str, Any]:
        """创建Mock环境"""
        if env_type == "error_prone":
            env = ServiceMockFactory.create_error_prone_environment()
        elif env_type == "high_performance":
            env = ServiceMockFactory.create_high_performance_environment()
        else:
            env = ServiceMockFactory.create_full_service_environment()
        
        self._environments[env_name] = env
        return env
    
    async def get_environment(self, env_name: str) -> Optional[Dict[str, Any]]:
        """获取Mock环境"""
        return self._environments.get(env_name)
    
    async def cleanup_environment(self, env_name: str):
        """清理Mock环境"""
        if env_name in self._environments:
            env = self._environments[env_name]
            
            # 清理各个组件
            if 'redis_cache' in env:
                await env['redis_cache'].flushdb()
            
            if 'database' in env:
                for table in env['database']._tables:
                    await env['database'].clear_table(table)
            
            del self._environments[env_name]
    
    async def cleanup_all_environments(self):
        """清理所有Mock环境"""
        env_names = list(self._environments.keys())
        for env_name in env_names:
            await self.cleanup_environment(env_name)


# 全局Mock环境实例
mock_env_manager = MockEnvironmentManager()