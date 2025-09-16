#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate documentation inventory and chunks (sections/paragraphs/code blocks).

Outputs (under docs/dedup/):
- docs_inventory.json   : per-file metadata
- docs_chunks.json      : per-file parsed sections (+ paragraphs/code blocks)

Usage:
  python scripts/docs_inventory.py
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any

import sys
from pathlib import Path

# 添加当前脚本目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))
from docs_tools.common import iter_docs, normalize_text, split_markdown, file_meta, dump_json


ROOT = Path(__file__).resolve().parents[4]  # 回到项目根目录
OUT_DIR = ROOT / "docs" / "dedup"


def parse_file(p: Path) -> Dict[str, Any]:
    text = p.read_text(encoding="utf-8", errors="ignore")
    norm = normalize_text(text)
    sections = []
    if p.suffix.lower() in {".md", ".markdown"}:
        secs = split_markdown(norm)
        for s in secs:
            sections.append(
                {
                    "level": s.level,
                    "title": s.title,
                    "anchor": s.anchor,
                    "start": s.start_line,
                    "end": s.end_line,
                    "md5": s.md5,
                    "paragraphs": [
                        {
                            "start": pp.start_line,
                            "end": pp.end_line,
                            "md5": pp.md5,
                            "text": pp.text,
                        }
                        for pp in s.paragraphs
                    ],
                    "code_blocks": [
                        {
                            "lang": cb.lang,
                            "start": cb.start_line,
                            "end": cb.end_line,
                            "md5": cb.md5,
                            "code": cb.code,
                        }
                        for cb in s.code_blocks
                    ],
                }
            )
    else:
        # treat non-markdown text as one section
        sections.append(
            {
                "level": 1,
                "title": p.name,
                "anchor": p.stem.lower(),
                "start": 1,
                "end": len(norm.splitlines()),
                "md5": "",
                "paragraphs": [
                    {
                        "start": 1,
                        "end": len(norm.splitlines()),
                        "md5": "",
                        "text": norm,
                    }
                ],
                "code_blocks": [],
            }
        )
    return {
        "meta": file_meta(p),
        "sections": sections,
    }


def main() -> None:
    inventory = []
    chunks: Dict[str, Any] = {}
    for p in iter_docs(ROOT):
        rel = str(p.relative_to(ROOT).as_posix())
        inventory.append(file_meta(p))
        chunks[rel] = parse_file(p)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dump_json(OUT_DIR / "docs_inventory.json", inventory)
    dump_json(OUT_DIR / "docs_chunks.json", chunks)
    print(f"✅ Inventory: {OUT_DIR/'docs_inventory.json'}")
    print(f"✅ Chunks   : {OUT_DIR/'docs_chunks.json'}")


if __name__ == "__main__":
    main()

