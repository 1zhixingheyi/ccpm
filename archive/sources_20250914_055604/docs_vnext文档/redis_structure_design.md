> 本文已合并至 vNext：../../docs_vnext/10_数据生命周期/10.4_四层存储架构/redis_structure_design.md


# Redis键命名规范和结构定义
# 基于四层存储架构HOT层设计

## 实时行情数据
redis_realtime:stock:{ts_code}           # 个股实时行情 Hash结构
redis_realtime:index:{index_code}        # 指数实时行情 Hash结构
redis_realtime:market_status             # 市场状态 String结构

## 实时交易数据  
redis_trading:orders:{account_id}        # 账户委托单 List结构
redis_trading:positions:{account_id}     # 账户持仓 Hash结构
redis_trading:account:{account_id}       # 账户信息 Hash结构

## 缓存数据
redis_cache:stock_basic                  # 股票基本信息缓存 Hash结构
redis_cache:trading_calendar             # 交易日历缓存 Set结构
redis_cache:industry_classification      # 行业分类缓存 Hash结构

## 系统配置
redis_config:data_sources                # 数据源配置 Hash结构
redis_config:system_status               # 系统状态 Hash结构
redis_config:rate_limits                 # API限流配置 Hash结构

## 临时数据
redis_temp:download_tasks                # 下载任务队列 List结构
redis_temp:error_logs                    # 错误日志 List结构
redis_temp:notifications                 # 通知消息 List结构
        
