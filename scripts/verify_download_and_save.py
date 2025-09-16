#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
验证下载与保存（文件）
- 使用 UnifiedDataDownloader 拉取小样本数据
- 保存为 CSV/JSON 到 outputs/

运行:
  python scripts/verify_download_and_save.py
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict

import pandas as pd

from L_STORAGE.download_engines.unified_downloader import UnifiedDataDownloader


def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


async def download_samples() -> Dict[str, Dict]:
    dl = UnifiedDataDownloader()

    # 1) 股票基础信息（小样本）
    basic = await dl.download_stock_basic(limit=5)

    # 2) 日线（小样本）
    daily = await dl.download_stock_daily(symbol="000001", limit=5)

    # 3) 交易日历（小样本）
    cal = await dl.download_trade_calendar(limit=5)

    return {
        "stock_basic": {
            "success": getattr(basic, "success", False),
            "source": getattr(basic, "source", getattr(basic, "data_source", "unknown")),
            "data": getattr(basic, "data", []),
        },
        "stock_daily": {
            "success": getattr(daily, "success", False),
            "source": getattr(daily, "source", getattr(daily, "data_source", "unknown")),
            "data": getattr(daily, "data", []),
        },
        "trade_calendar": {
            "success": getattr(cal, "success", False),
            "source": getattr(cal, "source", getattr(cal, "data_source", "unknown")),
            "data": getattr(cal, "data", []),
        },
    }


def save_outputs(payload: Dict[str, Dict], outdir: Path) -> List[Path]:
    _ensure_dir(outdir)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    written: List[Path] = []

    # 保存 JSON 汇总（兼容日期类型）
    def _default(o):
        try:
            import datetime as _dt
            if isinstance(o, (_dt.datetime, _dt.date)):
                return o.isoformat()
        except Exception:
            pass
        return str(o)

    summary_path = outdir / f"download_summary_{ts}.json"
    summary_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=_default), encoding="utf-8")
    written.append(summary_path)

    # 分表保存 CSV（若有数据）
    for key in ["stock_basic", "stock_daily", "trade_calendar"]:
        data = payload.get(key, {}).get("data", [])
        if isinstance(data, list) and data:
            df = pd.DataFrame(data)
            csv_path = outdir / f"{key}_{ts}.csv"
            df.to_csv(csv_path, index=False, encoding="utf-8-sig")
            written.append(csv_path)
    return written


async def main():
    results = await download_samples()

    # 统计打印
    for name, item in results.items():
        ok = item.get("success", False)
        cnt = len(item.get("data", []) or [])
        src = item.get("source", "unknown")
        print(f"[下载结果] {name:14s} success={ok} records={cnt} source={src}")

    outdir = Path("outputs")
    written = save_outputs(results, outdir)
    print("[保存结果]")
    for p in written:
        print(f"  -> {p}")


if __name__ == "__main__":
    asyncio.run(main())
