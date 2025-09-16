#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
最小冒烟测试：验证应用可启动与基础端点可用

目标：
- 不依赖外部数据库/WSL/MinIO 等环境
- 仅验证 /、/health、/info 可被访问并返回JSON
- /health 允许 degraded 或 503（但尽量通过补丁返回200）

运行：
  pytest tests/smoke -q
"""

from typing import Any, Dict
import types

from fastapi.testclient import TestClient


def test_smoke_endpoints(monkeypatch):
    import main  # 延迟导入，便于打补丁

    # 轻量化存储层初始化，避免真实外部依赖
    async def _fake_init_storage_layer():
        main.logger.info("[smoke] 使用轻量化存储层初始化")
        main.app.state.storage_connections = {
            "redis_pool": None,
            "mysql_config": {},
            "clickhouse_config": {},
            "minio_config": {},
        }

    # 避免在健康检查中访问外部依赖
    async def _fake_check_storage_health() -> dict:
        # 返回带 details 的降级状态，避免真实外部依赖
        return {
            "status": "degraded",
            "details": {
                "redis": {"status": "unhealthy", "error": "conn refused"},
                "mysql": {"status": "unhealthy", "error": "timeout"},
                "clickhouse": {"status": "unhealthy", "error": "not running"},
                "minio": {"status": "unhealthy", "error": "auth"},
            },
        }

    monkeypatch.setattr(main, "initialize_storage_layer", _fake_init_storage_layer)
    monkeypatch.setattr(main, "check_storage_health", _fake_check_storage_health)

    # 使用 TestClient 触发 lifespan（startup/shutdown）
    with TestClient(main.app) as client:
        # 根路径
        r = client.get("/")
        assert r.status_code == 200
        data: Dict[str, Any] = r.json()
        for key in ("system", "version", "docs", "health"):
            assert key in data

        # 系统信息
        r = client.get("/info")
        assert r.status_code == 200
        info = r.json()
        assert "layers" in info and isinstance(info["layers"], list)

        # 健康检查（允许 degraded）
        r = client.get("/health")
        assert r.status_code in (200, 503)
        health = r.json()
        # 当我们打了 check_storage_health 的补丁时，通常返回200 + degraded
        if r.status_code == 200:
            assert "layers" in health and isinstance(health["layers"], dict)
            assert health["system"] in ("healthy", "degraded")
            # 新增 details 验证
            assert "details" in health and "storage" in health["details"]
            storage_details = health["details"]["storage"]
            for k in ("redis", "mysql", "clickhouse", "minio"):
                assert k in storage_details
        else:
            # 503 时至少应返回结构化的错误信息
            assert "error" in health or "system" in health
