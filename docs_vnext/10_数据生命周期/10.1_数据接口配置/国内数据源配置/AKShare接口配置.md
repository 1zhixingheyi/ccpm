# AKShare 接口配置

## 特性

- 开源免费，接口覆盖面广
- 无 token（部分模块需额外依赖）

## 推荐参数

```yaml
timeout: 15
retry:
  max_retries: 2
  backoff: fixed
  backoff_seconds: 1
rate_limit:
  per_minute: 600
```

## 常见问题

- 字段命名与频繁更新：注意版本差异与列名变动
- 返回结构不稳定：建议增加校验与容错

