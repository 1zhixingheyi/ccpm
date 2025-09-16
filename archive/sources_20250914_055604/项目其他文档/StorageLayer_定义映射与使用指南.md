> 本文已合并至 vNext：../../docs_vnext/70_报告存档/文档管理报告/Misc/StorageLayer_定义映射与使用指南.md

# StorageLayer 定义映射与使用指南

创建时间: 2025-09-06  
创建依据: 阶段二多专家评估建议 (评分4.18/5)  
维护责任: 量化架构组 + AI智能体专家  
版本: v1.0

目标: 明确 StorageLayer 的三种定义、各自职责与映射关系，避免强制统一带来的灵活性与性能损失。

---

## 三重定义概览

- 权威层(配置契约，dataclass): `L_STORAGE/interfaces/storage_types.py:198`
- 路由层(传输与API，str+Enum): `L_STORAGE/storage_router/models/storage_models.py:20`
- 管理层(内部控制，Enum): `L_STORAGE/managers/unified_storage_manager.py:69`

```yaml
L_STORAGE/
├── interfaces/storage_types.py:198          # 权威层：配置契约
├── storage_router/models/storage_models.py:20  # 路由层：传输/枚举
└── managers/unified_storage_manager.py:69   # 管理层：内部控制
```

对比要点:
- 值定义: 权威层=配置对象; 路由层=redis/clickhouse/mysql/minio; 管理层=hot/warm/cool/cold
- 使用场景: 权威层=接口契约与配置; 路由层=HTTP/API与路由决策; 管理层=内部逻辑与性能关键路径

---

## 使用建议

1) 何时使用权威层(dataclass)
- 接口设计与契约定义、配置管理与校验、元数据传递、跨模块的类型安全

2) 何时使用路由层(str+Enum)
- HTTP API 参数、配置文件/环境变量、路由策略选择、外部系统集成

3) 何时使用管理层(Enum)
- 内部逻辑控制、算法实现、性能关键路径与内存操作

---

## 类型转换与映射

- 管理层(Enum) <-> 路由层(str+Enum)
- 路由层(str+Enum) -> 权威层(dataclass 配置字典)
- 批量转换与一致性校验

对应实现: `L_STORAGE/storage_layer_converter.py`

关键接口:
- `manager_to_router(manager_layer) -> RouterStorageLayer`
- `router_to_manager(router_layer) -> ManagerStorageLayer`
- `router_to_interface_config(router_layer) -> Dict[str, Any]`
- `validate_layer_consistency() -> Dict[str, bool]`

映射表(语义值):
- 管理层 hot/warm/cool/cold ↔ 路由层 redis/clickhouse/mysql/minio

---

## 示例

路由层参数处理示例:

```python
from L_STORAGE.storage_router.models.storage_models import StorageLayer

async def store_data(layer: StorageLayer, data: dict):
    if layer == StorageLayer.HOT:      # "redis"
        ...
    elif layer == StorageLayer.WARM:   # "clickhouse"
        ...
```

内部逻辑控制示例:

```python
from L_STORAGE.managers.unified_storage_manager import StorageLayer

def choose(size: int) -> StorageLayer:
    if size < 1_000_000:
        return StorageLayer.HOT
    elif size < 100_000_000:
        return StorageLayer.WARM
    else:
        return StorageLayer.COOL
```

---

## 约定与注意事项

- 三层定义各司其职，不强行合并为单一定义。
- 新增存储介质时，按三层分别补充：管理层枚举、路由层枚举值、权威层配置结构与转换映射。
- 统一通过 `storage_layer_converter` 进行跨层转换与一致性校验。


