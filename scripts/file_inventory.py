"""
File Inventory and Dependency Scanner

Generates a repository-wide inventory of files with:
- Purpose (from docstring or header comments)
- Layer classification (L_ADAPTER/L_GATEWAY/L_SERVICE/L_STORAGE/L_UI/shared/config/scripts/tests/docs/deployment/examples/other)
- Intra-repo Python import dependencies and cross-layer relations
- Suggestions for the appropriate layer placement when mismatched

Outputs:
- JSON inventory (details)
- Markdown summary (readable overview)
- Graphviz .dot dependency graph (Python intra-repo module graph)

Usage:
    python scripts/file_inventory.py --output docs/file_inventory.json \
        --markdown docs/file_inventory.md --graph docs/dependency_graph.dot

This script uses only Python standard library.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple


REPO_ROOT = Path(__file__).resolve().parents[1]


EXCLUDE_DIRS = {
    ".git",
    ".venv",
    ".pytest_cache",
    "__pycache__",
    "htmlcov",
    "logs",
    "backup",
    "dist",
    "build",
    "node_modules",
    # project-specific heavy or snapshot dirs we should not parse deeply
    "L_STORAGE_backup_before_fix",
}


LAYER_PREFIXES = [
    "L_ADAPTER",
    "L_GATEWAY",
    "L_SERVICE",
    "L_STORAGE",
    "L_UI",
    "shared",
    "config",
    "scripts",
    "tests",
    "docs",
    "deployment",
    "examples",
]


PYTHON_EXTENSIONS = {".py"}
TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".json",
    ".yml",
    ".yaml",
    ".ini",
    ".cfg",
    ".toml",
    ".env",
    ".dockerignore",
}


@dataclass
class FileRecord:
    path: str
    layer: str
    language: str
    loc: int
    summary: str
    imports_in_repo: List[str]
    cross_layer_imports: List[Tuple[str, str]]  # (imported_module, imported_layer)
    suggested_layer: Optional[str]


def find_layer(path: Path) -> str:
    rel = path.relative_to(REPO_ROOT)
    parts = rel.parts
    if not parts:
        return "other"
    top = parts[0]
    if top in LAYER_PREFIXES:
        return top
    # Special-case root main.py as gateway entry
    if path.name == "main.py":
        return "L_GATEWAY"
    return "other"


def language_of(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in PYTHON_EXTENSIONS:
        return "python"
    if path.name == "Dockerfile" or ext == ".dockerfile":
        return "dockerfile"
    if path.name in {"Makefile", "makefile"}:
        return "make"
    if ext in {".sh", ".bash"}:
        return "shell"
    if ext in TEXT_EXTENSIONS:
        return ext.lstrip(".") or "text"
    return ext.lstrip(".") or "binary"


def read_text_safely(path: Path, max_bytes: int = 2_000_000) -> str:
    try:
        if path.stat().st_size > max_bytes:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def count_loc_python(src: str) -> int:
    count = 0
    for line in src.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            continue
        count += 1
    return count


def count_loc_generic(src: str) -> int:
    return sum(1 for line in src.splitlines() if line.strip())


def extract_python_docstring(src: str) -> str:
    try:
        node = ast.parse(src)
        doc = ast.get_docstring(node, clean=True) or ""
        return doc.strip()
    except Exception:
        return ""


HEADER_COMMENT_RE = re.compile(r"^(#|//|/\*|\*)\s*(.+)$")


def extract_header_comment_generic(src: str, max_lines: int = 8) -> str:
    lines = src.splitlines()
    header: List[str] = []
    for i, line in enumerate(lines[: max_lines * 2]):
        if i >= max_lines:
            break
        m = HEADER_COMMENT_RE.match(line.strip())
        if m:
            header.append(m.group(2).strip())
        elif line.strip():
            # stop at first non-comment, non-empty line
            break
    return " ".join(header).strip()


def module_name_for_path(path: Path) -> str:
    rel = path.relative_to(REPO_ROOT)
    parts = list(rel.parts)
    if parts and parts[-1].endswith(".py"):
        parts[-1] = parts[-1][:-3]
    return ".".join(parts)


def parse_python_imports(src: str) -> Set[str]:
    imports: Set[str] = set()
    try:
        node = ast.parse(src)
    except Exception:
        return imports
    for n in ast.walk(node):
        if isinstance(n, ast.Import):
            for alias in n.names:
                if alias.name:
                    imports.add(alias.name.split(".")[0])
        elif isinstance(n, ast.ImportFrom):
            if n.module:
                imports.add(n.module.split(".")[0])
    return imports


def guess_suggested_layer(path: Path, language: str, summary: str, src: str) -> Optional[str]:
    # If already in a known layer, no suggestion needed
    current_layer = find_layer(path)
    if current_layer in LAYER_PREFIXES and current_layer != "other":
        return None

    name = path.name.lower()
    text = (summary + "\n" + src[:2000]).lower()
    # Heuristics based on keywords and filename cues
    if language == "python":
        if "fastapi" in text or "uvicorn" in text or name in {"main.py"} or "router" in text:
            return "L_GATEWAY"
        if any(k in text for k in ["sqlalchemy", "aiomysql", "redis", "clickhouse", "minio", "pymongo", "database"]):
            return "L_STORAGE"
        if any(k in text for k in ["service", "use_case", "业务", "orchestr", "workflow"]):
            return "L_SERVICE"
        if any(k in text for k in ["client", "adapter", "sdk", "api", "broker", "券商", "第三方"]):
            return "L_ADAPTER"
        if any(k in text for k in ["schema", "dto", "utils", "helper", "validator", "shared"]):
            return "shared"
        if any(k in text for k in ["script", "tool", "工具"]):
            return "scripts"
    else:
        if path.suffix in {".yml", ".yaml", ".json", ".ini", ".env", ".toml"} or "config" in str(path).lower():
            return "config"
        if path.name == "Dockerfile" or "docker" in str(path).lower():
            return "deployment"
        if path.suffix in {".md"} and "docs" in str(path).lower():
            return "docs"
    return None


def iter_files(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        # prune excluded directories in-place
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for filename in filenames:
            yield Path(dirpath) / filename


def build_module_index(py_files: List[Path]) -> Dict[str, Path]:
    index: Dict[str, Path] = {}
    for p in py_files:
        mod = module_name_for_path(p)
        index[mod] = p
        # also index by top-level package name for import matching
        parts = mod.split(".")
        if parts:
            index.setdefault(parts[0], p)
    return index


def layer_of_module_path(p: Optional[Path]) -> str:
    if not p:
        return "external"
    return find_layer(p)


def summarize_file(path: Path, module_index: Dict[str, Path]) -> FileRecord:
    language = language_of(path)
    src = read_text_safely(path)
    if language == "python":
        loc = count_loc_python(src)
        summary = extract_python_docstring(src) or extract_header_comment_generic(src)
        imports = sorted(parse_python_imports(src))
        # map imports to in-repo modules
        in_repo_imports: List[str] = []
        cross_layer: List[Tuple[str, str]] = []
        for imp in imports:
            target_path = module_index.get(imp)
            if target_path and target_path.exists():
                in_repo_imports.append(imp)
                target_layer = layer_of_module_path(target_path)
                current_layer = find_layer(path)
                if target_layer != current_layer and target_layer != "other":
                    cross_layer.append((imp, target_layer))
    else:
        loc = count_loc_generic(src)
        summary = extract_header_comment_generic(src)
        in_repo_imports = []
        cross_layer = []

    suggested_layer = guess_suggested_layer(path, language, summary, src)

    return FileRecord(
        path=str(path.relative_to(REPO_ROOT)).replace(os.sep, "/"),
        layer=find_layer(path),
        language=language,
        loc=loc,
        summary=summary[:500],
        imports_in_repo=in_repo_imports,
        cross_layer_imports=cross_layer,
        suggested_layer=suggested_layer,
    )


def generate_markdown(records: List[FileRecord]) -> str:
    by_layer: Dict[str, List[FileRecord]] = {}
    for rec in records:
        by_layer.setdefault(rec.layer, []).append(rec)

    total = len(records)
    lines: List[str] = []
    lines.append("# 文件清单与依赖关系概览")
    lines.append("")
    lines.append(f"总文件数: {total}")
    lines.append("")

    # Summary per layer
    lines.append("## 分层统计")
    for layer, items in sorted(by_layer.items(), key=lambda x: x[0]):
        lines.append(f"- {layer}: {len(items)}")
    lines.append("")

    # Anomalies: suggested layer differs from current
    anomalies = [r for r in records if r.suggested_layer and r.suggested_layer != r.layer]
    if anomalies:
        lines.append("## 位置建议（可能需要调整）")
        for r in anomalies[:200]:  # show top 200 to keep file small
            sugg = r.suggested_layer or ""
            lines.append(f"- `{r.path}` -> 建议归属: {sugg}（当前: {r.layer}）")
        if len(anomalies) > 200:
            lines.append(f"... 其余 {len(anomalies)-200} 条见 JSON ...")
        lines.append("")

    # Cross-layer imports (python only)
    cross = [r for r in records if r.cross_layer_imports]
    if cross:
        lines.append("## 跨层依赖（需人工评估方向是否合理）")
        count = 0
        for r in cross:
            deps = ", ".join([f"{imp}->{layer}" for imp, layer in r.cross_layer_imports])
            lines.append(f"- `{r.path}`: {deps}")
            count += 1
            if count >= 200:
                lines.append("... 更多依赖详见 JSON ...")
                break
        lines.append("")

    # Files list per layer (brief)
    lines.append("## 文件列表（按分层）")
    for layer, items in sorted(by_layer.items(), key=lambda x: x[0]):
        lines.append(f"### {layer}")
        for r in sorted(items, key=lambda x: x.path)[:400]:
            brief = (r.summary or "").split("\n")[0]
            brief = (brief[:80] + "...") if len(brief) > 80 else brief
            lines.append(f"- `{r.path}` | {r.language} | LOC {r.loc} | {brief}")
        if len(items) > 400:
            lines.append(f"... 其余 {len(items)-400} 个文件请见 JSON ...")
        lines.append("")

    lines.append(
        "提示: 完整细节（依赖、摘要、建议）请查看 docs/file_inventory.json；依赖图见 docs/dependency_graph.dot。"
    )
    return "\n".join(lines)


def generate_graphviz(records: List[FileRecord]) -> str:
    # Build a simple module graph for python files within repo
    lines = ["digraph repo_deps {", "  rankdir=LR;", "  node [shape=box, fontsize=10];"]
    # Map file path to module base (first component) for simplification
    module_nodes: Set[str] = set()
    edges: Set[Tuple[str, str]] = set()
    for r in records:
        if r.language != "python":
            continue
        src_mod = r.path.replace("/", ".")
        # Use top-level package/module name as node label to keep graph smaller
        src_top = src_mod.split(".")[0]
        module_nodes.add(src_top)
        for imp in r.imports_in_repo:
            dst_top = imp.split(".")[0]
            if src_top != dst_top:
                edges.add((src_top, dst_top))
                module_nodes.add(dst_top)

    for n in sorted(module_nodes):
        lines.append(f"  \"{n}\";")
    for a, b in sorted(edges):
        lines.append(f"  \"{a}\" -> \"{b}\";")
    lines.append("}")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate file inventory and dependency graph")
    parser.add_argument("--output", default="docs/file_inventory.json", help="JSON output path")
    parser.add_argument("--markdown", default="docs/file_inventory.md", help="Markdown summary output path")
    parser.add_argument("--graph", default="docs/dependency_graph.dot", help="Graphviz .dot output path")
    args = parser.parse_args(argv)

    all_files = [p for p in iter_files(REPO_ROOT) if p.is_file()]
    py_files = [p for p in all_files if language_of(p) == "python"]
    module_index = build_module_index(py_files)

    records: List[FileRecord] = []
    for path in all_files:
        # Skip very large files > 5MB
        try:
            if path.stat().st_size > 5 * 1024 * 1024:
                continue
        except Exception:
            pass
        records.append(summarize_file(path, module_index))

    # Ensure output directory exists
    json_out = REPO_ROOT / args.output
    json_out.parent.mkdir(parents=True, exist_ok=True)
    md_out = REPO_ROOT / args.markdown
    md_out.parent.mkdir(parents=True, exist_ok=True)
    graph_out = REPO_ROOT / args.graph

    # Write JSON
    with json_out.open("w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in records], f, ensure_ascii=False, indent=2)

    # Write Markdown
    md = generate_markdown(records)
    md_out.write_text(md, encoding="utf-8")

    # Write Graphviz
    graph = generate_graphviz(records)
    graph_out.write_text(graph, encoding="utf-8")

    print(f"✅ 生成完成: {json_out} | {md_out} | {graph_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

