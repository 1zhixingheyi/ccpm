#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Compute merge coverage from old docs to vNext docs, producing:
- docs/dedup/merge_map.json      : mapping of sentences/code blocks to targets
- docs/dedup/merge_coverage.json : per-file coverage & unmerged list
- docs/dedup/redirect_plan.json  : old_file -> vNext target (only if coverage=100%)

Coverage definition (strict):
- Every paragraph sentence and every code block md5 in an old doc must:
  A) map to an equivalent content in vNext, or
  B) be marked as discarded by ADR (not automated; placeholder hook), or
  C) be whitelisted (non-content blocks like ToC/license)

Usage:
  python scripts/docs_merge_check.py --text-threshold 0.98
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Any, List

import sys
from pathlib import Path

# 添加当前脚本目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))
from docs_tools.common import dump_json, sim_ratio


ROOT = Path(__file__).resolve().parents[4]  # 回到项目根目录
DEDUP = ROOT / "docs" / "dedup"


def load_chunks() -> Dict[str, Any]:
    p = DEDUP / "docs_chunks.json"
    if not p.exists():
        raise SystemExit("docs_chunks.json not found. Run docs_inventory.py first.")
    return json.loads(p.read_text(encoding="utf-8"))


def is_vnext(path: str) -> bool:
    return path.replace("\\", "/").startswith("docs_vnext/")


def sentence_iter(section: Dict[str, Any]) -> List[str]:
    # very light sentence split for Chinese/English mix
    text = "\n".join(p.get("text", "") for p in section.get("paragraphs", []))
    # split by sentence terminators but keep it simple
    import re

    parts = re.split(r"(?<=[。！？!.?])\s+|\n+", text)
    return [s.strip() for s in parts if s and len(s.strip()) > 0]


def build_index_vnext(chunks: Dict[str, Any]) -> Dict[str, Any]:
    idx = {"sentences": [], "codes": []}
    for path, data in chunks.items():
        if not is_vnext(path):
            continue
        for sec in data.get("sections", []):
            for s in sentence_iter(sec):
                idx["sentences"].append({"path": path, "anchor": sec.get("anchor"), "text": s})
            for cb in sec.get("code_blocks", []):
                md5 = cb.get("md5")
                if md5:
                    idx["codes"].append({"path": path, "anchor": sec.get("anchor"), "md5": md5})
    return idx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-threshold", type=float, default=0.98)
    args = ap.parse_args()

    chunks = load_chunks()
    vnext_idx = build_index_vnext(chunks)

    merge_map: Dict[str, Any] = {}
    coverage: Dict[str, Any] = {}
    redirect_plan: Dict[str, str] = {}

    for path, data in chunks.items():
        if is_vnext(path):
            continue

        sent_total = 0
        sent_matched = 0
        code_total = 0
        code_matched = 0
        unmerged: List[str] = []

        sent_map = []
        code_map = []

        for sec in data.get("sections", []):
            # sentences
            for s in sentence_iter(sec):
                sent_total += 1
                best = None
                best_sim = 0.0
                for cand in vnext_idx["sentences"]:
                    sim = sim_ratio(s, cand["text"]) if s and cand["text"] else 0.0
                    if sim > best_sim:
                        best_sim = sim
                        best = cand
                if best and best_sim >= args.text_threshold:
                    sent_matched += 1
                    sent_map.append({"text": s, "target": best, "sim": round(best_sim, 4)})
                else:
                    unmerged.append(f"SENTENCE: {s[:80]}")

            # code blocks (exact md5)
            for cb in sec.get("code_blocks", []):
                md5 = cb.get("md5")
                if not md5:
                    continue
                code_total += 1
                hit = next((c for c in vnext_idx["codes"] if c["md5"] == md5), None)
                if hit:
                    code_matched += 1
                    code_map.append({"md5": md5, "target": hit})
                else:
                    unmerged.append(f"CODE_MD5: {md5}")

        sent_cov = (sent_matched / sent_total) if sent_total else 1.0
        code_cov = (code_matched / code_total) if code_total else 1.0
        all_covered = (sent_total == sent_matched) and (code_total == code_matched)

        merge_map[path] = {"sentences": sent_map, "codes": code_map}
        coverage[path] = {
            "sentences": {"total": sent_total, "matched": sent_matched, "coverage": round(sent_cov, 4)},
            "codes": {"total": code_total, "matched": code_matched, "coverage": round(code_cov, 4)},
            "all_covered": all_covered,
            "unmerged": unmerged,
        }

        if all_covered:
            # pick a primary target (first target used), purely heuristic; real use may prefer a canonical path map
            target = None
            if merge_map[path]["sentences"]:
                target = merge_map[path]["sentences"][0]["target"]["path"]
            elif merge_map[path]["codes"]:
                target = merge_map[path]["codes"][0]["target"]["path"]
            if target:
                redirect_plan[path] = target

    dump_json(DEDUP / "merge_map.json", merge_map)
    dump_json(DEDUP / "merge_coverage.json", coverage)
    dump_json(DEDUP / "redirect_plan.json", redirect_plan)
    print(f"✅ Merge map      : {DEDUP/'merge_map.json'}")
    print(f"✅ Merge coverage : {DEDUP/'merge_coverage.json'}")
    print(f"✅ Redirect plan  : {DEDUP/'redirect_plan.json'}")


if __name__ == "__main__":
    main()

