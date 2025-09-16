#!/usr/bin/env python3
"""
claude_workspace 文件追踪自动化脚本
自动扫描项目文件，更新状态，生成追踪报告

使用方法:
    python file_tracking_automator.py --scan all
    python file_tracking_automator.py --scan SERVICE_LAYER
    python file_tracking_automator.py --report daily
    python file_tracking_automator.py --update PROJECT_TREE.md
"""

import os
import json
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import re
import hashlib

class FileTrackingAutomator:
    """文件追踪自动化管理器"""
    
    def __init__(self, project_root: str = None):
        self.project_root = Path(project_root) if project_root else Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
        self.claude_workspace = self.project_root / "claude_workspace"
        self.tracking_history = self.claude_workspace / "archive" / "file_tracking_history"
        self.tracking_history.mkdir(exist_ok=True)
        
        # 层级配置
        self.layers = {
            "L_UI": "L_UI",
            "GATEWAY_LAYER": "L_GATEWAY",
            "SERVICE_LAYER": "L_SERVICE",
            "ADAPTER_LAYER": "L_ADAPTER",
            "STORAGE_LAYER": "L_STORAGE"
        }
        
        # 文件状态规则
        self.status_rules = {
            "✅ 已完成": ["def ", "class ", "import ", "完整测试", "文档齐全"],
            "🔄 开发中": ["TODO", "FIXME", "部分实现", "测试中"],
            "📝 计划中": ["pass", "__init__", "占位符", "待实现"],
            "⚠️ 需重构": ["技术债务", "性能问题", "代码异味"],
            "🔧 配置项": ["Config", "settings", "环境变量"],
            "🧪 测试类": ["test_", "pytest", "unittest"],
            "📋 文档类": ["README", ".md", "documentation"]
        }
        
        # 优先级规则
        self.priority_rules = {
            "P0_关键": ["service", "core", "main", "manager", "engine"],
            "P1_重要": ["adapter", "interface", "api", "processor"],
            "P2_一般": ["utils", "helper", "tool", "config"],
            "P3_可选": ["demo", "example", "test", "docs"]
        }

    def scan_layer(self, layer_name: str) -> Dict:
        """扫描指定层级的文件信息"""
        layer_path = self.project_root / self.layers.get(layer_name, layer_name)
        
        if not layer_path.exists():
            return {"error": f"层级路径不存在: {layer_path}"}
        
        scan_result = {
            "layer_name": layer_name,
            "scan_time": datetime.now().isoformat(),
            "total_files": 0,
            "modules": {},
            "summary": {}
        }
        
        # 扫描所有子目录（移除layer_root概念，简化逻辑）
        for item in layer_path.iterdir():
            if item.is_dir() and not item.name.startswith('.'):
                module_info = self._scan_module(item)
                scan_result["modules"][item.name] = module_info
                scan_result["total_files"] += module_info["file_count"]
        
        # 生成层级总结
        scan_result["summary"] = self._generate_layer_summary(scan_result["modules"])
        
        return scan_result

    def _scan_module(self, module_path: Path, module_name: str = None) -> Dict:
        """扫描单个模块的详细信息"""
        module_info = {
            "path": str(module_path),
            "file_count": 0,
            "files": {},
            "status_distribution": {},
            "priority_distribution": {},
            "completion_rate": 0.0
        }
        
        # 定义需要追踪的文件类型 (基于FILE_TYPE_ANALYSIS.md)
        core_patterns = [
            # Python生态
            "*.py", "*.pyi", "*.pyx", "*.pxd",
            # Web前端  
            "*.html", "*.tsx", "*.ts", "*.js", "*.css",
            # 配置文件
            "*.json", "*.yaml", "*.yml", "*.toml", "*.ini", "*.cfg", "*.xml",
            # 文档
            "*.md", "*.rst", "*.txt",
            # 脚本
            "*.sh", "*.bat", "*.ps1",
            # C/C++扩展
            "*.cpp", "*.hpp", "*.h", "*.c",
            # 数据和SQL
            "*.csv", "*.sql", "*.ipynb",
            # 其他配置
            "*.env", "*.template", "*.example"
        ]
        
        # 需要排除的路径模式
        exclude_patterns = [
            '.venv', 'node_modules', '.git', '__pycache__', '.pytest_cache',
            '.cache', '.tmp', 'site-packages', '.tox', '.mypy_cache'
        ]
        
        # 需要排除的文件后缀
        exclude_extensions = [
            '.pyc', '.pyo', '.pyd', '.map', '.exe', '.dll', '.obj', '.lib',
            '.gz', '.zip', '.tar', '.log', '.hash', '.tab', '.typed'
        ]
        
        for pattern in core_patterns:
            # 统一使用递归扫描，通过后续过滤实现不同需求
            file_iterator = module_path.rglob(pattern)
                
            for file_path in file_iterator:
                # 排除特定路径
                if any(exclude in str(file_path) for exclude in exclude_patterns):
                    continue
                # 排除特定文件类型
                if file_path.suffix in exclude_extensions:
                    continue
                # 排除第三方Fortran文件
                if file_path.suffix in ['.f90', '.f', '.f95'] and '.venv' in str(file_path):
                    continue
                
                # 对于project_root，排除五层架构目录
                if module_name == "project_root":
                    # 检查是否在五层架构目录中
                    relative_path_str = str(file_path.relative_to(module_path))
                    layer_directories = ['L_UI', 'L_GATEWAY', 'L_SERVICE', 'L_ADAPTER', 'L_STORAGE', 'claude_workspace']
                    if any(relative_path_str.startswith(layer_dir + '/') or relative_path_str.startswith(layer_dir + '\\') 
                           for layer_dir in layer_directories):
                        continue
                
                relative_path = file_path.relative_to(module_path)
                file_info = self._analyze_file(file_path)
                module_info["files"][str(relative_path)] = file_info
                module_info["file_count"] += 1
                
                # 统计状态和优先级分布
                status = file_info["status"]
                priority = file_info["priority"]
                
                module_info["status_distribution"][status] = \
                    module_info["status_distribution"].get(status, 0) + 1
                module_info["priority_distribution"][priority] = \
                    module_info["priority_distribution"].get(priority, 0) + 1
        
        # 计算完成度
        module_info["completion_rate"] = self._calculate_completion_rate(
            module_info["status_distribution"], module_info["file_count"]
        )
        
        return module_info

    def _analyze_file(self, file_path: Path) -> Dict:
        """分析单个文件的状态信息"""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            stats = file_path.stat()
            
            return {
                "status": self._detect_file_status(content, file_path),
                "priority": self._assess_priority(file_path),
                "size": stats.st_size,
                "lines": len([line for line in content.split('\n') if line.strip()]),
                "modified": datetime.fromtimestamp(stats.st_mtime).isoformat(),
                "content_hash": hashlib.md5(content.encode()).hexdigest()[:8]
            }
        except Exception as e:
            return {
                "status": "⚠️ 文件错误",
                "priority": "P3_可选", 
                "error": str(e),
                "size": 0,
                "lines": 0,
                "modified": "",
                "content_hash": ""
            }

    def _detect_file_status(self, content: str, file_path: Path) -> str:
        """智能检测文件开发状态 - 支持多文件类型"""
        content_lower = content.lower()
        file_name = file_path.name.lower()
        file_suffix = file_path.suffix.lower()
        
        # 按文件类型分类检测
        
        # 1. 测试文件
        if "test_" in file_name or "import pytest" in content or "test" in file_path.parts:
            return "🧪 测试类"
        
        # 2. 配置文件
        if file_suffix in ['.json', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.xml', '.env']:
            return "🔧 配置项"
        elif "config" in file_name or "settings" in content_lower:
            return "🔧 配置项"
            
        # 3. 文档文件
        if file_suffix in ['.md', '.rst', '.txt'] and 'docs' in str(file_path):
            return "📋 文档类"
        elif file_suffix == '.md' or "documentation" in content_lower:
            return "📋 文档类"
        
        # 4. 脚本文件
        if file_suffix in ['.sh', '.bat', '.ps1']:
            if len(content.strip()) > 20:
                return "✅ 已完成" if "echo" in content or "function" in content else "🔄 开发中"
            else:
                return "📝 计划中"
        
        # 5. Web前端文件
        if file_suffix in ['.html', '.tsx', '.ts', '.js', '.css']:
            if file_suffix == '.html':
                return "✅ 已完成" if "<html>" in content and "</html>" in content else "🔄 开发中"
            elif file_suffix in ['.tsx', '.ts']:
                return "✅ 已完成" if "export" in content and len(content) > 200 else "🔄 开发中"
            elif file_suffix == '.js':
                return "✅ 已完成" if ("function" in content or "const " in content) and len(content) > 100 else "🔄 开发中"
            elif file_suffix == '.css':
                return "✅ 已完成" if content.count("{") > 2 else "🔄 开发中"
        
        # 6. C/C++文件
        if file_suffix in ['.cpp', '.hpp', '.h', '.c']:
            if file_suffix in ['.h', '.hpp']:
                return "✅ 已完成" if "#include" in content and len(content) > 50 else "📝 计划中"
            else:
                return "✅ 已完成" if ("int main" in content or "#include" in content) and len(content) > 100 else "🔄 开发中"
        
        # 7. 数据和脚本文件  
        if file_suffix in ['.csv', '.sql']:
            if file_suffix == '.csv':
                # 区分配置数据和原始股票数据
                if any(keyword in content_lower for keyword in ['api', '接口', '配置', 'config', 'symbol', 'ts_code']):
                    return "🔧 配置项"  # API配置或接口说明
                elif any(keyword in content_lower for keyword in ['open', 'high', 'low', 'close', 'volume', '开盘', '收盘']):
                    return "⚠️ 数据文件"  # 股票数据，不应该在项目中
                else:
                    return "✅ 已完成" if content.count(',') > 5 else "📝 计划中"
            elif file_suffix == '.sql':
                return "✅ 已完成" if ("CREATE" in content or "SELECT" in content) else "🔄 开发中"
        
        # 8. Python文件 (原有逻辑增强)
        if file_suffix in ['.py', '.pyi', '.pyx', '.pxd']:
            if len(content.strip()) < 50:
                return "📝 计划中"
            elif "TODO" in content or "FIXME" in content or "待实现" in content:
                return "🔄 开发中"
            elif "技术债务" in content or "代码异味" in content:
                return "⚠️ 需重构"
            elif file_suffix == '.pyi':  # 类型声明文件
                return "✅ 已完成" if "def " in content or "class " in content else "📝 计划中"
            elif content.count("def ") > 5 and content.count("class ") > 0:
                return "✅ 已完成"
            elif "pass" == content.strip() or content.count("pass") > content.count("def "):
                return "📝 计划中"
            else:
                return "🔄 开发中"
        
        # 9. Jupyter Notebook
        if file_suffix == '.ipynb':
            return "🔄 开发中" if '"cell_type"' in content else "📝 计划中"
        
        # 10. 模板和示例文件
        if "template" in file_name or "example" in file_name:
            return "📋 文档类"
        
        # 11. 默认情况
        if len(content.strip()) < 20:
            return "📝 计划中"
        else:
            return "🔄 开发中"

    def _assess_priority(self, file_path: Path) -> str:
        """评估文件优先级"""
        path_str = str(file_path).lower()
        file_name = file_path.name.lower()
        
        # P0关键文件
        if any(keyword in path_str for keyword in ["service", "core", "main", "engine", "manager"]):
            return "P0_关键"
        elif any(keyword in file_name for keyword in ["executor", "processor", "router"]):
            return "P0_关键"
            
        # P1重要文件  
        elif any(keyword in path_str for keyword in ["adapter", "interface", "api", "controller"]):
            return "P1_重要"
        elif any(keyword in file_name for keyword in ["analyzer", "validator", "monitor"]):
            return "P1_重要"
            
        # P2一般文件
        elif any(keyword in path_str for keyword in ["utils", "helper", "tool", "config"]):
            return "P2_一般"
        elif any(keyword in file_name for keyword in ["util", "helper", "config"]):
            return "P2_一般"
            
        # P3可选文件
        else:
            return "P3_可选"

    def _calculate_completion_rate(self, status_dist: Dict, total_files: int) -> float:
        """计算模块完成度"""
        if total_files == 0:
            return 0.0
            
        weights = {
            "✅ 已完成": 1.0,
            "🔄 开发中": 0.6,
            "🔧 配置项": 0.8,
            "🧪 测试类": 0.5,
            "📝 计划中": 0.2,
            "⚠️ 需重构": 0.3,
            "📋 文档类": 0.9
        }
        
        weighted_sum = sum(
            status_dist.get(status, 0) * weight 
            for status, weight in weights.items()
        )
        
        return round(weighted_sum / total_files * 100, 1)

    def _generate_layer_summary(self, modules: Dict) -> Dict:
        """生成层级总结信息"""
        total_files = sum(module["file_count"] for module in modules.values())
        total_completion = sum(
            module["completion_rate"] * module["file_count"] 
            for module in modules.values()
        ) / total_files if total_files > 0 else 0
        
        status_summary = {}
        priority_summary = {}
        
        for module in modules.values():
            for status, count in module["status_distribution"].items():
                status_summary[status] = status_summary.get(status, 0) + count
            for priority, count in module["priority_distribution"].items():
                priority_summary[priority] = priority_summary.get(priority, 0) + count
        
        return {
            "total_files": total_files,
            "completion_rate": round(total_completion, 1),
            "status_distribution": status_summary,
            "priority_distribution": priority_summary,
            "module_count": len(modules)
        }

    def generate_markdown_report(self, layer_name: str, scan_result: Dict) -> str:
        """生成Markdown格式的追踪报告"""
        template = f"""# {layer_name} 详细文件追踪报告

**扫描时间**: {scan_result['scan_time']}
**总文件数**: {scan_result['total_files']}个
**完成度**: {scan_result['summary']['completion_rate']}%
**模块数量**: {scan_result['summary']['module_count']}个

## 📊 模块分布统计

"""
        
        # 按完成度排序模块
        sorted_modules = sorted(
            scan_result['modules'].items(),
            key=lambda x: x[1]['completion_rate'],
            reverse=True
        )
        
        for module_name, module_info in sorted_modules:
            completion = module_info['completion_rate']
            file_count = module_info['file_count']
            
            # 状态图标
            if completion >= 80:
                status_icon = "✅"
            elif completion >= 50:
                status_icon = "🔄"
            elif completion >= 20:
                status_icon = "📝"
            else:
                status_icon = "⚪"
                
            template += f"""### {status_icon} {module_name}
**完成度**: {completion}% | **文件数**: {file_count}个

```yaml
文件状态分布:
"""
            
            # 状态分布
            for status, count in module_info['status_distribution'].items():
                template += f"  {status}: {count}个文件\n"
                
            template += "```\n\n"
        
        return template

    def save_tracking_history(self, scan_results: Dict):
        """保存追踪历史记录"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        history_file = self.tracking_history / f"file_tracking_{timestamp}.json"
        
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(scan_results, f, ensure_ascii=False, indent=2)

    def cleanup_old_history(self, days_to_keep: int = 30):
        """清理过期的历史记录"""
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        for history_file in self.tracking_history.glob("file_tracking_*.json"):
            file_time = datetime.fromtimestamp(history_file.stat().st_mtime)
            if file_time < cutoff_date:
                history_file.unlink()

    def run_full_scan(self) -> Dict:
        """执行全项目扫描"""
        full_scan_result = {
            "scan_time": datetime.now().isoformat(),
            "project_root": str(self.project_root),
            "layers": {}
        }
        
        # 先扫描项目根目录文件
        print("🔍 扫描项目根目录...")
        project_root_info = self._scan_module(self.project_root, module_name="project_root")
        if project_root_info["file_count"] > 0:
            full_scan_result["layers"]["PROJECT_ROOT"] = {
                "layer_name": "PROJECT_ROOT",
                "scan_time": datetime.now().isoformat(),
                "total_files": project_root_info["file_count"],
                "modules": {"project_root": project_root_info},
                "summary": self._generate_layer_summary({"project_root": project_root_info})
            }
        
        # 然后扫描各个层级
        for layer_name in self.layers.keys():
            print(f"🔍 扫描 {layer_name}...")
            layer_result = self.scan_layer(layer_name)
            full_scan_result["layers"][layer_name] = layer_result
        
        # 保存历史记录
        self.save_tracking_history(full_scan_result)
        
        # 清理过期记录
        self.cleanup_old_history()
        
        return full_scan_result

    def generate_daily_report(self) -> str:
        """生成每日追踪报告"""
        scan_result = self.run_full_scan()
        
        report = f"""# 📊 每日文件追踪报告

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**项目路径**: {self.project_root}

## 🏛️ 五层架构统计

| 层级 | 文件总数 | 完成度 | 状态 |
|------|---------|--------|------|
"""
        
        total_files = 0
        total_completion = 0
        
        for layer_name, layer_data in scan_result["layers"].items():
            if "summary" in layer_data:
                files = layer_data["summary"]["total_files"]
                completion = layer_data["summary"]["completion_rate"]
                
                total_files += files
                total_completion += completion * files
                
                # 状态图标
                if completion >= 80:
                    status = "🟢 优秀"
                elif completion >= 60:
                    status = "🟡 良好"
                elif completion >= 40:
                    status = "🟠 待改进"
                else:
                    status = "🔴 需关注"
                
                report += f"| {layer_name} | {files}个 | {completion}% | {status} |\n"
        
        overall_completion = total_completion / total_files if total_files > 0 else 0
        
        report += f"""
## 📈 整体项目统计

- **总文件数**: {total_files}个
- **整体完成度**: {overall_completion:.1f}%
- **扫描时间**: {scan_result['scan_time']}

## 🎯 今日关注要点

### 🔥 优先级文件状态
"""
        
        # 统计各层级的P0文件状态
        p0_stats = {}
        for layer_name, layer_data in scan_result["layers"].items():
            if "modules" in layer_data:
                for module_name, module_info in layer_data["modules"].items():
                    p0_count = module_info["priority_distribution"].get("P0_关键", 0)
                    if p0_count > 0:
                        p0_stats[f"{layer_name}/{module_name}"] = p0_count
        
        for module, count in sorted(p0_stats.items(), key=lambda x: x[1], reverse=True)[:5]:
            report += f"- {module}: {count}个P0关键文件\n"
        
        return report

def main():
    parser = argparse.ArgumentParser(description="claude_workspace文件追踪自动化工具")
    parser.add_argument('--scan', choices=['all', 'L_UI', 'GATEWAY_LAYER',
                                         'SERVICE_LAYER', 'ADAPTER_LAYER', 'STORAGE_LAYER'],
                       help='扫描指定层级')
    parser.add_argument('--report', choices=['daily', 'weekly', 'module'],
                       help='生成追踪报告')
    parser.add_argument('--update', help='更新指定的追踪文档')
    parser.add_argument('--project-root', help='项目根目录路径')
    
    args = parser.parse_args()
    
    # 初始化追踪器
    tracker = FileTrackingAutomator(args.project_root)
    
    if args.scan:
        if args.scan == 'all':
            print("🚀 执行全项目扫描...")
            result = tracker.run_full_scan()
            print(f"✅ 扫描完成! 总计 {sum(layer.get('summary', {}).get('total_files', 0) for layer in result['layers'].values())} 个文件")
        else:
            print(f"🔍 扫描 {args.scan}...")
            result = tracker.scan_layer(args.scan)
            print(f"✅ 扫描完成! {args.scan} 包含 {result.get('total_files', 0)} 个文件")
    
    elif args.report:
        if args.report == 'daily':
            print("📊 生成每日追踪报告...")
            report = tracker.generate_daily_report()
            
            # 保存报告
            report_file = tracker.claude_workspace / f"daily_tracking_report_{datetime.now().strftime('%Y%m%d')}.md"
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report)
            
            print(f"✅ 报告已保存: {report_file}")
            print("\n" + report[:500] + "...\n")  # 显示报告预览
    
    else:
        print("请指定操作参数。使用 --help 查看使用说明。")

if __name__ == "__main__":
    main()