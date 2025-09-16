> 本文已合并至 vNext：../../docs_vnext/06_工作流/WORKFLOW_GUIDE.md

# 🔄 Claude 工作流指南

**版本**: v1.0  
**更新**: 2025-09-01  
**用途**: Claude开发流程标准化指南  

## 🎯 核心工作流程

### 1. 任务接收阶段 (5分钟)
```yaml
步骤:
  1. 读取 CLAUDE_MAIN.md 了解当前状态
  2. 确认具体任务要求和优先级  
  3. 检查 PROJECT_TREE.md 相关模块信息
  4. 更新当前工作状态到主控台

关键检查:
  - 是否有相关历史经验可复用？
  - 当前任务是否与其他工作冲突？
  - 需要读取哪些详细文档？
```

### 2. 任务执行阶段

#### 🚀 新功能开发流程
```yaml
标准流程:
  1. 检查现有代码模式 (Read相关文件)
  2. 查看模块设计标准 (PROJECT_TREE.md)
  3. 实施开发 (按DRY原则)
  4. 更新项目树状态
  5. 记录经验和问题到archive/

避免问题:
  - 不要重复已有功能实现
  - 严格遵循架构层级依赖
  - 及时记录踩坑经验
```

#### 🔧 问题解决流程  
```yaml
标准流程:
  1. 查询archive/是否有类似问题解决方案
  2. 分析问题根本原因
  3. 制定解决方案(最多3次尝试)
  4. 实施解决方案
  5. 验证效果并记录经验

三次规则:
  - 第1次: 直接尝试最可能的解决方案
  - 第2次: 分析失败原因，调整策略  
  - 第3次: 重新审视问题定义，可能需要改变方向
  - 第3次后: 暂停并重新评估整个方法
```

#### 📝 文档维护流程 (基于分层记录策略v2.0)
```yaml
分层记录标准流程:
  1. 确认记录类型: 单文件分析 vs 跨文件问题
  2. 选择记录层级:
     - detailed_tracking/ : 单文件深度技术分析
     - cross_file_issues/ : 系统性问题统一解决
  3. 使用标准模板格式 (见LAYERED_RECORDING_STRATEGY.md)
  4. 建立双向关联链接
  5. 执行质量检查和一致性验证

文档创建原则 (多专家决策优化):
  - 完全无侵入式: 原文件绝不修改，状态记录在独立workspace
  - 分层职责清晰: 避免信息重复，单一职责原则
  - 智能关联管理: 通过链接建立信息关联，不重复记录
  - 标准模板执行: 使用验证的模板确保质量一致性
  - 质量保证机制: 自动化检查+人工审核+定期维护
```

### 3. 任务完成阶段 (5分钟)
```yaml
标准检查:
  1. 验证任务目标是否完全达成
  2. 更新 CLAUDE_MAIN.md 状态
  3. 记录关键经验到相应档案
  4. 确认是否影响其他模块
  5. 准备工作交接信息

质量门控:
  - 代码是否通过基本质量检查？
  - 文档是否更新完整？
  - 是否有新的经验需要记录？
  - 下个任务的前置条件是否满足？
```

## 🧠 决策辅助系统 (集成多专家决策系统v3.0)

### 多专家决策系统流程
```yaml
专家角色池 (动态选择3-8位专家):
  量化交易专业角色:
    - 💹 首席量化师: CZSC理论应用+策略逻辑验证
    - 🔒 交易安全专家: QMT API安全+实盘风险控制  
    - ⚖️ 金融合规官: A股监管合规+程序化交易报备
    
  系统技术角色:
    - 🏗️ 量化架构师: 三层DRY架构+四层存储优化
    - 💻 高级开发者: Python量化库使用+性能安全考虑
    - 🧪 量化测试工程师: 策略回测设计+质量保证
    - 📊 量化数据工程师: 数据获取处理+四层存储优化
    
  综合管理角色:  
    - 🎯 项目协调员: 项目进度管理+资源分配优化
    - 🔧 量化运维工程师: 系统部署+实时监控告警
    - 🔐 安全专家: 系统安全架构+数据隐私保护
    - 🤖 AI智能体专家: Claude Code优化+AI协作效率

决策触发条件 (强制执行):
  - 单个文件重构完成 → 必须多专家审核
  - 模块功能实现完成 → 必须多专家审核
  - 接口设计变更 → 必须多专家审核
  - 技术栈选择 → 必须多专家审核  
  - 架构设计决策 → 必须多专家审核

标准审核流程:
  第一阶段: 设计审核 (开发前)
    - 架构设计合理性评估
    - DRY原则符合性检查
    - 接口设计标准化验证
    
  第二阶段: 实现审核 (开发中)  
    - 代码质量和规范符合性
    - 类型注解完整性验证
    - 错误处理机制审核
    
  第三阶段: 集成审核 (开发后)
    - 模块集成测试验证
    - 接口兼容性测试
    - 性能基准测试
```

### 技术选择决策框架 (多专家优化版)
```yaml
评估维度 (多专家权重分配):
  - 量化专业维度 (40%): 策略有效性+数据依赖性+计算复杂度
  - 技术实现维度 (25%): 技术债务+性能影响+安全风险  
  - 业务价值维度 (20%): ROI分析+竞争优势+合规性
  - 风险控制维度 (10%): 系统风险+操作风险+市场风险
  - 时间成本维度 (5%): 开发时间+部署时间+学习成本

决策标准 (专家评分):
  - 综合得分≥8.5: 立即实施
  - 综合得分7.0-8.4: 条件实施，需优化后执行
  - 综合得分<7.0: 暂不实施，需重新设计
  - 任何维度风险评级为High: 直接否决
  - 总分<7.0: 暂不采用，重新设计
```

### 问题分类处理
```yaml
P0-Critical: 系统宕机、数据丢失
  处理: 立即暂停其他工作，全力解决
  时限: 30分钟内开始处理

P1-High: 功能异常、性能严重下降  
  处理: 2小时内开始处理
  时限: 当天完成

P2-Medium: 优化改进、非关键功能
  处理: 3天内安排处理
  时限: 一周内完成

P3-Low: 文档完善、代码清理
  处理: 计划内安排
  时限: 月度清理
```

## ⚡ 效率优化技巧

### Claude工具使用最佳实践
```yaml
批量操作:
  - 多个相关文件同时读取 (Read tool)
  - 并行执行独立命令 (Bash tool)
  - 一次性完成相关修改 (MultiEdit tool)

状态管理:
  - 使用 CLAUDE_MAIN.md 追踪进度，避免重复确认
  - 及时更新状态，支持跨对话协作
  - 记录决策原因，避免重复讨论

信息复用:
  - 优先查询archive/已有解决方案
  - 复用成功的代码模式和配置
  - 学习项目现有约定，保持一致性
```

### 详细"怎么做"方法库

#### 🏪 市场数据服务实施方法

**METHOD-MARKET-DATA-001: 多数据源智能切换机制**:
```python
# 多数据源管理器实现
from abc import ABC, abstractmethod
from enum import Enum
import asyncio
import logging
from typing import Dict, List, Any, Optional

class DataSourceStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded" 
    FAILED = "failed"

class DataSourceAdapter(ABC):
    """数据源适配器基类"""
    
    @abstractmethod
    async def get_stock_data(self, symbol: str) -> Dict[str, Any]:
        pass
        
    @abstractmethod
    async def health_check(self) -> bool:
        pass

class AKShareAdapter(DataSourceAdapter):
    """AKShare数据源适配器"""
    
    def __init__(self):
        self.name = "akshare"
        self.priority = 1  # 主数据源
        
    async def get_stock_data(self, symbol: str) -> Dict[str, Any]:
        try:
            import akshare as ak
            df = ak.stock_zh_a_hist(symbol=symbol.replace('.SZ', '').replace('.SH', ''), 
                                    period="daily", start_date="2024-01-01")
            return df.to_dict('records')
        except Exception as e:
            logging.error(f"AKShare获取数据失败: {e}")
            raise

class TushareAdapter(DataSourceAdapter):
    """Tushare数据源适配器"""
    
    def __init__(self, token: str):
        self.name = "tushare"
        self.priority = 2  # 备用数据源
        self.token = token
        
    async def get_stock_data(self, symbol: str) -> Dict[str, Any]:
        try:
            import tushare as ts
            ts.set_token(self.token)
            pro = ts.pro_api()
            df = pro.daily(ts_code=symbol, start_date='20240101')
            return df.to_dict('records')
        except Exception as e:
            logging.error(f"Tushare获取数据失败: {e}")
            raise

class MultiDataSourceManager:
    """多数据源管理器"""
    
    def __init__(self):
        self.adapters: List[DataSourceAdapter] = []
        self.status_cache: Dict[str, DataSourceStatus] = {}
        self.failover_count: Dict[str, int] = {}
        
    def register_adapter(self, adapter: DataSourceAdapter):
        """注册数据源适配器"""
        self.adapters.append(adapter)
        self.adapters.sort(key=lambda x: x.priority)
        self.status_cache[adapter.name] = DataSourceStatus.HEALTHY
        self.failover_count[adapter.name] = 0
        
    async def get_data_with_fallback(self, symbol: str) -> Dict[str, Any]:
        """带故障切换的数据获取"""
        for adapter in self.adapters:
            if self.status_cache.get(adapter.name) == DataSourceStatus.FAILED:
                continue
                
            try:
                # 健康检查
                if not await adapter.health_check():
                    self._mark_degraded(adapter.name)
                    continue
                    
                # 获取数据
                data = await adapter.get_stock_data(symbol)
                self._mark_healthy(adapter.name)
                return {"source": adapter.name, "data": data}
                
            except Exception as e:
                self._mark_failed(adapter.name)
                logging.warning(f"数据源 {adapter.name} 失败，切换到下一个源: {e}")
                continue
                
        raise Exception("所有数据源都不可用")
        
    def _mark_healthy(self, source_name: str):
        self.status_cache[source_name] = DataSourceStatus.HEALTHY
        self.failover_count[source_name] = 0
        
    def _mark_degraded(self, source_name: str):
        self.status_cache[source_name] = DataSourceStatus.DEGRADED
        
    def _mark_failed(self, source_name: str):
        self.status_cache[source_name] = DataSourceStatus.FAILED
        self.failover_count[source_name] += 1

# 使用示例
async def setup_multi_source_manager():
    manager = MultiDataSourceManager()
    
    # 注册数据源
    manager.register_adapter(AKShareAdapter())
    manager.register_adapter(TushareAdapter("your-tushare-token-2000-points"))
    
    # 获取数据
    try:
        result = await manager.get_data_with_fallback("000001.SZ")
        print(f"数据来源: {result['source']}, 记录数: {len(result['data'])}")
    except Exception as e:
        print(f"获取数据失败: {e}")
```

**METHOD-STRATEGY-001: CZSC实时信号计算优化**:
```python
# CZSC信号计算优化实现
import asyncio
import redis.asyncio as aioredis
from concurrent.futures import ProcessPoolExecutor
import pickle
from typing import Dict, List, Any, Optional
import time

class CZSCSignalOptimizer:
    """CZSC信号计算优化器"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_pool = None
        self.process_pool = ProcessPoolExecutor(max_workers=4)
        self.cache_ttl = 300  # 5分钟缓存
        
    async def initialize(self):
        """初始化Redis连接池"""
        self.redis_pool = aioredis.ConnectionPool.from_url(
            "redis://localhost:6379",
            max_connections=50,
            retry_on_timeout=True
        )
        
    async def calculate_czsc_signals(self, symbol: str, kline_data: List[Dict]) -> Dict[str, Any]:
        """计算CZSC信号 - 带缓存优化"""
        cache_key = f"czsc:signal:{symbol}:{self._get_data_hash(kline_data)}"
        
        # 1. 检查缓存
        cached_result = await self._get_cached_signals(cache_key)
        if cached_result:
            return {"source": "cache", "signals": cached_result}
            
        # 2. 增量计算检查
        incremental_result = await self._try_incremental_calculation(symbol, kline_data)
        if incremental_result:
            await self._cache_signals(cache_key, incremental_result)
            return {"source": "incremental", "signals": incremental_result}
            
        # 3. 全量异步计算
        signals = await self._full_async_calculation(symbol, kline_data)
        await self._cache_signals(cache_key, signals)
        return {"source": "full_calculation", "signals": signals}
        
    async def _get_cached_signals(self, cache_key: str) -> Optional[Dict]:
        """获取缓存的信号"""
        try:
            redis = aioredis.Redis(connection_pool=self.redis_pool)
            cached_data = await redis.get(cache_key)
            if cached_data:
                return pickle.loads(cached_data)
        except Exception as e:
            print(f"缓存读取失败: {e}")
        return None
        
    async def _cache_signals(self, cache_key: str, signals: Dict):
        """缓存信号结果"""
        try:
            redis = aioredis.Redis(connection_pool=self.redis_pool)
            await redis.setex(
                cache_key, 
                self.cache_ttl, 
                pickle.dumps(signals)
            )
        except Exception as e:
            print(f"缓存写入失败: {e}")
            
    async def _try_incremental_calculation(self, symbol: str, kline_data: List[Dict]) -> Optional[Dict]:
        """尝试增量计算"""
        # 检查是否有历史计算状态
        state_key = f"czsc:state:{symbol}"
        redis = aioredis.Redis(connection_pool=self.redis_pool)
        
        try:
            cached_state = await redis.get(state_key)
            if cached_state:
                previous_state = pickle.loads(cached_state)
                # 只计算新增的K线数据
                new_data = kline_data[previous_state.get('last_index', 0):]
                if len(new_data) > 0:
                    # 增量计算逻辑
                    result = await self._calculate_incremental_czsc(previous_state, new_data)
                    # 更新状态
                    await redis.setex(state_key, 3600, pickle.dumps({
                        'last_index': len(kline_data),
                        'state': result.get('state'),
                        'timestamp': time.time()
                    }))
                    return result['signals']
        except Exception as e:
            print(f"增量计算失败: {e}")
        return None
        
    async def _full_async_calculation(self, symbol: str, kline_data: List[Dict]) -> Dict:
        """全量异步计算"""
        loop = asyncio.get_event_loop()
        
        # 在进程池中执行CPU密集型计算
        result = await loop.run_in_executor(
            self.process_pool,
            self._compute_czsc_signals_cpu_intensive,
            symbol,
            kline_data
        )
        return result
        
    def _compute_czsc_signals_cpu_intensive(self, symbol: str, kline_data: List[Dict]) -> Dict:
        """CPU密集型CZSC计算 (在独立进程中执行)"""
        try:
            # 这里使用实际的CZSC库进行计算
            # from czsc import CZSC
            
            # 模拟CZSC计算逻辑
            signals = {
                'buy_signals': [],
                'sell_signals': [],
                'trend': 'unknown',
                'strength': 0.0,
                'timestamp': time.time()
            }
            
            # 实际实现中会调用CZSC库的信号识别功能
            # czsc_analyzer = CZSC(kline_data)
            # signals = czsc_analyzer.get_signals()
            
            return signals
            
        except Exception as e:
            return {'error': str(e), 'timestamp': time.time()}
            
    def _get_data_hash(self, data: List[Dict]) -> str:
        """计算数据哈希值用于缓存key"""
        import hashlib
        data_str = str(sorted(data[-10:], key=lambda x: x.get('timestamp', 0)))  # 只用最后10条数据计算hash
        return hashlib.md5(data_str.encode()).hexdigest()[:8]

# 使用示例
async def optimize_czsc_calculation():
    optimizer = CZSCSignalOptimizer()
    await optimizer.initialize()
    
    # 模拟K线数据
    kline_data = [
        {'open': 10.0, 'high': 10.5, 'low': 9.8, 'close': 10.2, 'timestamp': '2024-01-01'},
        # ... 更多数据
    ]
    
    # 计算信号
    result = await optimizer.calculate_czsc_signals("000001.SZ", kline_data)
    print(f"信号计算完成，来源: {result['source']}")
    print(f"信号内容: {result['signals']}")
```

**METHOD-TRADING-001: QMT交易安全执行**:
```python
# QMT交易安全执行实现
from dataclasses import dataclass
from enum import Enum
import asyncio
import time
from typing import Dict, List, Optional, Any
import logging

class OrderStatus(Enum):
    PENDING = "pending"
    SUBMITTED = "submitted" 
    PARTIAL_FILLED = "partial_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    FAILED = "failed"

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class OrderRequest:
    symbol: str
    side: str  # 'buy' or 'sell'
    quantity: float
    price: Optional[float] = None  # None for market order
    order_type: str = "limit"  # 'market' or 'limit'
    max_price_deviation: float = 0.02  # 2% price protection
    timeout: int = 30  # seconds

@dataclass
class RiskCheck:
    fund_sufficient: bool
    position_limit_ok: bool
    market_open: bool
    price_reasonable: bool
    risk_level: RiskLevel
    messages: List[str]

class QMTTradingExecutor:
    """QMT安全交易执行器"""
    
    def __init__(self, account_id: str = "8886163456"):
        self.account_id = account_id
        self.max_single_order_value = 100000  # 10万元单笔限额
        self.max_daily_loss = 50000  # 5万元日亏损限额
        self.position_limit_ratio = 0.3  # 单股持仓不超过30%
        self.emergency_stop_loss = 0.05  # 5%紧急止损
        
    async def safe_execute_order(self, order_request: OrderRequest) -> Dict[str, Any]:
        """安全执行订单 - 完整风控流程"""
        
        # 第一步: 风险预检
        risk_check = await self._comprehensive_risk_check(order_request)
        if risk_check.risk_level == RiskLevel.CRITICAL:
            return {
                "status": "rejected",
                "reason": "风险过高",
                "risk_messages": risk_check.messages,
                "timestamp": time.time()
            }
            
        # 第二步: 订单预处理
        processed_order = await self._preprocess_order(order_request, risk_check)
        
        # 第三步: 执行监控
        execution_result = await self._execute_with_monitoring(processed_order)
        
        # 第四步: 结果验证和记录
        final_result = await self._post_execution_verification(execution_result)
        
        return final_result
        
    async def _comprehensive_risk_check(self, order: OrderRequest) -> RiskCheck:
        """综合风险检查"""
        messages = []
        
        # 1. 资金充足性检查
        fund_sufficient = await self._check_fund_sufficiency(order)
        if not fund_sufficient:
            messages.append("资金不足")
            
        # 2. 持仓限制检查
        position_limit_ok = await self._check_position_limits(order)
        if not position_limit_ok:
            messages.append("持仓超限")
            
        # 3. 市场状态检查
        market_open = await self._check_market_status()
        if not market_open:
            messages.append("市场未开放")
            
        # 4. 价格合理性检查
        price_reasonable = await self._check_price_reasonableness(order)
        if not price_reasonable:
            messages.append("价格异常")
            
        # 5. 综合风险评级
        risk_level = self._calculate_risk_level(fund_sufficient, position_limit_ok, 
                                              market_open, price_reasonable)
        
        return RiskCheck(
            fund_sufficient=fund_sufficient,
            position_limit_ok=position_limit_ok,
            market_open=market_open,
            price_reasonable=price_reasonable,
            risk_level=risk_level,
            messages=messages
        )
        
    async def _check_fund_sufficiency(self, order: OrderRequest) -> bool:
        """检查资金充足性"""
        try:
            # 模拟QMT接口调用
            # account_info = qmt_api.get_account_info(self.account_id)
            # available_fund = account_info['available_fund']
            
            # 模拟数据
            available_fund = 500000  # 50万可用资金
            
            estimated_cost = order.quantity * (order.price or 10.0)  # 估算成本
            safety_margin = estimated_cost * 0.1  # 10%安全边际
            
            return available_fund >= (estimated_cost + safety_margin)
            
        except Exception as e:
            logging.error(f"资金检查失败: {e}")
            return False
            
    async def _check_position_limits(self, order: OrderRequest) -> bool:
        """检查持仓限制"""
        try:
            # 模拟QMT接口调用获取当前持仓
            # positions = qmt_api.get_positions(self.account_id)
            
            # 模拟持仓数据
            current_position = 10000  # 当前持仓股数
            total_value = 1000000  # 总资产100万
            
            if order.side == 'buy':
                new_position_value = (current_position + order.quantity) * (order.price or 10.0)
                position_ratio = new_position_value / total_value
                return position_ratio <= self.position_limit_ratio
            else:
                # 卖单检查是否有足够持仓
                return current_position >= order.quantity
                
        except Exception as e:
            logging.error(f"持仓检查失败: {e}")
            return False
            
    async def _execute_with_monitoring(self, order: OrderRequest) -> Dict[str, Any]:
        """带监控的订单执行"""
        start_time = time.time()
        order_id = f"ORDER_{int(start_time * 1000)}"
        
        try:
            # 模拟QMT订单提交
            # qmt_order_id = qmt_api.submit_order(
            #     account_id=self.account_id,
            #     symbol=order.symbol,
            #     side=order.side,
            #     quantity=order.quantity,
            #     price=order.price,
            #     order_type=order.order_type
            # )
            
            qmt_order_id = f"QMT_{order_id}"
            
            # 订单状态监控
            monitoring_task = asyncio.create_task(
                self._monitor_order_execution(qmt_order_id, order.timeout)
            )
            
            # 等待执行结果
            execution_result = await monitoring_task
            
            return {
                "order_id": order_id,
                "qmt_order_id": qmt_order_id,
                "status": execution_result.get("status", "unknown"),
                "filled_quantity": execution_result.get("filled_quantity", 0),
                "avg_price": execution_result.get("avg_price", 0),
                "execution_time": time.time() - start_time,
                "messages": execution_result.get("messages", [])
            }
            
        except asyncio.TimeoutError:
            # 超时处理 - 尝试撤单
            await self._emergency_cancel_order(qmt_order_id)
            return {
                "order_id": order_id,
                "status": "timeout_cancelled",
                "reason": "订单执行超时，已自动撤单",
                "timestamp": time.time()
            }
            
        except Exception as e:
            logging.error(f"订单执行异常: {e}")
            return {
                "order_id": order_id,
                "status": "failed",
                "reason": str(e),
                "timestamp": time.time()
            }
            
    async def _monitor_order_execution(self, qmt_order_id: str, timeout: int) -> Dict[str, Any]:
        """监控订单执行状态"""
        end_time = time.time() + timeout
        check_interval = 1  # 1秒检查一次
        
        while time.time() < end_time:
            try:
                # 模拟QMT订单状态查询
                # order_status = qmt_api.get_order_status(qmt_order_id)
                
                # 模拟订单状态
                order_status = {
                    "status": "filled",  # 模拟成交
                    "filled_quantity": 1000,
                    "avg_price": 10.5,
                    "messages": ["订单已完全成交"]
                }
                
                if order_status["status"] in ["filled", "cancelled", "rejected", "failed"]:
                    return order_status
                    
                await asyncio.sleep(check_interval)
                
            except Exception as e:
                logging.error(f"订单状态查询失败: {e}")
                await asyncio.sleep(check_interval)
                
        raise asyncio.TimeoutError("订单执行监控超时")

# 使用示例
async def execute_safe_trading():
    executor = QMTTradingExecutor(account_id="8886163456")
    
    # 创建订单请求
    order_request = OrderRequest(
        symbol="000001.SZ",
        side="buy", 
        quantity=1000,
        price=10.5,
        order_type="limit",
        timeout=30
    )
    
    # 安全执行
    result = await executor.safe_execute_order(order_request)
    print(f"交易结果: {result}")
```

#### 🔄 存储层问题解决方法集
**Redis连接问题标准解决流程**:
```bash
# 1. 服务状态检查
redis-cli ping  # 预期返回: PONG

# 2. 连接配置验证
redis-cli -h localhost -p 6379 info server

# 3. 连接池问题诊断
redis-cli info clients  # 检查connected_clients数量

# 4. 内存使用检查
redis-cli info memory  # 关注used_memory_human
```

**ClickHouse WSL2问题解决流程**:
```bash
# 1. WSL2状态检查
wsl --list --verbose
wsl --distribution Ubuntu-22.04 --exec echo "WSL2 Ready"

# 2. ClickHouse服务管理
wsl --exec sudo service clickhouse-server start
wsl --exec sudo service clickhouse-server status

# 3. 连接测试
wsl --exec clickhouse-client --query "SELECT 1"
curl "http://localhost:8123/?query=SELECT%201"

# 4. 端口检查
wsl --exec netstat -tlnp | grep :9000
```

**MySQL字符集配置标准流程**:
```sql
-- 1. 检查当前字符集
SHOW VARIABLES LIKE 'character_set_%';
SHOW VARIABLES LIKE 'collation_%';

-- 2. 数据库级别修改
ALTER DATABASE lianghua_mysql CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 3. 表级别修改示例
ALTER TABLE table_name CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 4. 连接配置验证
SELECT @@character_set_client, @@character_set_connection, @@character_set_results;
```

#### 🏗️ 架构开发标准方法
**新模块开发标准流程**:
```yaml
Phase 1 - 设计阶段 (20%时间):
  1. 阅读对应层级的MODULE_REFACTOR_GUIDE.md
  2. 查看相似模块的实现模式 (至少3个参考)
  3. 设计接口定义和数据模型
  4. 制定测试策略和用例
  5. 多专家决策系统评估设计方案

Phase 2 - 实现阶段 (60%时间):
  1. 创建基础目录结构和__init__.py
  2. 实现核心接口和基础类
  3. 编写单元测试 (TDD模式)
  4. 集成测试和接口验证
  5. 错误处理和边界条件处理

Phase 3 - 集成阶段 (20%时间):
  1. 与其他模块的接口联调
  2. 性能基准测试和优化
  3. 文档编写和接口说明
  4. 代码审查和质量门控
  5. 部署验证和监控配置
```

**配置管理标准实现方法**:
```python
# 1. 基础配置类定义
from pydantic import BaseModel, Field
from typing import Optional
import os

class DatabaseConfig(BaseModel):
    host: str = Field(default="localhost", description="数据库主机")
    port: int = Field(default=3306, description="数据库端口")
    username: str = Field(description="用户名")
    password: str = Field(description="密码")
    database: str = Field(description="数据库名")
    charset: str = Field(default="utf8mb4", description="字符集")
    
    class Config:
        env_prefix = "DB_"  # 环境变量前缀
        
# 2. 环境变量加载
config = DatabaseConfig(
    username=os.getenv("DB_USERNAME", "root"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_DATABASE", "lianghua_mysql")
)

# 3. 配置验证方法
def validate_config(config: DatabaseConfig) -> bool:
    """配置有效性验证"""
    try:
        # 连接测试
        import pymysql
        conn = pymysql.connect(
            host=config.host,
            port=config.port,
            user=config.username,
            password=config.password,
            database=config.database,
            charset=config.charset
        )
        conn.close()
        return True
    except Exception as e:
        print(f"配置验证失败: {e}")
        return False
```

#### 🧪 测试开发标准方法
**单元测试编写标准**:
```python
# 测试文件命名: test_[模块名].py
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock

class TestRedisManager:
    """Redis管理器测试类"""
    
    @pytest.fixture
    async def redis_manager(self):
        """测试夹具 - Redis管理器实例"""
        from hot_storage.services.redis_manager import RedisManager
        manager = RedisManager()
        await manager.initialize()
        yield manager
        await manager.cleanup()
    
    async def test_set_and_get_success(self, redis_manager):
        """测试设置和获取数据 - 成功场景"""
        # Given - 准备测试数据
        key = "test_key"
        value = {"data": "test_value", "timestamp": "2025-09-01"}
        ttl = 300
        
        # When - 执行操作
        await redis_manager.set(key, value, ttl)
        result = await redis_manager.get(key)
        
        # Then - 验证结果
        assert result is not None
        assert result["data"] == "test_value"
        
    async def test_connection_failure_retry(self, redis_manager):
        """测试连接失败重试机制"""
        with patch.object(redis_manager, '_connect', side_effect=ConnectionError("Connection failed")):
            with pytest.raises(ConnectionError):
                await redis_manager.get("test_key")
                
    @pytest.mark.performance
    async def test_high_concurrency_performance(self, redis_manager):
        """性能测试 - 高并发场景"""
        import time
        
        async def write_operation(i):
            await redis_manager.set(f"perf_test_{i}", {"value": i}, 60)
            
        # 并发写入测试
        start_time = time.time()
        tasks = [write_operation(i) for i in range(100)]
        await asyncio.gather(*tasks)
        elapsed = time.time() - start_time
        
        # 性能断言
        assert elapsed < 2.0, f"100个并发操作耗时{elapsed}秒，超过2秒阈值"
```

#### 📊 监控和日志标准实现
**监控指标采集方法**:
```python
import time
import psutil
from typing import Dict, Any
from dataclasses import dataclass

@dataclass
class SystemMetrics:
    """系统指标数据类"""
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io: Dict[str, int]
    timestamp: float

class MetricsCollector:
    """指标采集器"""
    
    def __init__(self):
        self.metrics_history = []
    
    def collect_system_metrics(self) -> SystemMetrics:
        """采集系统指标"""
        metrics = SystemMetrics(
            cpu_percent=psutil.cpu_percent(interval=1),
            memory_percent=psutil.virtual_memory().percent,
            disk_percent=psutil.disk_usage('/').percent,
            network_io=dict(psutil.net_io_counters()._asdict()),
            timestamp=time.time()
        )
        self.metrics_history.append(metrics)
        return metrics
    
    async def collect_redis_metrics(self, redis_manager) -> Dict[str, Any]:
        """采集Redis指标"""
        info = await redis_manager.info()
        return {
            "connected_clients": info.get("connected_clients", 0),
            "used_memory": info.get("used_memory", 0),
            "used_memory_peak": info.get("used_memory_peak", 0),
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "hit_rate": info.get("keyspace_hits", 0) / max(1, 
                info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0))
        }
```

#### 🔧 部署和运维标准方法
**Docker容器部署流程**:
```dockerfile
# Dockerfile.redis
FROM redis:7-alpine

# 复制配置文件
COPY redis.conf /usr/local/etc/redis/redis.conf

# 设置权限和用户
RUN chown redis:redis /usr/local/etc/redis/redis.conf

# 暴露端口
EXPOSE 6379

# 启动命令
CMD ["redis-server", "/usr/local/etc/redis/redis.conf"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  redis:
    build:
      context: .
      dockerfile: Dockerfile.redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
      - ./configs/redis.conf:/usr/local/etc/redis/redis.conf
    environment:
      - REDIS_PASSWORD=${REDIS_PASSWORD}
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 30s
      timeout: 10s
      retries: 5
    restart: unless-stopped

volumes:
  redis_data:
```

**系统健康检查脚本**:
```bash
#!/bin/bash
# health_check.sh

set -e

echo "=== 系统健康检查开始 ==="

# 1. Redis健康检查
echo "检查Redis服务..."
if redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis服务正常"
else
    echo "❌ Redis服务异常"
    exit 1
fi

# 2. ClickHouse健康检查  
echo "检查ClickHouse服务..."
if wsl --exec clickhouse-client --query "SELECT 1" > /dev/null 2>&1; then
    echo "✅ ClickHouse服务正常"
else
    echo "❌ ClickHouse服务异常"
    exit 1
fi

# 3. MySQL健康检查
echo "检查MySQL服务..."
if mysql -h localhost -u root -p860721 -e "SELECT 1;" > /dev/null 2>&1; then
    echo "✅ MySQL服务正常"
else
    echo "❌ MySQL服务异常"
    exit 1
fi

# 4. 磁盘空间检查
echo "检查磁盘空间..."
DISK_USAGE=$(df / | tail -1 | awk '{print $5}' | sed 's/%//')
if [ $DISK_USAGE -lt 80 ]; then
    echo "✅ 磁盘空间充足 ($DISK_USAGE%)"
else
    echo "⚠️ 磁盘空间不足 ($DISK_USAGE%)"
fi

echo "=== 系统健康检查完成 ==="
```

### 常见问题快速解决
```yaml
连接超时类问题:
  诊断: "检查服务状态 → 网络连通性 → 防火墙规则 → 端口占用"
  解决: "重启服务 → 增加重试机制 → 优化连接池配置 → 调整超时参数"
  
配置文件错误:
  诊断: "语法验证 → 路径检查 → 权限验证 → 环境变量"
  解决: "验证配置格式 → 检查环境变量 → 恢复默认配置 → 重新生成"
  
依赖冲突问题:  
  诊断: "版本兼容性 → 依赖树分析 → 虚拟环境检查"
  解决: "锁定版本 → 虚拟环境隔离 → 渐进式升级 → 依赖降级"
  
性能瓶颈问题:
  诊断: "性能分析 → 资源监控 → 慢查询分析 → 代码热点"
  解决: "数据库优化 → 缓存策略 → 异步处理 → 负载均衡"
```

## 🔗 协作接口

### 跨对话信息传递
```yaml
标准格式:
  状态信息: CLAUDE_MAIN.md → claude_status
  工作进度: CLAUDE_MAIN.md → 今日关键任务  
  经验教训: archive/ → 对应模块文件
  决策记录: archive/decision_records/

信息更新频率:
  每个任务开始: 更新当前工作状态
  每个任务完成: 更新完成状态和经验记录
  每日结束: 汇总当日工作和明日计划
```

### 与其他Claude实例协作
```yaml
工作交接规范:
  1. 明确说明当前任务状态和进度
  2. 指出已知问题和注意事项  
  3. 提供相关文档和代码位置
  4. 更新 CLAUDE_MAIN.md 交接信息

协作原则:
  - 避免重复工作，优先查询已完成内容
  - 遵循统一的代码规范和架构标准
  - 及时同步重要决策和经验教训
  - 保持项目整体一致性
```

## 📝 CLAUDE_MAIN.md文档维护详细指南

### 🎯 维护原则和目标

**核心原则**:
- **准确性优先**: 所有信息必须经过实际验证，不允许理论推测
- **时效性保证**: 信息更新及时，过时信息及时标注或迁移
- **可操作性**: 每条"怎么做"都必须具体到命令级别，直接可执行
- **经验传承**: 成功和失败的经验都要详细记录，避免重复探索

**维护目标**:
- 🎯 构建Claude的"肌肉记忆"，减少重复决策时间
- 🔄 建立知识积累机制，每次工作都有沉淀
- ⚡ 提升跨对话协作效率，新Claude实例快速上手
- 🧠 形成集体智慧，避免个体经验流失

### 📋 详细更新操作指南

#### 情况1: 任务成功完成
**操作步骤**:
```markdown
1. 定位到相关对象章节
2. 更新"🎯需要做什么": 
   原: P0级紧急 - Redis热存储重建
   改: ✅ 已完成 - Redis热存储重建 (2025-09-01完成)
3. 更新"✅做过什么":
   添加: Redis异步连接池实现 → 使用aioredis.ConnectionPool，max_connections=50，支持自动重连和超时控制
4. 更新"🚀怎么做": 
   版本升级: HOT-STORAGE-REBUILD-V2.0 → V2.1 (如有改进)
5. 验证更新正确性
```

#### 情况2: 遇到新问题
**操作步骤**:
```markdown
1. 立即记录到对应对象的"⚠️错过什么"
2. 问题编号递增: 查看当前最高编号，+1
   如: Redis-001已存在 → 新问题为Redis-002
3. 记录格式:
   **Redis-002**: [问题简述]
   - 原因：[具体技术原因，包含错误信息]
   - 场景：[什么情况下出现，复现条件]
   - 解决：[具体解决步骤，包含验证方法]
   - 预防：[如何避免再次发生]
4. 如影响"怎么做"方法，同步更新方法版本
```

#### 情况3: 方法优化改进
**操作步骤**:
```markdown
1. 评估改进程度:
   - 微调优化: V1.0 → V1.1 (参数调整)
   - 显著改进: V1.0 → V1.2 (步骤优化) 
   - 重大重写: V1.0 → V2.0 (方法论变更)
2. 保留历史版本:
   旧版本移动到archive/version_history/[object]/[method]/
3. 更新新版本:
   - 修改版本号和时间戳
   - 增加变更说明
   - 包含改进的验证结果
4. 更新相关引用链接
```

#### 情况4: 新对象创建
**操作步骤**:
```markdown
1. 确定对象编码: [OBJECT-NAME]-[CATEGORY]
   如: MINIO-COLD-STORAGE, KAFKA-MESSAGE-QUEUE
2. 使用标准模板创建章节:
   复制新对象创建标准格式，替换占位符
3. 初始化四维信息:
   - ✅做过什么: "暂无，待积累经验" 
   - ⚠️错过什么: "暂无，注意记录问题"
   - 🎯需要做什么: 填入具体的初始任务
   - 🚀怎么做: 创建V1.0版本的基础方法
4. 在目录中添加引用链接
```

### 🔍 信息质量标准

#### "✅做过什么"质量要求
**合格标准**:
```yaml
内容要求:
  - 具体可复用的方法或模式
  - 包含关键参数和配置
  - 说明适用场景和限制
  - 提供成功验证案例

格式示例:
  Redis连接池管理 → aioredis.ConnectionPool配置: max_connections=50, 
  retry_on_timeout=True, 健康检查间隔30s, 内存阈值80%告警

不合格示例:
  - "Redis连接优化做过" (太抽象)
  - "使用了连接池" (缺少关键参数)
  - "性能很好" (缺少具体指标)
```

#### "⚠️错过什么"质量要求
**合格标准**:
```yaml
内容要求:
  - 清晰的问题编号和分类
  - 详细的原因分析和错误信息
  - 完整的解决方案和验证
  - 预防措施和监控建议

格式示例:
  **Redis-002**: 连接池配置错误导致内存泄漏
  - 原因: ConnectionPool未设置maxsize参数，默认无限制创建连接
  - 错误: aioredis.exceptions.ConnectionError: Too many connections
  - 解决: 设置maxsize=50, 添加连接释放机制 await pool.close()
  - 预防: 监控redis连接数，设置告警阈值

不合格示例:
  - "Redis有问题" (不具体)
  - "连接失败了" (缺少解决方案)
  - "后来修好了" (缺少方法记录)
```

#### "🚀怎么做"质量要求
**合格标准**:
```yaml
内容要求:
  - 版本化方法名称和编码
  - 分步骤详细操作指南
  - 具体的命令和配置参数
  - 验证方法和成功标准
  - 错误处理和故障排除

格式示例:
  ```yaml
  Redis连接池初始化 (REDIS-POOL-INIT-V1.2):
    1. 环境检查: redis-cli ping 验证服务可用
    2. 连接配置: 
       pool = aioredis.ConnectionPool.from_url(
         "redis://localhost:6379", 
         max_connections=50, 
         retry_on_timeout=True,
         socket_timeout=30
       )
    3. 健康验证: await pool.execute("PING") 返回b'PONG'
    4. 监控设置: 30秒间隔检查pool.connection_pool.created_connections
    5. 清理机制: await pool.close() 确保连接释放
  ```

不合格示例:
  - "创建Redis连接" (太简单)
  - "参考官方文档" (不具体)
  - "按照标准流程" (缺少具体步骤)
```

### 🔄 版本管理最佳实践

#### 版本号命名规范
```yaml
格式: [OBJECT-CODE]-[METHOD-NAME]-V[MAJOR].[MINOR].[PATCH]
示例: 
  - REDIS-POOL-INIT-V1.0 (初始版本)
  - REDIS-POOL-INIT-V1.1 (参数优化)
  - REDIS-POOL-INIT-V2.0 (架构重构)

升级判断:
  PATCH (1.0.1): bug修复、错误纠正
  MINOR (1.1.0): 参数调整、步骤优化、功能增加
  MAJOR (2.0.0): 架构变更、方法论改变、不兼容更新
```

#### 历史版本处理
```yaml
废弃版本处理:
  1. 在archive/version_history/创建对应目录
  2. 移动废弃版本，保留完整信息
  3. 在新版本中添加变更说明
  4. 更新所有引用链接到新版本

变更记录格式:
  V2.0 变更说明 (2025-09-01):
    - 改进: 增加自动重连机制
    - 优化: 连接池参数调优，性能提升30%
    - 废弃: V1.x版本配置方式，因安全问题弃用
    - 迁移: 参见migration_guide_v1_to_v2.md
```

### 📊 文档健康度监控

#### 定期检查项目 (每周执行)
```yaml
内容完整性检查:
  - [ ] 每个活跃对象都有四维信息
  - [ ] "需要做什么"状态更新及时
  - [ ] 新遇到问题及时记录
  - [ ] 方法版本号正确递增

信息质量检查:
  - [ ] "怎么做"方法可直接执行
  - [ ] 问题记录包含完整解决方案
  - [ ] 成功经验具体可复用
  - [ ] 版本历史完整追踪

结构一致性检查:
  - [ ] 对象章节格式统一
  - [ ] 版本号命名规范
  - [ ] 链接引用有效
  - [ ] 文档间信息同步
```

#### 问题修复标准流程
```yaml
发现问题时:
  1. 立即标注问题位置和类型
  2. 评估影响范围和紧急程度
  3. 制定修复计划和时间表
  4. 执行修复并验证结果
  5. 更新相关文档和引用
  6. 记录问题原因和预防措施
```

---

💡 **使用建议**: 新手Claude建议完整阅读一遍，熟练后可按需查阅具体章节。重点关注三次规则和质量门控标准。维护文档时严格遵循本指南，确保信息质量和一致性。
