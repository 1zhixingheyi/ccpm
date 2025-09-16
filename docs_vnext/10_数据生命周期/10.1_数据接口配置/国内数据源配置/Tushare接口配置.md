# Tushare 接口配置

## 环境变量

```bash
TUSHARE_TOKEN=your_tushare_token_here
TUSHARE_API_URL=http://api.tushare.pro
```

## 推荐参数

```yaml
timeout: 30
retry:
  max_retries: 3
  backoff: exponential
  backoff_seconds: 1
rate_limit:
  per_minute: 300
  burst: 50
fallback: [akshare]
```

## 常见问题

- token 权限不足：检查积分与权限范围
- 限流：查看 per_minute 限制并增加退避

