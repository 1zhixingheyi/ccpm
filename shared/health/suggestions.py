#!/usr/bin/env python3
# -*- coding: utf-8 -*-

def build_suggestion(service: str, error_message: str | None) -> str:
    service = service.lower()
    if service == "redis":
        return (
            "检查 REDIS_HOST/PORT/PASSWORD；开发环境建议设置密码；"
            "连接超时建议≥2s。若为本机，请确认服务已启动并端口未被占用。"
        )
    if service == "mysql":
        return (
            "检查 MYSQL_HOST/PORT/USER/PASSWORD/DATABASE；执行 SELECT 1 验证连通；"
            "确保字符集与时区设置正确，连接超时≥2s。"
        )
    if service == "clickhouse":
        return (
            "优先使用 TCP:9000，不通则回退 HTTP:8123；WSL 启动示例："
            "wsl -d Ubuntu-22.04 -- sudo systemctl start clickhouse-server。"
        )
    if service == "minio":
        return (
            "校验 MINIO_ACCESS_KEY/SECRET_KEY/PORT/SECURE；使用 list_buckets() 验证权限与连通性；"
            "如为本机，确认服务已启动且端口未被占用。"
        )
    return "检查主机/端口/凭证与网络连通性，并查看应用日志获取详细错误原因。"

