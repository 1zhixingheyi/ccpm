#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
真连通冒烟测试（可选开关）

说明：
- 仅当环境变量 LIVE_STORAGE_SMOKE=1 时才执行；
- 使用真实配置尝试连接 Redis/MySQL/ClickHouse/MinIO；
- 不打补丁覆盖健康检查逻辑，但避免在 startup 中触发外部服务自启动；

运行：
  LIVE_STORAGE_SMOKE=1 pytest tests/smoke/test_storage_live.py -q
"""

import os
import pytest
from fastapi.testclient import TestClient


skip_live = os.getenv("LIVE_STORAGE_SMOKE", "0") != "1"


@pytest.mark.skipif(skip_live, reason="LIVE_STORAGE_SMOKE != 1")
def test_health_live_all_healthy(monkeypatch):
    import main

    # 避免在 startup 中触发外部服务自启动（如 WSL/QMT），仅设置最小状态占位
    async def _no_op_init_storage_layer():
        main.logger.info("[live] 跳过外部服务自启动，仅使用真实配置做健康检查")
        main.app.state.storage_connections = {}

    monkeypatch.setattr(main, "initialize_storage_layer", _no_op_init_storage_layer)

    with TestClient(main.app) as client:
        r = client.get("/health")
        assert r.status_code == 200, r.text
        data = r.json()

        assert "layers" in data and data["layers"].get("storage") == "healthy", data
        assert "details" in data and "storage" in data["details"], data

        storage = data["details"]["storage"]
        for svc in ("redis", "mysql", "clickhouse", "minio"):
            assert svc in storage, data
            assert storage[svc].get("status") == "healthy", storage

