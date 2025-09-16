# 03 模块 - 入口

分层模块与专题：
- L_ADAPTER 层 → ./L_ADAPTER层/
  - V2_ADAPTER_DEVELOPMENT_GUIDE.md
  - QMT/（如：QMT_API_标准使用模板 等）
- L_SERVICE 层 → ./L_SERVICE层/
- L_STORAGE 层 → ./L_STORAGE层/
- 策略开发 → ./策略开发/
  - HYBRID_STRATEGY_SPECIFICATIONS.md
- 集成示例 → ./集成/
  - THIRD_PARTY_INTEGRATION_EXAMPLES.md

推荐阅读路径
1) L_ADAPTER 层（统一适配与外部接口）
2) L_STORAGE 层（连接与健康、性能验证）
3) 策略开发（规范与混合策略规格）
4) 集成示例（第三方库对接样例）

说明：各专题目录维护自身清单。

## 模块契约（必要信息）
- L_ADAPTER：统一接口（拉取/推送/认证），数据源优先级与备用链路
- L_SERVICE：编排与业务规则，接口幂等与错误码
- L_STORAGE：四层职责、存储/TTL/分区策略、路由原则
- 横切关注点：日志/指标/追踪、安全/权限、配置发现

## 非功能性目标
- 性能：核心查询P95<300ms，批处理吞吐可配置
- 可用性：P0服务 99.95%；其余 99.9%
- 可维护性：模块内聚，清晰依赖与测试覆盖
