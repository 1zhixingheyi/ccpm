#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validate docs_vnext navigation and basic structure.

Checks:
- docs_vnext/说明.md、治理规范.md、导航.yaml 存在
- 导航.yaml 中的每个 path 存在且为 Markdown 文件
- 导航项无重复路径

Usage:
  python scripts/docs_validate_nav.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Set

import yaml


# 脚本位置: docs_vnext/90_文档治理体系_DocSystem/90.3_管理脚本/
# 需要往上3层到达项目根目录
ROOT = Path(__file__).resolve().parents[3]
VNEXT = ROOT / "docs_vnext"
DOC_SYSTEM = VNEXT / "90_文档治理体系_DocSystem"
NAV = DOC_SYSTEM / "导航.yaml"


def ensure_files_exist(paths: List[Path]) -> List[str]:
    missing = []
    for p in paths:
        if not p.exists():
            missing.append(str(p.relative_to(ROOT)))
    return missing


def load_nav() -> dict:
    if not NAV.exists():
        raise SystemExit(f"missing: {NAV}")
    try:
        return yaml.safe_load(NAV.read_text(encoding="utf-8")) or {}
    except Exception as e:
        raise SystemExit(f"failed to parse {NAV.name}: {e}")


def main() -> None:
    problems: List[str] = []

    # 1) 基本文件存在性 - 检查90_文档治理体系_DocSystem目录中的核心文件
    base_missing = ensure_files_exist([
        VNEXT, 
        DOC_SYSTEM,
        DOC_SYSTEM / "90.1_治理规范与说明" / "说明.md", 
        DOC_SYSTEM / "90.1_治理规范与说明" / "治理规范.md", 
        NAV
    ])
    if base_missing:
        problems.append("缺少基础文件/目录: " + ", ".join(base_missing))

    # 2) 导航结构与路径校验
    data = load_nav()
    sections = data.get("sections", [])
    if not isinstance(sections, list) or not sections:
        problems.append("导航.yaml: sections 为空或格式错误")
    else:
        seen: Set[str] = set()
        dup: Set[str] = set()
        bad_paths: List[str] = []

        for sec in sections:
            items = (sec or {}).get("items", [])
            for it in items:
                p = (it or {}).get("path")
                if not p:
                    continue
                if p in seen:
                    dup.add(p)
                seen.add(p)
                # 允许两种写法：
                # 1) 相对 docs_vnext 的路径（推荐）：00_总览/首页.md
                # 2) 显式带前缀：docs_vnext/00_总览/首页.md
                pp = p.replace("\\", "/")
                abs_p = (VNEXT / pp) if not pp.startswith("docs_vnext/") else (ROOT / pp)
                allowed = {".md", ".markdown", ".yaml", ".yml", ".json"}
                if (not abs_p.exists()) or abs_p.suffix.lower() not in allowed:
                    bad_paths.append(p)

        if dup:
            problems.append("导航.yaml: 存在重复路径: " + ", ".join(sorted(dup)))
        if bad_paths:
            problems.append("导航.yaml: 不存在或非Markdown的路径: " + ", ".join(sorted(bad_paths)))

    if problems:
        print("❌ docs_vnext 校验失败：")
        for i, msg in enumerate(problems, 1):
            print(f"  {i}. {msg}")
        sys.exit(1)

    print("✅ docs_vnext 校验通过：基础文件与导航可用")


if __name__ == "__main__":
    main()
