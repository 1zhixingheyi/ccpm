# HOT 层（Redis）

- 用途：实时行情、信号缓存、会话
- TTL：按业务设置 5m/30m/1d
- 数据模型：key-space 规范与压缩
- 高可用：主从+Sentinel/Cluster

