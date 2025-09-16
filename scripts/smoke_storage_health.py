#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
存储层 Smoke 健康检查（非侵入、可选依赖）
- 读取 config/configuration_manager.py 的配置
- 分别尝试 Redis / MySQL / ClickHouse / MinIO 的最小连通性检查
- 未安装驱动或服务未启动时，给出清晰的降级提示，不抛出异常

运行:
  python scripts/smoke_storage_health.py
"""

import asyncio
import json
import socket
from contextlib import closing
from datetime import datetime

try:
    from config import configuration_manager as cfg
except Exception:  # 极端环境
    cfg = None


def _tcp_port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
            sock.settimeout(timeout)
            return sock.connect_ex((host, int(port))) == 0
    except Exception:
        return False


async def check_redis():
    result = {"service": "redis", "status": "unknown", "details": {}}
    try:
        conf = cfg.get_redis_config() if cfg else {}
        host = getattr(conf, "host", conf.get("host", "localhost"))
        port = getattr(conf, "port", conf.get("port", 6379))
        details = {"host": host, "port": port}
        if not _tcp_port_open(host, port):
            result.update(status="closed", details=details)
            return result
        try:
            import redis.asyncio as aioredis
            r = aioredis.from_url(f"redis://{host}:{port}/0", decode_responses=True)
            pong = await r.ping()
            result.update(status="ok" if pong else "degraded", details=details)
        except ModuleNotFoundError:
            result.update(status="port-open-driver-missing", details=details)
    except Exception as e:
        result.update(status="error", error=str(e))
    return result


async def check_mysql():
    result = {"service": "mysql", "status": "unknown", "details": {}}
    try:
        conf = cfg.get_mysql_config() if cfg else {}
        host = getattr(conf, "host", conf.get("host", "localhost"))
        port = getattr(conf, "port", conf.get("port", 3306))
        user = getattr(conf, "user", conf.get("user", "root"))
        pwd = getattr(conf, "password", conf.get("password", ""))
        db = getattr(conf, "database", conf.get("database", ""))
        details = {"host": host, "port": port, "user": user, "database": db}
        if not _tcp_port_open(host, port):
            result.update(status="closed", details=details)
            return result
        try:
            import pymysql  # 轻量 MySQL 客户端
            conn = pymysql.connect(host=host, port=int(port), user=user, password=pwd, database=db or None, connect_timeout=1)
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
            conn.close()
            result.update(status="ok", details=details)
        except ModuleNotFoundError:
            result.update(status="port-open-driver-missing", details=details)
        except Exception as e:
            result.update(status="degraded", details=details, error=str(e))
    except Exception as e:
        result.update(status="error", error=str(e))
    return result


async def check_clickhouse():
    result = {"service": "clickhouse", "status": "unknown", "details": {}}
    try:
        conf = cfg.get_clickhouse_config() if cfg else {}
        host = getattr(conf, "host", conf.get("host", "127.0.0.1"))
        tcp_port = int(getattr(conf, "tcp_port", conf.get("tcp_port", 9000)))
        http_port = int(getattr(conf, "port", conf.get("port", 8123)))
        details = {"host": host, "tcp": tcp_port, "http": http_port}
        if not (_tcp_port_open(host, tcp_port) or _tcp_port_open(host, http_port)):
            result.update(status="closed", details=details)
            return result
        try:
            from clickhouse_driver import Client
            client = Client(host=host, port=tcp_port, connect_timeout=1)
            client.execute("SELECT 1")
            result.update(status="ok", details=details)
        except ModuleNotFoundError:
            result.update(status="port-open-driver-missing", details=details)
        except Exception as e:
            result.update(status="degraded", details=details, error=str(e))
    except Exception as e:
        result.update(status="error", error=str(e))
    return result


async def check_minio():
    result = {"service": "minio", "status": "unknown", "details": {}}
    try:
        conf = cfg.get_minio_config() if cfg else {}
        host = getattr(conf, "host", conf.get("host", "localhost"))
        port = int(getattr(conf, "port", conf.get("port", 9001)))
        endpoint = f"{host}:{port}"
        details = {"endpoint": endpoint}
        if not _tcp_port_open(host, port):
            result.update(status="closed", details=details)
            return result
        try:
            from minio import Minio
            access_key = getattr(conf, "access_key", conf.get("access_key", ""))
            secret_key = getattr(conf, "secret_key", conf.get("secret_key", ""))
            client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=False)
            _ = client.list_buckets()
            result.update(status="ok", details=details)
        except ModuleNotFoundError:
            result.update(status="port-open-driver-missing", details=details)
        except Exception as e:
            result.update(status="degraded", details=details, error=str(e))
    except Exception as e:
        result.update(status="error", error=str(e))
    return result


async def main():
    checks = [check_redis(), check_mysql(), check_clickhouse(), check_minio()]
    results = await asyncio.gather(*checks)
    print(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "results": results,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())

