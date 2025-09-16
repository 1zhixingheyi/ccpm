import os
import sys
import argparse
import asyncio
from pathlib import Path
from typing import List, Dict, Optional

import yaml

try:
    from .llm_client import LLMClient  # type: ignore
except Exception:
    try:
        from llm_client import LLMClient  # type: ignore
    except Exception:
        import sys as _sys
        from pathlib import Path as _Path

        _root = _Path(__file__).resolve().parent.parent
        if str(_root) not in _sys.path:
            _sys.path.insert(0, str(_root))
        from MetaGPT.llm_client import LLMClient  # type: ignore


def ensure_env(provider: Optional[str] = None, model: Optional[str] = None) -> None:
    os.environ.setdefault("LLM_PROVIDER", provider or "openai")
    os.environ.setdefault("LLM_MODEL", model or "gpt-4o-mini")


def load_config(path: Path) -> dict:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def read_text_file(path: Path, max_chars: int = 4000) -> str:
    try:
        data = path.read_text(encoding="utf-8", errors="ignore")
        if len(data) > max_chars:
            head = data[: max_chars // 2]
            tail = data[-max_chars // 2 :]
            return f"[TRUNCATED HEAD]\n{head}\n...\n{tail}\n[TRUNCATED TAIL]"
        return data
    except Exception as e:
        return f"[读取失败 {path.name}: {e}]"


def gather_context(paths: List[str], max_files: int = 12, max_chars_per_file: int = 3000) -> str:
    collected: List[str] = []
    cwd = Path.cwd()
    for p in paths:
        if len(collected) >= max_files:
            break
        abspath = (cwd / p).resolve()
        if not abspath.exists():
            continue
        if abspath.is_dir():
            for sub in abspath.rglob("*"):
                if len(collected) >= max_files:
                    break
                if sub.is_file() and sub.suffix.lower() in {".py", ".md", ".toml", ".yml", ".yaml"}:
                    content = read_text_file(sub, max_chars=max_chars_per_file)
                    rel = sub.relative_to(cwd)
                    collected.append(f"==== {rel} ====" + "\n" + content)
        else:
            content = read_text_file(abspath, max_chars=max_chars_per_file)
            rel = abspath.relative_to(cwd)
            collected.append(f"==== {rel} ====" + "\n" + content)
    if not collected:
        return "(无可用上下文)"
    return "\n\n".join(collected)


def load_playbook(task: str) -> str:
    mapping = {
        "design": Path("MetaGPT/playbooks/product_design.md"),
        "refactor": Path("MetaGPT/playbooks/architecture_refactor.md"),
        "feature": Path("MetaGPT/playbooks/feature_delivery.md"),
    }
    path = mapping.get(task)
    if not path or not path.exists():
        return ""
    return read_text_file(path, max_chars=5000)


def build_messages(task: str, user_prompt: str, context: str, playbook: str) -> List[Dict[str, str]]:
    system = (
        "你是一个资深的软件架构与交付专家，擅长在大型分层后端项目中进行需求分析、架构重构和功能交付。"
        "请使用中文回答，产出应包含：目标、范围、方案、任务清单、测试要点与风险控制。"
        "遵循本仓库的目录结构与编码规范，尽量小步可回滚，新增功能附带测试建议。"
    )
    user = (
        f"任务类型: {task}\n\n"
        f"用户输入: {user_prompt.strip()}\n\n"
        f"Playbook（节选）:\n{playbook}\n\n"
        f"仓库上下文（截断版）:\n{context}\n"
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def offline_fallback(task: str, user_prompt: str) -> str:
    return (
        f"[离线草案]\n任务: {task}\n需求: {user_prompt}\n\n"
        "建议输出结构:\n"
        "1) 背景与目标\n2) 范围(包含/不包含)\n3) 方案/接口/数据模型\n4) 任务拆分与里程碑\n5) 测试要点与风险控制\n6) 文档与验收\n"
    )


async def run(task: str, prompt: str, provider: Optional[str], model: Optional[str], max_context_files: int, max_chars_per_file: int, output_dir: Path) -> Path:
    ensure_env(provider, model)
    cfg_path = Path("MetaGPT/config/metagpt.yaml")
    cfg = load_config(cfg_path)
    repo_context_files = cfg.get("project", {}).get("repo_context_files", ["README.md", "pyproject.toml", "docs"])  # type: ignore
    context = gather_context(repo_context_files, max_files=max_context_files, max_chars_per_file=max_chars_per_file)
    playbook = load_playbook(task)
    messages = build_messages(task, prompt, context, playbook)

    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / f"{task}_plan.md"

    api_ready = bool(os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY"))
    if not api_ready:
        out_file.write_text(offline_fallback(task, prompt), encoding="utf-8")
        return out_file

    client = LLMClient(
        provider=os.getenv("LLM_PROVIDER", provider or "openai"),
        model=os.getenv("LLM_MODEL", model or "gpt-4o-mini"),
    )
    try:
        content = await client.a_chat(messages)
    except Exception as e:
        content = offline_fallback(task, prompt) + f"\n\n[调用LLM失败降级]: {e}"

    out_file.write_text(content, encoding="utf-8")
    return out_file


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="MetaGPT 风格工作流（设计/重构/功能）")
    parser.add_argument("--task", choices=["design", "refactor", "feature"], required=True, help="任务类型")
    group = parser.add_mutually_exclusive_group(required=False)
    group.add_argument("--prompt", help="直接输入的需求/指令文本")
    group.add_argument("--input", help="从文件读取需求/指令文本")
    parser.add_argument("--provider", help="LLM 提供方，如 openai/anthropic 等")
    parser.add_argument("--model", help="LLM 模型名，如 gpt-4o-mini/claude-3-5 等")
    parser.add_argument("--max-context-files", type=int, default=10, help="上下文文件上限")
    parser.add_argument("--max-chars-per-file", type=int, default=3000, help="每个上下文文件截断字符数")
    parser.add_argument("--out", help="输出目录，默认 MetaGPT/outputs/<timestamp>")

    args = parser.parse_args(argv)

    user_prompt = args.prompt or ""
    if args.input:
        p = Path(args.input)
        if not p.exists():
            print(f"输入文件不存在: {p}", file=sys.stderr)
            return 2
        user_prompt = p.read_text(encoding="utf-8", errors="ignore")
    if not user_prompt:
        print("请通过 --prompt 或 --input 提供任务说明", file=sys.stderr)
        return 2

    ts = __import__("datetime").datetime.now().strftime("%Y%m%d_%H%M%S")
    base_out = Path(args.out) if args.out else Path("MetaGPT/outputs") / ts

    path = asyncio.run(
        run(
            task=args.task,
            prompt=user_prompt,
            provider=args.provider,
            model=args.model,
            max_context_files=args.max_context_files,
            max_chars_per_file=args.max_chars_per_file,
            output_dir=base_out,
        )
    )
    print(f"结果已输出到: {path}")
    print("提示: 若未设置 OPENAI_API_KEY/ANTHROPIC_API_KEY，将生成离线模板草案。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
