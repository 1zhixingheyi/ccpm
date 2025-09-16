#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
文档同步检查脚本
Author: 多专家决策系统  
Created: 2025-09-04
Version: 1.0.0

Description:
    检查项目文档与实际代码状态的同步性，
    确保Claude文档体系中的状态描述与实际情况匹配。
"""

import os
import re
import yaml
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional

def extract_status_from_yaml(yaml_path: str) -> Dict[str, str]:
    """从YAML文档中提取状态信息"""
    status_info = {
        "file_path": yaml_path,
        "current_status": "未明确描述",
        "development_priority": "未指定",
        "technical_stack": "未指定",
        "main_components": [],
        "last_modified": None
    }
    
    try:
        with open(yaml_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # 获取文件修改时间
        status_info["last_modified"] = datetime.fromtimestamp(
            os.path.getmtime(yaml_path)
        ).isoformat()
        
        # 提取状态相关信息
        patterns = {
            "current_status": [
                r'当前状态:\s*(.+?)(?:\n|$)',
                r'开发状态:\s*(.+?)(?:\n|$)', 
                r'实现状态:\s*(.+?)(?:\n|$)',
                r'状态:\s*(.+?)(?:\n|$)'
            ],
            "development_priority": [
                r'开发优先级:\s*(.+?)(?:\n|$)',
                r'优先级:\s*(.+?)(?:\n|$)'
            ],
            "technical_stack": [
                r'技术栈:\s*(.+?)(?:\n|$)',
                r'技术架构:\s*(.+?)(?:\n|$)'
            ]
        }
        
        for key, pattern_list in patterns.items():
            for pattern in pattern_list:
                match = re.search(pattern, content)
                if match:
                    status_info[key] = match.group(1).strip()
                    break
        
        # 提取主要组件
        components_match = re.search(r'主要组件:\s*\[([^\]]+)\]', content)
        if components_match:
            components = [comp.strip() for comp in components_match.group(1).split(',')]
            status_info["main_components"] = components
            
    except Exception as e:
        status_info["error"] = f"读取错误: {e}"
    
    return status_info

def get_actual_layer_status(layer_name: str) -> Dict[str, any]:
    """获取层级的实际状态（调用check_project_status中的函数）"""
    try:
        from check_project_status import check_layer_status
        return check_layer_status(f"./{layer_name}")
    except ImportError:
        # 如果无法导入，使用简化版本
        layer_path = f"./{layer_name}"
        if not os.path.exists(layer_path):
            return {"completion_status": "❌ 未找到", "files": {"python_actual": 0, "frontend_total": 0}}
        
        import glob
        py_files = len([f for f in glob.glob(f"{layer_path}/**/*.py", recursive=True) 
                       if not f.endswith("__init__.py")])
        
        if "L_UI" in layer_name:
            ts_files = len([f for f in glob.glob(f"{layer_path}/**/*.ts", recursive=True)
                           if "node_modules" not in f])
            tsx_files = len([f for f in glob.glob(f"{layer_path}/**/*.tsx", recursive=True)
                            if "node_modules" not in f])
            frontend_total = ts_files + tsx_files
            
            if frontend_total > 50:
                completion = "✅ 完整实现"
            elif frontend_total > 10:
                completion = "🟡 开发中"
            else:
                completion = "❌ 未开始"
                
            return {
                "completion_status": completion,
                "files": {"python_actual": py_files, "frontend_total": frontend_total}
            }
        else:
            if py_files > 30:
                completion = "✅ 完整实现"
            elif py_files > 5:
                completion = "🟡 开发中"
            else:
                completion = "❌ 未开始"
                
            return {
                "completion_status": completion,
                "files": {"python_actual": py_files}
            }

def analyze_status_consistency(documented_status: str, actual_status: str, file_count: int) -> Dict[str, any]:
    """分析文档状态与实际状态的一致性"""
    analysis = {
        "is_consistent": False,
        "confidence": "low",
        "issues": [],
        "recommendations": []
    }
    
    # 标准化状态描述
    doc_normalized = documented_status.lower()
    actual_normalized = actual_status.lower()
    
    # 一致性检查规则
    if "完整实现" in documented_status and "完整实现" in actual_status:
        analysis["is_consistent"] = True
        analysis["confidence"] = "high"
    elif "完整实现" in documented_status and file_count > 30:
        analysis["is_consistent"] = True
        analysis["confidence"] = "medium"
    elif "开发中" in documented_status and "开发中" in actual_status:
        analysis["is_consistent"] = True
        analysis["confidence"] = "high"
    elif "未开始" in documented_status and file_count == 0:
        analysis["is_consistent"] = True
        analysis["confidence"] = "high"
    else:
        analysis["is_consistent"] = False
        
    # 生成问题和建议
    if not analysis["is_consistent"]:
        analysis["issues"].append(f"文档状态 '{documented_status}' 与实际状态 '{actual_status}' 不匹配")
        
        if "完整实现" not in documented_status and file_count > 30:
            analysis["issues"].append(f"有{file_count}个文件但文档未标记为完整实现")
            analysis["recommendations"].append("建议更新文档状态为'✅ 完整实现'")
            
        if "完整实现" in documented_status and file_count < 10:
            analysis["issues"].append(f"文档标记为完整实现但只有{file_count}个文件")
            analysis["recommendations"].append("建议检查实际实现情况或修正文档状态")
    
    return analysis

def check_document_consistency() -> Dict[str, any]:
    """检查文档一致性的主函数"""
    consistency_report = {
        "check_timestamp": datetime.now().isoformat(),
        "layers_checked": 0,
        "consistent_layers": 0,
        "issues_found": 0,
        "layer_reports": {},
        "summary": {}
    }
    
    # 检查Claude文档体系中的模块指南
    guide_path = Path("Claude文档体系/06_模块开发指南")
    
    if not guide_path.exists():
        consistency_report["error"] = "Claude文档体系目录未找到"
        return consistency_report
    
    layer_guides = [
        ("01_L_UI开发指南.yaml", "L_UI"),
        ("02_L_GATEWAY开发指南.yaml", "L_GATEWAY"), 
        ("03_L_SERVICE开发指南.yaml", "L_SERVICE"),
        ("04_L_ADAPTER开发指南.yaml", "L_ADAPTER"),
        ("05_L_STORAGE开发指南.yaml", "L_STORAGE")
    ]
    
    for guide_file, layer_name in layer_guides:
        guide_file_path = guide_path / guide_file
        
        if not guide_file_path.exists():
            continue
            
        consistency_report["layers_checked"] += 1
        
        # 获取文档中的状态描述
        doc_status = extract_status_from_yaml(str(guide_file_path))
        
        # 获取实际代码状态
        actual_status = get_actual_layer_status(layer_name)
        
        # 计算文件数量
        if layer_name == "L_UI":
            file_count = actual_status["files"].get("frontend_total", 0)
        else:
            file_count = actual_status["files"].get("python_actual", 0)
        
        # 分析一致性
        consistency_analysis = analyze_status_consistency(
            doc_status["current_status"],
            actual_status["completion_status"],
            file_count
        )
        
        # 生成层级报告
        layer_report = {
            "layer_name": layer_name,
            "document_path": str(guide_file_path),
            "documented_status": doc_status["current_status"],
            "actual_status": actual_status["completion_status"],
            "file_count": file_count,
            "consistency": consistency_analysis,
            "last_modified": doc_status["last_modified"],
            "technical_stack": doc_status["technical_stack"],
            "main_components": doc_status["main_components"]
        }
        
        consistency_report["layer_reports"][layer_name] = layer_report
        
        # 统计
        if consistency_analysis["is_consistent"]:
            consistency_report["consistent_layers"] += 1
        else:
            consistency_report["issues_found"] += len(consistency_analysis["issues"])
    
    # 生成总结
    consistency_report["summary"] = {
        "overall_consistency": f"{consistency_report['consistent_layers']}/{consistency_report['layers_checked']}",
        "consistency_percentage": round((consistency_report["consistent_layers"] / max(consistency_report["layers_checked"], 1)) * 100, 2),
        "total_issues": consistency_report["issues_found"],
        "status": "一致" if consistency_report["issues_found"] == 0 else "需要修复"
    }
    
    return consistency_report

def generate_sync_report(output_format: str = "markdown") -> str:
    """生成文档同步报告"""
    report_data = check_document_consistency()
    
    if output_format == "json":
        return json.dumps(report_data, indent=2, ensure_ascii=False)
    
    # Markdown格式报告
    report = [
        "# 文档同步检查报告",
        f"**检查时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**检查层级**: {report_data['layers_checked']}个",
        f"**一致性**: {report_data['summary']['overall_consistency']} ({report_data['summary']['consistency_percentage']}%)",
        f"**总体状态**: {report_data['summary']['status']}",
        ""
    ]
    
    if "error" in report_data:
        report.append(f"❌ **错误**: {report_data['error']}")
        return "\n".join(report)
    
    # 概览表
    report.append("## 📊 文档同步状态概览")
    report.append("")
    report.append("| 层级 | 文档状态 | 实际状态 | 文件数 | 一致性 | 置信度 |")
    report.append("|------|----------|----------|--------|--------|--------|")
    
    for layer_name, layer_report in report_data["layer_reports"].items():
        doc_status = layer_report["documented_status"][:20] + "..." if len(layer_report["documented_status"]) > 20 else layer_report["documented_status"]
        actual_status = layer_report["actual_status"]
        file_count = layer_report["file_count"]
        is_consistent = "✅" if layer_report["consistency"]["is_consistent"] else "❌"
        confidence = layer_report["consistency"]["confidence"]
        
        report.append(f"| {layer_name} | {doc_status} | {actual_status} | {file_count} | {is_consistent} | {confidence} |")
    
    report.append("")
    
    # 详细问题报告
    report.append("## 🔍 详细问题分析")
    report.append("")
    
    has_issues = False
    for layer_name, layer_report in report_data["layer_reports"].items():
        consistency = layer_report["consistency"]
        
        if not consistency["is_consistent"]:
            has_issues = True
            report.append(f"### ❌ {layer_name}")
            report.append(f"**文档路径**: `{layer_report['document_path']}`")
            report.append(f"**最后修改**: {layer_report['last_modified']}")
            report.append("")
            
            report.append("**发现的问题**:")
            for issue in consistency["issues"]:
                report.append(f"- {issue}")
            report.append("")
            
            if consistency["recommendations"]:
                report.append("**修复建议**:")
                for rec in consistency["recommendations"]:
                    report.append(f"- {rec}")
                report.append("")
    
    if not has_issues:
        report.append("🎉 **所有层级的文档状态都与实际代码匹配！**")
        report.append("")
    
    # 一致的层级
    consistent_layers = [layer for layer, data in report_data["layer_reports"].items() 
                        if data["consistency"]["is_consistent"]]
    
    if consistent_layers:
        report.append("## ✅ 状态一致的层级")
        report.append("")
        for layer in consistent_layers:
            layer_data = report_data["layer_reports"][layer]
            report.append(f"### {layer}")
            report.append(f"- **状态**: {layer_data['actual_status']}")
            report.append(f"- **文件数**: {layer_data['file_count']}")
            report.append(f"- **技术栈**: {layer_data['technical_stack']}")
            report.append("")
    
    # 行动建议
    report.append("## 🎯 推荐行动")
    report.append("")
    
    if has_issues:
        report.append("**立即执行**:")
        report.append("1. 更新不一致层级的文档状态描述")
        report.append("2. 检查实际代码是否与文档描述匹配")
        report.append("3. 启动相关专家审核流程")
        report.append("")
    
    report.append("**定期执行**:")
    report.append("1. 每次重要变更后运行此检查")
    report.append("2. 周度运行完整同步检查")
    report.append("3. 建立文档更新的自动化提醒")
    
    return "\n".join(report)

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="文档同步检查工具")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown",
                       help="输出格式 (默认: markdown)")
    parser.add_argument("--output", "-o", help="输出到文件")
    parser.add_argument("--layer", help="检查特定层级")
    
    args = parser.parse_args()
    
    if args.layer:
        # 检查单个层级
        guide_path = Path(f"Claude文档体系/06_模块开发指南")
        guide_files = {
            "L_UI": "01_L_UI开发指南.yaml",
            "L_GATEWAY": "02_L_GATEWAY开发指南.yaml",
            "L_SERVICE": "03_L_SERVICE开发指南.yaml",
            "L_ADAPTER": "04_L_ADAPTER开发指南.yaml", 
            "L_STORAGE": "05_L_STORAGE开发指南.yaml"
        }
        
        if args.layer not in guide_files:
            print(f"错误: 未找到层级 {args.layer}")
            return
            
        guide_file_path = guide_path / guide_files[args.layer]
        if not guide_file_path.exists():
            print(f"错误: 文档文件不存在 {guide_file_path}")
            return
            
        doc_status = extract_status_from_yaml(str(guide_file_path))
        actual_status = get_actual_layer_status(args.layer)
        
        if args.format == "json":
            output = json.dumps({
                "layer": args.layer,
                "documented_status": doc_status,
                "actual_status": actual_status
            }, indent=2, ensure_ascii=False)
        else:
            output = f"# {args.layer} 同步检查\n\n"
            output += f"**文档状态**: {doc_status['current_status']}\n"
            output += f"**实际状态**: {actual_status['completion_status']}\n"
    else:
        # 生成完整报告
        output = generate_sync_report(args.format)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"报告已保存到: {args.output}")
    else:
        print(output)

if __name__ == "__main__":
    main()