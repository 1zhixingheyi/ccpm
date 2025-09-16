#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
项目状态自动检查脚本
Author: 多专家决策系统
Created: 2025-09-04
Version: 1.0.0

Description:
    自动检查项目各层级的实际状态，生成状态报告，
    用于确保文档与实际代码的同步性。
"""

import os
import glob
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional

def check_layer_status(layer_path: str) -> Dict[str, any]:
    """检查指定层级的实际状态"""
    results = {
        "layer_name": os.path.basename(layer_path),
        "exists": False,
        "last_modified": None,
        "files": {},
        "structure": {},
        "completion_status": "❌ 未开始"
    }
    
    if not os.path.exists(layer_path):
        results["error"] = "Layer directory not found"
        return results
    
    results["exists"] = True
    results["last_modified"] = datetime.fromtimestamp(os.path.getmtime(layer_path)).isoformat()
    
    # Python文件统计
    py_files_all = glob.glob(f"{layer_path}/**/*.py", recursive=True)
    py_files_actual = [f for f in py_files_all if not f.endswith("__init__.py")]
    
    results["files"]["python_total"] = len(py_files_all)
    results["files"]["python_actual"] = len(py_files_actual)
    
    # TypeScript/React文件统计（针对L_UI）
    if "L_UI" in layer_path:
        ts_files_all = glob.glob(f"{layer_path}/**/*.ts", recursive=True)
        tsx_files_all = glob.glob(f"{layer_path}/**/*.tsx", recursive=True)
        js_files_all = glob.glob(f"{layer_path}/**/*.js", recursive=True)
        jsx_files_all = glob.glob(f"{layer_path}/**/*.jsx", recursive=True)
        
        # 排除node_modules
        ts_files_clean = [f for f in ts_files_all if "node_modules" not in f]
        tsx_files_clean = [f for f in tsx_files_all if "node_modules" not in f]
        js_files_clean = [f for f in js_files_all if "node_modules" not in f]
        jsx_files_clean = [f for f in jsx_files_all if "node_modules" not in f]
        
        results["files"].update({
            "typescript": len(ts_files_clean),
            "tsx": len(tsx_files_clean),
            "javascript": len(js_files_clean),
            "jsx": len(jsx_files_clean),
            "frontend_total": len(ts_files_clean) + len(tsx_files_clean) + len(js_files_clean) + len(jsx_files_clean),
            "node_modules_files": len(ts_files_all) + len(tsx_files_all) + len(js_files_all) + len(jsx_files_all) - (len(ts_files_clean) + len(tsx_files_clean) + len(js_files_clean) + len(jsx_files_clean))
        })
    
    # 目录结构统计
    all_dirs = [d for d in Path(layer_path).rglob("*") if d.is_dir()]
    results["structure"]["directories"] = len(all_dirs)
    results["structure"]["subdirectories"] = [d.name for d in Path(layer_path).iterdir() if d.is_dir()]
    
    # 文档完整性
    results["structure"]["has_readme"] = os.path.exists(f"{layer_path}/README.md")
    results["structure"]["has_module_guide"] = os.path.exists(f"{layer_path}/MODULE_REFACTOR_GUIDE.yaml")
    results["structure"]["has_init"] = os.path.exists(f"{layer_path}/__init__.py")
    
    # 判断完成度
    if "L_UI" in layer_path:
        frontend_count = results["files"].get("frontend_total", 0)
        if frontend_count > 50:
            results["completion_status"] = "✅ 完整实现"
        elif frontend_count > 10:
            results["completion_status"] = "🟡 开发中"
        else:
            results["completion_status"] = "❌ 未开始"
    else:
        py_count = results["files"]["python_actual"]
        if py_count > 30:
            results["completion_status"] = "✅ 完整实现"
        elif py_count > 5:
            results["completion_status"] = "🟡 开发中"
        else:
            results["completion_status"] = "❌ 未开始"
    
    return results

def get_key_files_info(layer_path: str) -> List[Dict]:
    """获取关键文件信息"""
    key_files = []
    
    if not os.path.exists(layer_path):
        return key_files
    
    # 查找关键文件模式
    patterns = [
        "main.py", "app.py", "index.py", "server.py",
        "App.tsx", "App.ts", "index.tsx", "index.ts",
        "config.py", "settings.py", "configuration.py",
        "README.md", "MODULE_REFACTOR_GUIDE.yaml"
    ]
    
    for pattern in patterns:
        files = glob.glob(f"{layer_path}/**/{pattern}", recursive=True)
        for file_path in files:
            rel_path = os.path.relpath(file_path, layer_path)
            file_size = os.path.getsize(file_path)
            last_modified = datetime.fromtimestamp(os.path.getmtime(file_path))
            
            key_files.append({
                "name": os.path.basename(file_path),
                "relative_path": rel_path,
                "size_bytes": file_size,
                "size_kb": round(file_size / 1024, 2),
                "last_modified": last_modified.isoformat(),
                "type": "key_file"
            })
    
    return key_files

def generate_status_report(output_format: str = "markdown") -> str:
    """生成完整的项目状态报告"""
    layers = ["L_UI", "L_GATEWAY", "L_SERVICE", "L_ADAPTER", "L_STORAGE"]
    
    report_data = {
        "report_timestamp": datetime.now().isoformat(),
        "project_root": os.getcwd(),
        "layers": {}
    }
    
    for layer in layers:
        layer_path = f"./{layer}"
        status = check_layer_status(layer_path)
        key_files = get_key_files_info(layer_path)
        
        report_data["layers"][layer] = {
            "status": status,
            "key_files": key_files
        }
    
    if output_format == "json":
        return json.dumps(report_data, indent=2, ensure_ascii=False)
    
    # Markdown格式报告
    report = [
        f"# 项目状态自动检查报告",
        f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**项目路径**: {os.getcwd()}",
        "",
        "## 📊 五层架构状态概览",
        ""
    ]
    
    # 状态概览表
    report.append("| 层级 | 状态 | Python文件 | 前端文件 | 目录数 | 文档完整性 |")
    report.append("|------|------|-----------|----------|--------|-----------|")
    
    for layer in layers:
        data = report_data["layers"][layer]
        status_info = data["status"]
        
        if "error" in status_info:
            report.append(f"| {layer} | ❌ 未找到 | - | - | - | ❌ |")
            continue
        
        py_files = status_info["files"]["python_actual"]
        frontend_files = status_info["files"].get("frontend_total", 0)
        dirs = status_info["structure"]["directories"]
        docs = "✅" if status_info["structure"]["has_readme"] else "❌"
        completion = status_info["completion_status"]
        
        frontend_display = f"{frontend_files}" if frontend_files > 0 else "-"
        
        report.append(f"| {layer} | {completion} | {py_files} | {frontend_display} | {dirs} | {docs} |")
    
    report.append("")
    
    # 详细信息
    for layer in layers:
        data = report_data["layers"][layer]
        status_info = data["status"]
        key_files = data["key_files"]
        
        report.append(f"## {layer} 详细信息")
        
        if "error" in status_info:
            report.append(f"❌ **错误**: {status_info['error']}")
            report.append("")
            continue
        
        report.append(f"**状态**: {status_info['completion_status']}")
        report.append(f"**最后修改**: {status_info['last_modified']}")
        
        # 文件统计
        files_info = status_info["files"]
        report.append(f"**文件统计**:")
        report.append(f"- Python文件: {files_info['python_actual']} (总计: {files_info['python_total']})")
        
        if "frontend_total" in files_info:
            report.append(f"- 前端文件: {files_info['frontend_total']}")
            report.append(f"  - TypeScript: {files_info['typescript']}")
            report.append(f"  - TSX: {files_info['tsx']}")
            report.append(f"  - JavaScript: {files_info['javascript']}")
            report.append(f"  - JSX: {files_info['jsx']}")
            if files_info['node_modules_files'] > 0:
                report.append(f"  - node_modules文件: {files_info['node_modules_files']} (已排除)")
        
        # 结构信息
        structure = status_info["structure"]
        report.append(f"**目录结构**:")
        report.append(f"- 总目录数: {structure['directories']}")
        report.append(f"- 子目录: {', '.join(structure['subdirectories'][:10])}" + ("..." if len(structure['subdirectories']) > 10 else ""))
        report.append(f"- 文档完整性: README.md {'✅' if structure['has_readme'] else '❌'}, MODULE_REFACTOR_GUIDE.yaml {'✅' if structure['has_module_guide'] else '❌'}")
        
        # 关键文件
        if key_files:
            report.append(f"**关键文件** (前5个):")
            for kf in key_files[:5]:
                report.append(f"- `{kf['relative_path']}` ({kf['size_kb']}KB)")
        
        report.append("")
    
    # 总结和建议
    report.append("## 🎯 状态总结和建议")
    report.append("")
    
    completed_layers = [layer for layer in layers 
                       if report_data["layers"][layer]["status"].get("completion_status", "").startswith("✅")]
    
    report.append(f"**完整实现的层级**: {len(completed_layers)}/5")
    report.append(f"- {', '.join(completed_layers)}")
    report.append("")
    
    # 检查是否有不一致的地方
    inconsistencies = []
    for layer in layers:
        status_info = report_data["layers"][layer]["status"]
        if "error" not in status_info:
            if layer == "L_UI":
                if status_info["files"].get("frontend_total", 0) > 50 and not status_info["completion_status"].startswith("✅"):
                    inconsistencies.append(f"{layer}: 有{status_info['files']['frontend_total']}个前端文件但状态不是'完整实现'")
            else:
                if status_info["files"]["python_actual"] > 30 and not status_info["completion_status"].startswith("✅"):
                    inconsistencies.append(f"{layer}: 有{status_info['files']['python_actual']}个Python文件但状态不是'完整实现'")
    
    if inconsistencies:
        report.append("**⚠️ 发现的潜在不一致**:")
        for inc in inconsistencies:
            report.append(f"- {inc}")
        report.append("")
    
    report.append("**建议操作**:")
    report.append("1. 检查文档状态描述是否与实际代码匹配")
    report.append("2. 运行 `python scripts/check_doc_sync.py` 检查文档同步性")  
    report.append("3. 运行 `bash scripts/check_similar_issues.sh` 检查同类问题")
    report.append("4. 如有重大变更，启动多专家审核流程")
    
    return "\n".join(report)

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="项目状态自动检查工具")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown",
                       help="输出格式 (默认: markdown)")
    parser.add_argument("--output", "-o", help="输出到文件")
    parser.add_argument("--layer", help="检查特定层级")
    
    args = parser.parse_args()
    
    if args.layer:
        # 检查单个层级
        status = check_layer_status(f"./{args.layer}")
        if args.format == "json":
            output = json.dumps(status, indent=2, ensure_ascii=False)
        else:
            output = f"# {args.layer} 状态报告\n\n{status['completion_status']}\n\n"
            output += f"Python文件: {status['files']['python_actual']}\n"
            if 'frontend_total' in status['files']:
                output += f"前端文件: {status['files']['frontend_total']}\n"
    else:
        # 生成完整报告
        output = generate_status_report(args.format)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"报告已保存到: {args.output}")
    else:
        print(output)

if __name__ == "__main__":
    main()