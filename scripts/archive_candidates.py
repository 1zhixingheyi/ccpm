#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
审慎归档候选清单生成器（Dry-run）

用途：
- 遵循“可靠性优先”策略，只列出建议归档的候选文件/目录清单，不进行移动
- 输出到 backup/MANIFEST_<YYYYMMDD>_dryrun.json 供人工确认

运行：
  python scripts/archive_candidates.py

说明：
- 仅匹配构建/测试产物、一次性报告/诊断、临时文件等；源码/配置/测试源码不在候选范围
- 这只是清单（dry-run），不会更改仓库结构
"""

from __future__ import annotations
import os
import re
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]


def exists(path: Path) -> bool:
    try:
        return path.exists()
    except Exception:
        return False


def find_globs(base: Path, patterns: List[str]) -> List[str]:
    out: List[str] = []
    for pat in patterns:
        out.extend([str(p.relative_to(ROOT)) for p in base.rglob(pat) if p.exists()])
    return sorted(set(out))


def scan_candidates() -> Dict[str, Dict]:
    candidates: Dict[str, Dict] = {}

    # 1) 覆盖率与测试产物
    coverage_items: List[str] = []
    for p in [ROOT/".coverage", ROOT/"htmlcov", ROOT/".pytest_cache"]:
        if exists(p):
            coverage_items.append(str(p.relative_to(ROOT)))
    candidates["coverage_artifacts"] = {
        "reason": "构建/测试产物（可再生成）",
        "items": sorted(coverage_items),
        "suggest_action": "move_to_backup"
    }

    # 2) tests 输出目录（保留测试源码，不动 tests 根内 .py 文件）
    test_out_dirs = []
    for d in [ROOT/"tests"/"logs", ROOT/"tests"/"outputs", ROOT/"tests"/"results", ROOT/"tests"/"reports"]:
        if exists(d):
            test_out_dirs.append(str(d.relative_to(ROOT)))
    candidates["test_outputs"] = {
        "reason": "测试运行生成物",
        "items": sorted(test_out_dirs),
        "suggest_action": "move_to_backup"
    }

    # 3) 根目录临时/一次性与常见产物
    temp_names = [
        "nul", "null", "dump.rdb",
        "tmp_*", "temp*", "four_layer_storage_test_*.json",
        "storage_fix_*.log", "storage_health_report_*.json",
        "l_storage_verification.log", "l_storage_verification_report.json",
    ]
    root_temp = []
    for pat in temp_names:
        root_temp.extend([str(p.relative_to(ROOT)) for p in ROOT.glob(pat)])
    candidates["root_temp_and_reports"] = {
        "reason": "一次性/诊断/报告/临时产物",
        "items": sorted(set(root_temp)),
        "suggest_action": "move_to_backup"
    }

    # 4) 根目录一次性测试脚本/文档（建议后续迁往 tests/smoke 或 docs/backup）
    root_oneoffs = []
    root_oneoffs_patterns = [
        "L_STORAGE_功能验证测试.py",
        "L_STORAGE_综合状态验证.py",
        "L_STORAGE_当前状态评估报告.md",
        "test_four_layer_storage.py",
    ]
    for name in root_oneoffs_patterns:
        p = ROOT / name
        if exists(p):
            root_oneoffs.append(str(p.relative_to(ROOT)))
    candidates["root_oneoff_scripts_docs"] = {
        "reason": "一次性测试脚本/报告，建议迁往 tests/smoke 或 backup",
        "items": sorted(root_oneoffs),
        "suggest_action": "review_then_move"
    }

    # 5) L_STORAGE 报告/一次性产物（保留源码与测试源码）
    lstorage = ROOT / "L_STORAGE"
    lstorage_reports = []
    if exists(lstorage):
        lstorage_reports.extend(find_globs(lstorage, [
            "**/*performance_report*.json",
            "**/*performance_summary*.txt",
            "**/*real_test_report*.json",
            "**/storage_scenario_validation_results_*.json",
            "**/L_STORAGE_performance_report_*.json",
            "**/L_STORAGE_performance_summary_*.txt",
            "**/L_STORAGE_real_test_report_*.json",
            "**/L_STORAGE_real_test_summary_*.txt",
            "**/security_report.json",
        ]))
    candidates["l_storage_reports_and_artifacts"] = {
        "reason": "L_STORAGE 报告/一次性产物（源码不在候选范围）",
        "items": sorted(set(lstorage_reports)),
        "suggest_action": "move_to_backup"
    }

    # 6) 明确可整体归档的目录
    dirs_to_archive = []
    for name in ["L_STORAGE-codex审查", "L_STORAGE_backup_before_fix"]:
        p = ROOT / name
        if exists(p):
            dirs_to_archive.append(str(p.relative_to(ROOT)))
    candidates["directories_to_archive"] = {
        "reason": "历史备份/审查副本目录，整体可归档（确认无外部依赖后）",
        "items": sorted(dirs_to_archive),
        "suggest_action": "review_then_move"
    }

    return candidates


def main() -> None:
    candidates = scan_candidates()
    backup_dir = ROOT / "backup"
    backup_dir.mkdir(exist_ok=True, parents=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = backup_dir / f"MANIFEST_{stamp}_dryrun.json"

    payload = {
        "mode": "dry-run",
        "generated_at": stamp,
        "root": str(ROOT),
        "categories": candidates,
        "note": "本清单为候选项，不会自动移动文件；请逐项确认后再执行迁移。"
    }

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"✅ 已生成归档候选清单(dry-run): {out_file}")
    print("👉 请审阅 JSON 并标注需迁移的项，后续将按清单小批量执行。")


if __name__ == "__main__":
    main()

