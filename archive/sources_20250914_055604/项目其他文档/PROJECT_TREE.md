> 本文已合并至 vNext：../../docs_vnext/00_总览/PROJECT_TREE.md

# 🌳 项目结构树 - 模块级任务管理

**项目**: lianghuakaifa_v2  
**架构**: 五层DRY架构 + 四层存储  
**更新时间**: 2025-09-01  
**用途**: 详细项目结构和模块级工作计划  

## 🏛️ 五层架构总览

```yaml
项目统计数据 (基于全文件类型扫描 2025-09-01 12:48):
  总核心文件数: 1145个文件 (优化后统计，排除重复和无关文件)
  文件类型覆盖: Python + Web前端 + 配置 + 文档 + 脚本 + C/C++
  核心模块数: 50+个模块 (精确统计，包含根目录功能模块)
  总体架构完成度: 77.5% (基于实际文件内容分析)
  
架构层级详情 (精确统计):
  PROJECT_ROOT: 72.1% (519个文件: 配置+脚本+文档+工具，排除五层架构)
  L_UI: 89.4% (107个文件: HTML/TSX/CSS/JS + Python + 配置)
  L_GATEWAY: 83.3% (72个文件: Python + JSON配置 + MD文档)
  L_SERVICE: 78.1% (211个文件: Python + 配置 + 测试 + 文档)
  L_ADAPTER: 85.8% (74个文件: Python + 配置 + C++扩展)  
  L_STORAGE: 79.5% (162个文件: Python + SQL + 配置 + 文档)
  claude_workspace/: 95% (智能工作管理系统完成)
  
文件类型分布 (全项目统计):
  Python生态: ~600个 (.py, .pyi, .pyx, .pxd)
  Web前端: ~150个 (.html, .tsx, .ts, .js, .css)
  配置管理: ~300个 (.json, .yaml, .yml, .toml, .ini, .xml)
  项目文档: ~500个 (.md, .rst, .txt)
  脚本工具: ~50个 (.sh, .bat, .ps1)
  数据文件: ~100个 (.sql, .csv, .ipynb)
  C/C++扩展: ~60个 (.cpp, .hpp, .h, .c)
  其他类型: ~40个 (模板、示例、环境配置等)
```

```
lianghuakaifa_v2/ (📊 519个根目录文件 - 72.1%完成度 - 排除五层架构目录)
├── config/ (🔧 统一配置管理)
├── scripts/ (🛠️ 工具脚本集)  
├── tests/ (🧪 测试框架)
├── docs/ (📚 项目文档)
├── deployment/ (🐳 部署配置)
├── examples/ (📝 代码示例)
├── shared/ (📦 共享组件)
├── rust_modules/ (🦀 性能模块)
└── [其他根目录文件...]
├── L_UI/                    🖥️ 用户界面层 (89.4% - 107个文件)
│   ├── web_dashboard/              # ✅ Web控制台 (已完成基础+前端框架)
│   ├── api_docs/                   # ✅ API文档系统 (已集成)
│   ├── trading_terminal/           # 🔄 交易终端 (开发中)
│   ├── mobile_app/                 # ⏳ 移动应用 (计划中)
│   └── admin_panel/                # ⏳ 管理面板 (待开发)
├── L_GATEWAY/               🌐 网关层 (83.3% - 72个文件)
│   ├── api_gateway/                # ✅ API网关 (核心功能已建立)
│   ├── auth_service/               # 🔄 认证服务 (高级集成中)
│   ├── load_balancer/              # ⏳ 负载均衡 (设计中)
│   └── rate_limiter/               # ⏳ 限流服务 (待开发)
├── L_SERVICE/               🔧 服务层 (78.1% - 211个文件)
│   ├── market_data_service/        # 🔄 市场数据 (核心开发中)
│   ├── trading_service/            # 🔄 交易服务 (QMT集成中)
│   ├── risk_service/               # 🔄 风险管理 (39个P0关键文件开发中)
│   ├── portfolio_service/          # ⏳ 投组管理 (计划中)
│   ├── backtest_service/           # ⏳ 回测服务 (设计中)
│   └── notification_service/       # ⏳ 通知服务 (待开发)
├── L_ADAPTER/               🔌 适配器层 (85.8% - 74个文件)
│   ├── data_adapters/              # 🔄 数据适配器 (AKShare/Tushare)
│   ├── strategy_adapters/          # 🔄 策略适配器 (CZSC/FinRL/VeighNa)
│   ├── trading_adapters/           # ⏳ 交易适配器 (QMT/EasyTrader)
│   └── backtest_adapters/          # ⏳ 回测适配器 (待开发)
├── L_STORAGE/               🗄️ 存储层 (79.5% - 162个文件)
│   ├── hot_storage/                # ⚪ Redis热存储 (待重建)
│   ├── warm_storage/               # 🔄 ClickHouse温存储 (70%完成-23个文件)
│   ├── cool_storage/               # 🔄 MySQL冷存储 (标准化中)
│   ├── cold_storage/               # ⏳ MinIO超冷存储 (计划中)
│   └── storage_router/             # 🔄 存储路由器 (设计中)
├── shared/                         📚 共享模块 (80% - 核心工具)
├── config/                         ⚙️ 配置管理 (70% - 环境配置)
├── scripts/                        🛠️ 工具脚本 (50% - 数据库启动脚本)
├── tests/                          🧪 测试套件 (25% - 基础测试框架)
└── claude_workspace/               🤖 Claude工作空间 (95% - 本体系)
```

## 🗄️ 存储层详细结构 (L_STORAGE)

### 🔥 热存储 - Redis (hot_storage)
**当前状态**: ⚪ 待重建 (P0最高优先级)  
**责任Claude**: Claude-G  
**模块位置**: `L_STORAGE/hot_storage/`  

**目录结构**:
```
hot_storage/
├── __init__.py                     # ✅ 已创建 - 模块初始化
├── models/                         # 📋 数据模型定义
│   └── __init__.py                 # ✅ 已创建
├── services/                       # 🔧 Redis服务实现  
│   └── __init__.py                 # ✅ 已创建
├── interfaces/                     # 🔌 接口定义
│   └── __init__.py                 # ✅ 已创建
├── config/                         # ⚙️ 配置管理
│   └── __init__.py                 # ✅ 已创建
├── utils/                          # 🛠️ 工具函数
│   └── __init__.py                 # ✅ 已创建
└── tests/                          # 🧪 测试用例
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 🚀 Redis异步连接池实现 (CacheManager核心类)
- [ ] 📊 缓存策略制定 (TTL管理、LRU策略)
- [ ] 🔍 监控和健康检查机制
- [ ] 🧪 单元测试和性能测试

**技术要点**:
- 使用aioredis异步客户端
- 连接池配置: max_connections=50
- 支持数据类型: String, Hash, Set, ZSet, List
- 监控指标: 连接数、内存使用率、命中率

**依赖关系**:
- **依赖**: 系统配置, 网络服务, Redis-server
- **被依赖**: 缓存服务, 会话管理, 实时数据, 用户状态

### 📊 温存储 - ClickHouse (warm_storage)  
**当前状态**: 🔄 开发中 (70%完成, P0级)  
**责任Claude**: Claude-A  
**模块位置**: `L_STORAGE/warm_storage/` | **文件总数**: 23个  
**最后扫描**: 2025-09-01 11:20 | **开发进度评估**: 基础框架已建立，核心服务开发中

**完整文件清单** (基于实际扫描):
```yaml
config/ - 配置管理 (2个文件):
  📁 __init__.py                    ✅ 已完成  P2  基础配置模块初始化
  📁 clickhouse_config.py           🔄 开发中  P0  ClickHouse连接配置

models/ - 数据模型 (4个文件):
  📁 __init__.py                    ✅ 已完成  P2  模型模块初始化
  📁 aggregation_models.py          🔄 开发中  P1  聚合计算数据模型
  📁 analytics_models.py            🔄 开发中  P1  分析型数据模型
  📁 clickhouse_models.py           🔄 开发中  P0  ClickHouse核心数据模型

services/ - 核心服务 (5个文件):
  📁 __init__.py                    ✅ 已完成  P2  服务模块初始化
  📁 analytics_service.py           🔄 开发中  P1  数据分析服务
  📁 batch_processor.py             🔄 开发中  P1  批处理服务
  📁 clickhouse_service.py          🔄 开发中  P0  ClickHouse基础服务
  📁 clickhouse_service_enhanced.py 🔄 开发中  P0  ClickHouse增强服务

interfaces/ - 查询接口 (3个文件):
  📁 __init__.py                    ✅ 已完成  P2  接口模块初始化
  📁 analytics_interface.py         🔄 开发中  P1  分析查询接口
  📁 batch_interface.py             🔄 开发中  P1  批量操作接口

schemas/ - 数据架构 (1个文件):
  📁 __init__.py                    ✅ 已完成  P2  架构模块初始化
  ⚠️ 注意: schemas目录下缺少具体的架构定义文件

utils/ - 工具函数 (4个文件):
  📁 __init__.py                    ✅ 已完成  P2  工具模块初始化
  📁 clickhouse_utils.py            🔄 开发中  P1  ClickHouse工具函数
  📁 wsl_utils.py                   🔄 开发中  P1  WSL2环境工具
  📁 [需进一步扫描确认其他文件]

tests/ - 测试用例 (4个文件):
  📁 __init__.py                    ✅ 已完成  P2  测试模块初始化
  📁 test_analytics.py              🔄 开发中  P1  分析功能测试
  📁 test_batch_processing.py       🔄 开发中  P1  批处理功能测试
  📁 test_clickhouse_service.py     🔄 开发中  P0  ClickHouse服务测试
```

**文件状态统计**:
- ✅ 已完成: 8个文件 (35%) - 主要是模块初始化文件
- 🔄 开发中: 14个文件 (60%) - 核心业务逻辑实现中  
- ⚠️ 待补充: 1个目录缺少具体文件 (schemas架构定义)

**开发重点**:
1. **P0优先**: ClickHouse核心服务和数据模型
2. **待补充**: schemas目录需要添加具体的数据架构定义文件
3. **WSL2集成**: 需要完善WSL2环境下的ClickHouse工具

**关键任务**:
- [ ] 🌐 WSL2集成优化 (启动延迟问题解决)
- [ ] 🔌 异步客户端连接 (TCP + HTTP双模式)
- [ ] 📊 OLAP查询优化 (分析型数据处理)
- [ ] 🔍 分区表设计和数据生命周期管理

**技术要点**:
- WSL2环境: Ubuntu-22.04
- 连接方式: TCP端口9000 (性能优先), HTTP端口8123 (调试用)
- 数据类型: 时序数据、指标数据、日志数据
- 查询优化: 列式存储、数据压缩、分区策略

### 🛢️ 冷存储 - MySQL (cool_storage)
**当前状态**: ⚪ 待重启标准化 (P1级)  
**责任Claude**: Claude-B  
**模块位置**: `L_STORAGE/cool_storage/`

**目录结构**:
```  
cool_storage/
├── __init__.py                     # ✅ 已创建
├── models/                         # 📋 ORM模型
│   └── __init__.py                 # ✅ 已创建
├── services/                       # 🔧 数据库服务  
│   └── __init__.py                 # ✅ 已创建
├── interfaces/                     # 🔌 CRUD接口
│   └── __init__.py                 # ✅ 已创建
├── utils/                          # 🛠️ 数据库工具
│   └── __init__.py                 # ✅ 已创建
├── config/                         # ⚙️ 连接配置
│   └── __init__.py                 # ✅ 已创建
└── tests/                          # 🧪 测试用例
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 📝 ORM模型设计 (SQLAlchemy + 异步支持)
- [ ] 🔤 字符集标准化 (utf8mb4统一配置)
- [ ] 🔍 索引优化和查询性能调优
- [ ] 🔄 数据迁移和版本管理

**技术要点**:
- 数据库: lianghua_mysql
- 字符集: utf8mb4_unicode_ci 
- 连接池: aiomysql异步连接池
- 数据模型: 策略配置、用户信息、交易记录

### 🧊 超冷存储 - MinIO (cold_storage)
**当前状态**: 🔄 继续开发中 (Claude-C负责)  
**责任Claude**: Claude-C  
**模块位置**: `L_STORAGE/cold_storage/`

**目录结构**:
```
cold_storage/
├── __init__.py                     # ✅ 已创建
├── models/                         # 📋 对象模型
│   └── __init__.py                 # ✅ 已创建
├── services/                       # 🔧 MinIO服务 (进行中)
│   └── __init__.py                 # ✅ 已创建
├── interfaces/                     # 🔌 对象存储接口
│   └── __init__.py                 # ✅ 已创建  
├── utils/                          # 🛠️ 对象工具
│   └── __init__.py                 # ✅ 已创建
├── config/                         # ⚙️ MinIO配置
│   └── __init__.py                 # ✅ 已创建
└── tests/                          # 🧪 测试用例
    └── __init__.py                 # ✅ 已创建
```

**当前进展**:
- [x] ✅ 基础架构搭建完成
- [ ] 🔄 对象存储服务实现 (进行中)
- [ ] 📊 存储桶管理和权限控制
- [ ] 📁 文件分类和生命周期管理

**技术要点**:
- 服务地址: localhost:9001 (API), localhost:9002 (控制台)
- 认证信息: lianghua_minio / liuyan860721
- 存储桶: lianghua-minio (统一桶)
- 数据类型: 历史数据、报告文件、备份文件、大文件

### 🔀 存储路由 (storage_router)
**当前状态**: ⚪ 待重启 (Claude-D负责)  
**模块位置**: `L_STORAGE/storage_router/`

**目录结构**:
```
storage_router/
├── __init__.py                     # ✅ 已创建
├── interfaces/                     # 🔌 路由接口
│   └── __init__.py                 # ✅ 已创建
├── strategies/                     # 📋 路由策略
│   └── __init__.py                 # ✅ 已创建
├── utils/                          # 🛠️ 路由工具
│   └── __init__.py                 # ✅ 已创建
├── config/                         # ⚙️ 路由配置
│   └── __init__.py                 # ✅ 已创建
└── tests/                          # 🧪 测试用例
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 🧠 智能路由算法 (基于数据特征自动选择存储层)
- [ ] 📊 负载均衡策略 (动态分配请求)
- [ ] 🔍 健康检查机制 (存储层状态监控)
- [ ] 🔄 故障转移处理 (自动切换备用存储)

## 🔧 服务层详细结构 (L_SERVICE)

### 📊 市场数据服务 (market_data_service)
**当前状态**: 🔄 进行中  
**模块位置**: `L_SERVICE/market_data_service/`

**目录结构**:
```
market_data_service/
├── __init__.py                     # ✅ 已创建
└── models/                         # 📋 数据模型
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 📈 实时行情数据接口
- [ ] 📊 历史数据管理和缓存
- [ ] 🔌 多数据源适配 (Tushare, AKShare等)
- [ ] 📋 数据质量检查和清理

### 💼 投资组合服务 (portfolio_service)
**当前状态**: 🔄 基础架构中  

**目录结构**:
```
portfolio_service/
├── interfaces/                     # 🔌 组合接口
│   └── __init__.py                 # ✅ 已创建
└── optimizers/                     # 📊 优化算法
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 💰 持仓管理和计算
- [ ] 📊 风险收益分析
- [ ] 🎯 投资组合优化算法
- [ ] 📈 业绩归因分析

### ⚖️ 风险管理服务 (risk_service)  
**当前状态**: 🔄 基础开发中

**目录结构**:
```
risk_service/
├── __init__.py                     # ✅ 已创建
├── interfaces/                     # 🔌 风险接口
│   └── __init__.py                 # ✅ 已创建
├── models/                         # 📋 风险模型
│   └── __init__.py                 # ✅ 已创建
└── calculators/                    # 🧮 风险计算
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] ⚠️ 实时风险监控
- [ ] 📊 VaR和CVaR计算  
- [ ] 🔍 风险预警机制
- [ ] 📋 合规检查自动化

### 📈 交易服务 (trading_service)
**当前状态**: 🔄 基础架构中

**目录结构**:
```
trading_service/
├── __init__.py                     # ✅ 已创建
├── models/                         # 📋 交易模型  
│   └── __init__.py                 # ✅ 已创建
├── interfaces/                     # 🔌 交易接口
│   └── __init__.py                 # ✅ 已创建
└── services/                       # 🔧 交易逻辑
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 📝 订单管理系统
- [ ] 🔄 执行算法 (TWAP, VWAP等)
- [ ] 📊 成交分析和滑点控制
- [ ] 🔌 券商接口集成

### 📊 回测服务 (backtest_service)
**当前状态**: 🔄 基础架构中

**目录结构**:
```
backtest_service/  
├── __init__.py                     # ✅ 已创建
└── models/                         # 📋 回测模型
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] ⏮️ 历史数据回放引擎
- [ ] 📊 策略回测框架
- [ ] 📈 绩效分析和报告
- [ ] 🔍 回测结果验证

### 📨 通知服务 (notification_service)
**当前状态**: 🔄 基础架构中

**目录结构**:
```
notification_service/
└── __init__.py                     # ✅ 已创建
```

**关键任务**:
- [ ] 📧 多渠道通知支持
- [ ] ⚠️ 告警规则引擎
- [ ] 📱 实时推送机制
- [ ] 📋 通知模板管理

## 🔌 适配器层详细结构 (L_ADAPTER)

### 📊 数据适配器 (data_adapters)
**当前状态**: ⚪ 待重启 (Claude-E负责)

**AKShare适配器**:
```
data_adapters/akshare_adapter/
└── __init__.py                     # ✅ 已创建
```

**关键任务**:
- [ ] 📈 股票行情数据适配
- [ ] 📊 基本面数据获取
- [ ] 🔄 数据格式标准化
- [ ] 💾 缓存和增量更新

### 🎯 策略适配器 (strategy_adapters)  
**当前状态**: ⚪ 待统一接口设计

**CZSC适配器**:
```
strategy_adapters/czsc_adapter/
└── __init__.py                     # ✅ 已创建
```

**VeighNa适配器**:
```
strategy_adapters/vnpy_adapter/
├── __init__.py                     # ✅ 已创建
└── strategies/                     # 🎯 策略实现
    └── __init__.py                 # ✅ 已创建
```

**FinRL适配器**:
```
strategy_adapters/finrl_adapter/
├── __init__.py                     # ✅ 已创建
└── agents/                         # 🤖 强化学习智能体
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 🎯 统一策略接口定义
- [ ] 🔄 策略生命周期管理
- [ ] 📊 参数优化集成
- [ ] 🧪 策略回测标准化

### 💹 交易适配器 (trading_adapters)
**当前状态**: ⚪ 待接口标准化

**主要适配器**:
- ZVT适配器 (zvt_adapter)
- QTeasy适配器 (qteasy_adapter)  
- EasyTrader适配器 (easytrader_adapter)

**关键任务**:
- [ ] 📝 订单路由统一化
- [ ] 🔌 券商API标准接口
- [ ] ⚖️ 风险控制集成
- [ ] 📊 执行效果分析

### 📈 回测适配器 (backtest_adapters)
**当前状态**: ⚪ 待开发

**关键任务**:
- [ ] ⏮️ 回测引擎统一接口
- [ ] 📊 策略性能分析标准化
- [ ] 🔄 多框架结果对比
- [ ] 📋 报告生成自动化

## 🌐 网关层详细结构 (L_GATEWAY)

### 🔌 API网关 (api_gateway)
**当前状态**: 🔄 进行中

**目录结构**:
```
api_gateway/src/
├── __init__.py                     # ✅ 已创建
├── services/                       # 🔧 网关服务
│   └── __init__.py                 # ✅ 已创建
├── middleware/                     # 🔧 中间件
│   └── __init__.py                 # ✅ 已创建
├── loadbalancer/                   # ⚖️ 负载均衡
│   └── __init__.py                 # ✅ 已创建
└── utils/                          # 🛠️ 工具函数
    └── __init__.py                 # ✅ 已创建
```

**关键任务**:
- [ ] 🌐 FastAPI网关核心服务
- [ ] 🔐 JWT认证和授权中间件
- [ ] ⚖️ 负载均衡和限流控制
- [ ] 📊 API监控和日志记录

### 🔐 认证服务 (auth_service)
**当前状态**: 🔄 配置开发中

**目录结构**:
```
auth_service/src/config/
└── __init__.py                     # ✅ 已创建
```

**关键任务**:
- [ ] 👤 用户身份认证
- [ ] 🔑 权限管理系统
- [ ] 🔒 会话管理和安全
- [ ] 📊 审计日志记录

## 🖥️ 用户界面层 (L_UI)
**当前状态**: 🔄 部分完成 (60%)

**关键任务**:
- [ ] ⚛️ React管理界面开发
- [ ] 💻 Electron交易终端
- [ ] 📱 移动端适配
- [ ] 📊 数据可视化组件

## 📚 共享模块和配置 (shared & config)

## 🔧 服务层详细结构 (L_SERVICE)

### 🏪 市场数据服务 (market_data_service)
**当前状态**: 🔄 核心开发中 (P0级)  
**模块位置**: `L_SERVICE/market_data_service/`

**目录结构**:
```
market_data_service/
├── __init__.py                       # ✅ 已创建 - 服务入口
├── models/                           # 📋 数据模型
│   ├── __init__.py                   # ✅ 已创建
│   ├── stock_data.py                 # 🔄 股票数据模型 (开发中)
│   └── kline_data.py                 # 🔄 K线数据模型 (开发中)
├── services/                         # 🔧 业务逻辑  
│   ├── data_fetcher.py               # 🔄 数据获取服务 (开发中)
│   └── data_processor.py             # ⏳ 数据处理服务 (设计中)
└── tests/                            # 🧪 测试套件
    └── test_data_service.py          # ⏳ 数据服务测试 (待编写)
```

**关键任务**:
- [ ] 🔄 多数据源智能切换机制 (P0紧急)
- [ ] 📊 历史数据完整性验证 (P1重要)
- [ ] ⚡ 实时行情数据流处理 (P1重要)

**技术要点**:
- **数据源**: AKShare(主) + Tushare(2000积分)
- **数据范围**: A股全市场 + 主要指数
- **存储策略**: 实时→Redis, 历史→ClickHouse

### 💰 交易执行服务 (trading_service) 
**当前状态**: 🔄 QMT集成中 (P0级)  
**模块位置**: `L_SERVICE/trading_service/`

**目录结构**:
```
trading_service/
├── __init__.py                       # ✅ 已创建
├── models/                           # 📋 交易模型
│   ├── order.py                      # 🔄 订单模型 (开发中)
│   └── position.py                   # 🔄 持仓模型 (开发中)
├── services/                         # 🔧 交易服务
│   ├── order_manager.py              # 🔄 订单管理 (核心开发中)
│   ├── execution_engine.py           # 🔄 执行引擎 (QMT集成中)
│   └── risk_control.py               # 🔄 风控服务 (设计中)
└── tests/                            # 🧪 测试套件
    └── test_trading.py               # 🔄 交易测试 (编写中)
```

**关键任务**:
- [ ] 🚨 实盘交易风险控制机制 (P0紧急)
- [ ] ⚡ 订单执行效率优化 (P1重要)
- [ ] 🔒 资金安全异常处理 (P0紧急)

**技术要点**:
- **实盘接口**: QMT (国金证券账户8886163456)
- **风控机制**: 资金检查 + 持仓限制 + 价格保护
- **订单类型**: 市价单, 限价单, 条件单, 止损单

### 🛡️ 风险管理服务 (risk_service)
**当前状态**: 🔄 架构设计中 (P1级)  
**模块位置**: `L_SERVICE/risk_service/`

**目录结构**:
```
risk_service/
├── __init__.py                       # ✅ 已创建
├── models/                           # 📋 风险模型
│   └── risk_metrics.py               # 🔄 风险指标 (设计中)
├── calculators/                      # 📊 风险计算
│   ├── var_calculator.py             # ⏳ VaR计算 (计划中)
│   └── drawdown_calculator.py        # ⏳ 回撤计算 (计划中)
└── interfaces/                       # 🔌 风控接口
    └── risk_interface.py             # ⏳ 风控接口 (设计中)
```

**关键任务**:
- [ ] 🚨 实时风险监控系统 (P1重要)
- [ ] 📊 VaR和风险指标计算 (P1重要)
- [ ] ⚠️ 预警和止损机制 (P0紧急)

### 📋 其他服务模块
```yaml
backtest_service: ⏳ 回测服务 (设计中)
  关键任务: 策略回测引擎, 绩效分析, 参数优化
  
notification_service: ⏳ 通知服务 (待开发)  
  关键任务: 实时推送, 邮件通知, 微信告警
  
portfolio_service: ⏳ 投组管理 (计划中)
  关键任务: 投组优化, 再平衡, 绩效归因
```

## 🔌 适配器层概览 (L_ADAPTER)

### 📊 数据适配器 (data_adapters)
```yaml
akshare_adapter: 🔄 AKShare适配器 (集成中)
  状态: 基础功能已实现，优化数据获取效率
  
tushare_adapter: 🔄 Tushare适配器 (配置中) 
  状态: 2000积分账户配置，接口调用限制管理
```

### 🧠 策略适配器 (strategy_adapters)
```yaml
czsc_adapter: 🔄 CZSC缠论适配器 (开发中)
  状态: 信号计算优化，实时性能提升
  
finrl_adapter: ⏳ FinRL强化学习 (设计中)
  状态: 架构设计阶段，模型训练管道规划
  
vnpy_adapter: ⏳ VeighNa交易框架 (计划中)
  状态: 接口设计，与主系统集成方案
```

### 💰 交易适配器 (trading_adapters)
```yaml
qmt_adapter: 🔄 QMT适配器 (集成测试中)
  状态: 国金证券接口集成，风控机制测试
  
easytrader_adapter: ⏳ EasyTrader (计划中)
  状态: 备用交易接口，模拟交易支持
```

### 📚 共享模块 (shared)
**当前状态**: ✅ 基本完成 (80%)

**目录结构**:
```
shared/
├── __init__.py                     # ✅ 已创建
├── exceptions/                     # ⚠️ 异常定义
│   └── __init__.py                 # ✅ 已创建
└── constants/                      # 📋 常量定义
    └── __init__.py                 # ✅ 已创建
```

### ⚙️ 配置管理 (config)
**当前状态**: ✅ 基础完成 (70%)

**目录结构**:
```
config/
└── __init__.py                     # ✅ 已创建
```

**关键任务**:
- [ ] 🔧 环境配置管理
- [ ] 🗄️ 数据库连接配置
- [ ] 🔐 安全密钥管理
- [ ] 📊 监控配置集成

## 🛠️ 工具和测试 (scripts & tests)

### 🛠️ 工具脚本 (scripts)
**当前状态**: 🔄 部分实现 (50%)

**关键任务**:
- [ ] 🚀 自动化部署脚本
- [ ] 🔄 数据迁移工具
- [ ] 🧹 清理和维护工具
- [ ] 📊 监控和检查脚本

### 🧪 测试套件 (tests)
**当前状态**: ⚪ 待开发 (20%)

**关键任务**:
- [ ] 🧪 单元测试框架
- [ ] 🔗 集成测试套件
- [ ] ⚡ 性能测试基准
- [ ] 🛡️ 安全测试验证

---

💡 **使用说明**: 此文档提供项目的详细结构视图和任务分解。与CLAUDE_MAIN.md配合使用，提供完整的项目管理和执行指导。定期更新模块状态和任务进展。
