#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Common helpers for vNext documentation governance.

This module intentionally avoids third‑party deps; it uses only stdlib
so it runs in minimal environments (Windows/WSL/Linux/macOS).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, List, Dict, Tuple, Optional


DOC_EXTS = {".md", ".markdown", ".yaml", ".yml", ".txt"}
EXCLUDE_DIRS = {
    ".git",
    ".venv",
    "htmlcov",
    "backup",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
}


def iter_docs(root: Path) -> Iterable[Path]:
    """Walk the repo tree and yield doc files, pruning excluded dirs early.

    Using os.walk with dirnames filtering is much faster on WSL/Windows than
    globbing the entire tree and filtering afterwards.
    """
    from os import walk

    root_str = str(root)
    for dirpath, dirnames, filenames in walk(root_str):
        # prune excluded directories in-place
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        # also prune hidden heavy dirs quickly
        dirnames[:] = [d for d in dirnames if not (d.startswith('.') and d not in {'.claude', '.github'})]
        for fname in filenames:
            p = Path(dirpath) / fname
            if p.suffix.lower() not in DOC_EXTS:
                continue
            yield p


def normalize_text(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    # unify whitespace
    s = re.sub(r"\t+", " ", s)
    s = re.sub(r"[ \u3000]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    # unify punctuation spaces around code spans
    s = re.sub(r"`\s+", "`", s)
    s = re.sub(r"\s+`", "`", s)
    return s.strip()


def md5_hex(data: str) -> str:
    return hashlib.md5(data.encode("utf-8", errors="ignore")).hexdigest()


def sim_ratio(a: str, b: str) -> float:
    """Lightweight similarity ratio using SequenceMatcher from stdlib."""
    from difflib import SequenceMatcher

    return SequenceMatcher(None, a, b).ratio()


_RE_HEADING = re.compile(r"^(?P<level>#{1,6})\s+(?P<title>.+?)\s*$")
_RE_FENCE = re.compile(r"^```(?P<lang>[-_a-zA-Z0-9]+)?\s*$")


@dataclass
class CodeBlock:
    lang: str
    code: str
    start_line: int
    end_line: int
    md5: str


@dataclass
class Paragraph:
    text: str
    start_line: int
    end_line: int
    md5: str


@dataclass
class Section:
    level: int
    title: str
    anchor: str
    start_line: int
    end_line: int
    paragraphs: List[Paragraph]
    code_blocks: List[CodeBlock]
    md5: str


def anchorize(title: str) -> str:
    a = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fa5\-\s]", "", title).strip().lower()
    a = a.replace(" ", "-")
    return a


def split_markdown(text: str) -> List[Section]:
    """Split markdown into sections with paragraphs and fenced code blocks."""
    lines = text.splitlines()
    # identify headings
    headings: List[Tuple[int, int, str]] = []  # (line_idx, level, title)
    for i, line in enumerate(lines):
        m = _RE_HEADING.match(line)
        if m:
            headings.append((i, len(m.group("level")), m.group("title").strip()))
    # add virtual end
    headings.append((len(lines), 1, "__END__"))

    sections: List[Section] = []
    if not headings or headings[0][0] != 0:
        # inject a root heading if file doesn't start with one
        headings.insert(0, (0, 1, "ROOT"))

    for idx in range(len(headings) - 1):
        start, level, title = headings[idx]
        end = headings[idx + 1][0] - 1
        chunk = lines[start + 1 : end + 1]  # exclude heading line

        paragraphs: List[Paragraph] = []
        code_blocks: List[CodeBlock] = []

        in_code = False
        code_lang = ""
        buf: List[str] = []
        para_buf: List[str] = []
        code_start = 0

        def flush_para(last_line_idx: int):
            if not para_buf:
                return
            text = normalize_text("\n".join(para_buf).strip())
            if text:
                paragraphs.append(
                    Paragraph(text=text, start_line=start + 2, end_line=last_line_idx, md5=md5_hex(text))
                )
            para_buf.clear()

        for off, line in enumerate(chunk):
            abs_line = start + 1 + off + 1  # 1-based
            if not in_code:
                m = _RE_FENCE.match(line)
                if m:
                    in_code = True
                    code_lang = (m.group("lang") or "").strip().lower() or "text"
                    code_start = abs_line
                    flush_para(abs_line - 1)
                    buf = []
                else:
                    para_buf.append(line)
            else:
                if _RE_FENCE.match(line):
                    code = "\n".join(buf)
                    code_blocks.append(
                        CodeBlock(lang=code_lang, code=code, start_line=code_start, end_line=abs_line, md5=md5_hex(code))
                    )
                    in_code = False
                    code_lang = ""
                    buf = []
                else:
                    buf.append(line)

        # flush remains
        flush_para(start + 1 + len(chunk))

        sec_text = "\n".join([p.text for p in paragraphs])
        sec_md5 = md5_hex(sec_text)
        sections.append(
            Section(
                level=level,
                title=title,
                anchor=anchorize(title),
                start_line=start + 1,
                end_line=end + 1,
                paragraphs=paragraphs,
                code_blocks=code_blocks,
                md5=sec_md5,
            )
        )
    return sections


def dump_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def file_meta(p: Path) -> Dict[str, object]:
    st = p.stat()
    return {
        "path": str(p.as_posix()),
        "size": st.st_size,
        "mtime": int(st.st_mtime),
        "mtime_human": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
    }
