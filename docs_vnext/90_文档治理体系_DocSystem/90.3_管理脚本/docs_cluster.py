#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cluster documentation sections/sentences with a staged pipeline:
- Candidate generation: heading/title token overlap
- Strict match: difflib ratio for paragraphs; code blocks matched by md5

Outputs (under docs/dedup/):
- docs_clusters.json      : clustered sections (by similarity)
- docs_conflicts.json     : section pairs with differences (text/code)

Usage:
  python scripts/docs_cluster.py --text-threshold 0.98 --level section
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple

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


def tokenize_title(t: str) -> List[str]:
    return [w for w in t.lower().replace("/", " ").replace("-", " ").split() if w]


def candidate_pairs(chunks: Dict[str, Any]) -> List[Tuple[Tuple[str, int], Tuple[str, int]]]:
    # Pair sections with overlapping title tokens to limit comparisons
    index: Dict[str, List[Tuple[str, int]]] = {}
    for path, data in chunks.items():
        for i, s in enumerate(data.get("sections", [])):
            for tok in set(tokenize_title(s.get("title", ""))):
                index.setdefault(tok, []).append((path, i))

    seen = set()
    pairs: List[Tuple[Tuple[str, int], Tuple[str, int]]] = []
    for tok, items in index.items():
        n = len(items)
        for a in range(n):
            for b in range(a + 1, n):
                p1, i1 = items[a]
                p2, i2 = items[b]
                if p1 == p2:
                    continue
                key = tuple(sorted([(p1, i1), (p2, i2)]))
                if key in seen:
                    continue
                seen.add(key)
                pairs.append(((p1, i1), (p2, i2)))
    return pairs


def section_similarity(s1: Dict[str, Any], s2: Dict[str, Any]) -> Tuple[float, float, float]:
    """Return (para_sim, code_sim, overall) where para_sim/code_sim in [0,1]."""
    # paragraph similarity: compare concatenated text
    t1 = "\n".join(p.get("text", "") for p in s1.get("paragraphs", []))
    t2 = "\n".join(p.get("text", "") for p in s2.get("paragraphs", []))
    para_sim = sim_ratio(t1, t2) if (t1 or t2) else 1.0

    # code similarity: exact md5 coverage ratio
    c1 = {cb.get("md5") for cb in s1.get("code_blocks", []) if cb.get("md5")}
    c2 = {cb.get("md5") for cb in s2.get("code_blocks", []) if cb.get("md5")}
    if not c1 and not c2:
        code_sim = 1.0
    elif c1:
        inter = len(c1 & c2)
        code_sim = inter / len(c1)
    else:
        code_sim = 0.0

    overall = (para_sim * 0.8) + (code_sim * 0.2)
    return para_sim, code_sim, overall


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text-threshold", type=float, default=0.98, help="paragraph similarity threshold")
    args = ap.parse_args()

    chunks = load_chunks()
    pairs = candidate_pairs(chunks)

    clusters: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, Any]] = []

    # naive clustering: union‑find like bucketing over pairs meeting threshold
    parent: Dict[Tuple[str, int], Tuple[str, int]] = {}

    def find(x):
        parent.setdefault(x, x)
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for (p1, i1), (p2, i2) in pairs:
        s1 = chunks[p1]["sections"][i1]
        s2 = chunks[p2]["sections"][i2]
        para_sim, code_sim, overall = section_similarity(s1, s2)
        if para_sim >= args.text_threshold and code_sim >= 0.95:
            union((p1, i1), (p2, i2))
        else:
            conflicts.append(
                {
                    "a": {"path": p1, "index": i1, "title": s1.get("title")},
                    "b": {"path": p2, "index": i2, "title": s2.get("title")},
                    "para_sim": round(para_sim, 4),
                    "code_sim": round(code_sim, 4),
                    "threshold": args.text_threshold,
                }
            )

    # collect clusters
    groups: Dict[Tuple[str, int], List[Tuple[str, int]]] = {}
    for node in parent:
        groups.setdefault(find(node), []).append(node)

    for root, members in groups.items():
        entries = []
        for p, i in members:
            s = chunks[p]["sections"][i]
            entries.append({"path": p, "index": i, "title": s.get("title"), "anchor": s.get("anchor")})
        clusters.append({"root": {"path": root[0], "index": root[1]}, "members": entries})

    dump_json(DEDUP / "docs_clusters.json", {"clusters": clusters})
    dump_json(DEDUP / "docs_conflicts.json", {"conflicts": conflicts})
    print(f"✅ Clusters : {DEDUP/'docs_clusters.json'}")
    print(f"✅ Conflicts: {DEDUP/'docs_conflicts.json'}")


if __name__ == "__main__":
    main()

