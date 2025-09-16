#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QMT 数据源适配器（精简版）

说明：
- 当前用于联调与测试，返回模拟数据结构。
"""

from datetime import datetime
from typing import Any, Dict, List

import pandas as pd

from .base_adapter import BaseDataAdapter, DataSourceInfo, DownloadRequest, DownloadResult


class QMTAdapter(BaseDataAdapter):
    def __init__(self, **config):
        super().__init__("qmt", **config)

    async def initialize(self) -> bool:
        self._initialized = True
        return True

    async def check_availability(self) -> DataSourceInfo:
        return DataSourceInfo(
            name="qmt",
            version=None,
            is_available=True,
            capabilities=["stock_basic", "stock_daily", "trade_calendar"],
            rate_limit=1000,
            auth_required=False,
            last_check=datetime.now(),
        )

    async def download_data(self, request: DownloadRequest) -> DownloadResult:
        start = datetime.now()
        iface = request.interface_name
        params = request.parameters or {}
        limit = int(params.get("limit", 5))

        if iface == "stock_basic":
            df = pd.DataFrame({
                "symbol": ["600000.SH", "600519.SH", "601318.SH"][:limit],
                "name": ["浦发银行", "贵州茅台", "中国平安"][:limit],
                "area": ["上海", "贵州", "深圳"][:limit],
                "industry": ["银行", "白酒", "保险"][:limit],
                "list_date": ["1999-11-10", "2001-08-27", "2007-03-01"][:limit],
            })
        elif iface == "stock_daily":
            symbol = params.get("symbol", "600000")
            dates = pd.date_range(end=datetime.now().date(), periods=limit).strftime("%Y-%m-%d").tolist()
            df = pd.DataFrame({
                "symbol": [symbol] * limit,
                "date": dates,
                "open_price": [12.0 + i for i in range(limit)],
                "high_price": [12.5 + i for i in range(limit)],
                "low_price": [11.5 + i for i in range(limit)],
                "close_price": [12.2 + i for i in range(limit)],
                "volume": [150000 * (i + 1) for i in range(limit)],
            })
        elif iface == "trade_calendar":
            dates = pd.date_range(end=datetime.now().date(), periods=limit).strftime("%Y-%m-%d").tolist()
            df = pd.DataFrame({
                "date": dates,
                "is_open": [1] * limit,
            })
        else:
            df = pd.DataFrame()

        elapsed = (datetime.now() - start).total_seconds()
        return DownloadResult(
            success=True,
            data=df,
            data_source=self.name,
            interface_name=iface,
            request_time=start,
            response_time=elapsed,
            record_count=len(df),
        )

    def get_supported_interfaces(self) -> List[str]:
        return ["stock_basic", "stock_daily", "trade_calendar"]

    async def download_stock_basic(self, **params) -> Dict[str, Any]:
        res = await self.download_data(DownloadRequest("stock_basic", params, self.name))
        return {"success": res.success, "data": res.data, "message": "ok" if res.success else res.error_message}

    async def download_stock_daily(self, symbol: str, **params) -> Dict[str, Any]:
        p = {"symbol": symbol, **params}
        res = await self.download_data(DownloadRequest("stock_daily", p, self.name))
        return {"success": res.success, "data": res.data, "message": "ok" if res.success else res.error_message}

    async def download_trade_calendar(self, **params) -> Dict[str, Any]:
        res = await self.download_data(DownloadRequest("trade_calendar", params, self.name))
        return {"success": res.success, "data": res.data, "message": "ok" if res.success else res.error_message}


def create_qmt_adapter(**config) -> QMTAdapter:
    return QMTAdapter(**config)

