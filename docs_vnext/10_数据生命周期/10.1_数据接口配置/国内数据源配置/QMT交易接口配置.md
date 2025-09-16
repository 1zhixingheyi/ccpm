# QMT 交易接口配置

## 连接参数

```bash
QMT_HOST=localhost
QMT_PORT=58610
QMT_USERNAME=your_qmt_username
QMT_PASSWORD=your_qmt_password
```

## 建议

- 通道稳定性优先（低延迟网络、固定带宽）
- 与行情接口区分连接池与线程池
- 故障优先降级至查询-only 模式

