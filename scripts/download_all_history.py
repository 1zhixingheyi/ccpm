#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
下载与保存全量历史数据（四层存储友好）

用途：
- 统一编排各数据接口的“历史数据下载与落库”流程：
  - 龙虎榜/资金流向（依赖 MarketDataDownloadService，支持四层存储降级策略）
  - 龙虎榜 Top List（依赖 Top_ListService + FinancialDataStorage）
  - 分红送股（依赖 DividendService + FinancialDataStorage）

运行：
  python scripts/download_all_history.py --start 20100101 --end 20251231 --symbols 000001.SZ,000002.SZ

说明：
- 默认按较保守的并发与速率控制，避免触发第三方API限流
- 要求事先配置好存储（MySQL/ClickHouse/Redis）与 Tushare/AKShare 等 Token
"""

import argparse
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

# 路径导入
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# 配置与服务导入
from config.configuration_manager import get_service_config
from L_SERVICE.market_data_service.services.market_data_download_service import (
    MarketDataDownloadService,
    market_data_download_service,
)
from L_SERVICE.financial_data_service.services.top_list_service import Top_ListService
from L_SERVICE.financial_data_service.services.dividend_service import DividendService


logger = logging.getLogger("download_all_history")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def _date_range(start: str, end: str) -> List[str]:
    s = datetime.strptime(start, "%Y%m%d").date()
    e = datetime.strptime(end, "%Y%m%d").date()
    cur = s
    days = []
    while cur <= e:
        days.append(cur.strftime("%Y%m%d"))
        cur += timedelta(days=1)
    return days


async def download_lhb_and_fundflow(symbols: List[str], start: str, end: str) -> Dict[str, Any]:
    svc: MarketDataDownloadService = market_data_download_service
    await svc.initialize()
    try:
        # 完整市场数据（包含：历史龙虎榜、个股龙虎榜统计、个股资金流向）
        return await svc.download_complete_market_data(symbols=symbols, start_date=start, end_date=end)
    finally:
        await svc.cleanup()


async def download_top_list_full(start: str, end: str, concurrency: int = 3) -> Dict[str, Any]:
    """逐日抓取 Top List 并落库（MySQL/ClickHouse 由 FinancialDataStorage 决定）。"""
    service = Top_ListService()
    dates = _date_range(start, end)
    sem = asyncio.Semaphore(concurrency)

    total = {"success": 0, "failed": 0}

    async def _run(day: str):
        async with sem:
            try:
                # Top_ListService 接口参数通过 **kwargs 直通至适配器
                # tushare.top_list 支持 trade_date（单日），高频迭代
                res = await service.get_top_list_data(trade_date=day)
                if res.get("success"):
                    total["success"] += 1
                else:
                    total["failed"] += 1
            except Exception as e:
                logger.warning(f"TOP_LIST {day} 下载失败: {e}")
                total["failed"] += 1
            await asyncio.sleep(0.5)  # 轻微限速

    await asyncio.gather(*[_run(d) for d in dates])
    return {"task": "top_list", **total, "days": len(dates)}


async def download_dividend_full(start_year: int, end_year: int, concurrency: int = 2) -> Dict[str, Any]:
    service = DividendService()
    sem = asyncio.Semaphore(concurrency)

    total = {"success": 0, "failed": 0}

    async def _run(year: int):
        async with sem:
            try:
                # DividendService 接口支持 ann_date（YYYYMMDD），按年拉取
                res = await service.get_dividend_data(ann_date=f"{year}0101")
                if res.get("success"):
                    total["success"] += 1
                else:
                    total["failed"] += 1
            except Exception as e:
                logger.warning(f"DIVIDEND {year} 下载失败: {e}")
                total["failed"] += 1
            await asyncio.sleep(0.8)  # 限速

    await asyncio.gather(*[_run(y) for y in range(start_year, end_year + 1)])
    return {"task": "dividend", **total, "years": end_year - start_year + 1}


async def main_async(start: str, end: str, symbols: Optional[List[str]] = None) -> None:
    # 符号列表默认选用下载服务内的活跃股票集合（示例蓝筹），避免一次性全市场过量抓取
    svc_cfg = get_service_config("market_data")
    symbols = symbols or []
    if not symbols:
        # 兜底：使用下载服务内置活跃列表
        dl = market_data_download_service
        symbols = dl._get_active_symbols()

    logger.info(f"下载范围: {start} ~ {end}; 股票数: {len(symbols)}")

    # 1) 龙虎榜 + 资金流向（服务内含批量、质量校验、四层存储）
    lhb_fund_result = await download_lhb_and_fundflow(symbols, start, end)
    logger.info(f"完整市场数据下载完成: {lhb_fund_result.get('summary', lhb_fund_result)}")

    # 2) Top List（逐日）
    top_list_result = await download_top_list_full(start, end)
    logger.info(f"TopList 下载完成: {top_list_result}")

    # 3) Dividend（逐年）
    start_year = int(start[:4])
    end_year = int(end[:4])
    dividend_result = await download_dividend_full(start_year, end_year)
    logger.info(f"Dividend 下载完成: {dividend_result}")

    # 汇总
    summary = {
        "range": f"{start}~{end}",
        "symbols": len(symbols),
        "lhb_fund": lhb_fund_result,
        "top_list": top_list_result,
        "dividend": dividend_result,
        "finished_at": datetime.now().isoformat(),
    }
    print("\n===== 历史数据抓取汇总 =====")
    print(summary)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="下载与保存全量历史数据")
    p.add_argument("--start", required=False, default="20100101", help="开始日期 YYYYMMDD")
    p.add_argument("--end", required=False, default=datetime.now().strftime("%Y%m%d"), help="结束日期 YYYYMMDD")
    p.add_argument("--symbols", required=False, default="", help="逗号分隔的股票代码列表，如 000001.SZ,000002.SZ")
    return p.parse_args()


def main():
    args = parse_args()
    symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
    asyncio.run(main_async(args.start, args.end, symbols or None))


if __name__ == "__main__":
    main()

