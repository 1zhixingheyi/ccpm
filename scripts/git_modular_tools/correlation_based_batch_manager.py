#!/usr/bin/env python3
"""
基于相关性的分批Git管理器
根据文件变更相关性和方案计划驱动原则进行智能分批管理
"""

import os
import subprocess
import json
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import re
from collections import defaultdict

@dataclass
class FileChangeInfo:
    """文件变更信息"""
    path: str
    change_type: str  # M, A, D, R
    layer: str
    module: str
    component: str
    dependencies: Set[str]
    related_files: Set[str]

@dataclass
class BatchGroup:
    """分批组信息"""
    batch_id: str
    name: str
    description: str
    priority: int  # 1-10, 越小优先级越高
    files: List[str]
    dependencies: List[str]  # 依赖的其他batch
    risk_level: str  # low, medium, high
    estimated_time: str
    batch_type: str  # plan_driven, hotfix, feature, refactor

class CorrelationBasedBatchManager:
    """基于相关性的分批管理器"""
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.layers = ['L_UI', 'L_GATEWAY', 'L_SERVICE', 'L_ADAPTER', 'L_STORAGE']
        self.correlation_rules = self._load_correlation_rules()
        
    def _load_correlation_rules(self) -> Dict:
        """加载相关性规则配置"""
        return {
            # 方案计划文件相关性
            "plan_driven": {
                "MODULE_REFACTOR_GUIDE.yaml": {
                    "triggers": ["所有模块内文件", "README.md", "__init__.py"],
                    "priority": 1,
                    "batch_type": "plan_driven"
                }
            },
            
            # 层级内相关性
            "layer_correlation": {
                "__init__.py": {
                    "triggers": ["interfaces/", "services/", "models/", "utils/"],
                    "priority": 2
                },
                "interfaces/": {
                    "triggers": ["services/", "models/"],
                    "priority": 3
                },
                "models/": {
                    "triggers": ["services/", "utils/"],
                    "priority": 4
                },
                "services/": {
                    "triggers": ["utils/", "tests/"],
                    "priority": 5
                }
            },
            
            # 跨层相关性
            "cross_layer": {
                "storage_changes": {
                    "triggers": ["L_ADAPTER", "L_SERVICE"],
                    "priority": 6,
                    "risk": "high"
                },
                "service_changes": {
                    "triggers": ["L_GATEWAY", "L_UI"],
                    "priority": 7,
                    "risk": "medium"
                }
            },
            
            # 配置文件相关性
            "config_correlation": {
                "configuration_manager.py": {
                    "triggers": ["所有配置相关文件"],
                    "priority": 8,
                    "batch_type": "infrastructure"
                }
            }
        }
    
    def analyze_current_changes(self) -> List[FileChangeInfo]:
        """分析当前的文件变更"""
        print("🔍 分析当前文件变更...")
        
        changes = []
        
        # 获取Git状态
        result = subprocess.run(
            ['git', 'status', '--porcelain'],
            capture_output=True, text=True, cwd=self.project_root
        )
        
        for line in result.stdout.strip().split('\n'):
            if not line:
                continue
                
            change_type = line[:2].strip()
            file_path = line[3:]
            
            # 解析文件路径信息
            path_parts = Path(file_path).parts
            layer, module, component = self._parse_file_location(file_path)
            
            # 分析文件依赖
            dependencies = self._analyze_file_dependencies(file_path)
            related_files = self._find_related_files(file_path)
            
            changes.append(FileChangeInfo(
                path=file_path,
                change_type=change_type,
                layer=layer,
                module=module,
                component=component,
                dependencies=dependencies,
                related_files=related_files
            ))
        
        return changes
    
    def create_correlation_batches(self, changes: List[FileChangeInfo]) -> List[BatchGroup]:
        """基于相关性创建分批"""
        print("📦 基于相关性创建分批...")
        
        batches = []
        processed_files = set()
        
        # 1. 方案计划驱动批次（最高优先级）
        plan_batch = self._create_plan_driven_batch(changes, processed_files)
        if plan_batch:
            batches.append(plan_batch)
        
        # 2. 基础设施批次（配置、__init__.py等）
        infra_batch = self._create_infrastructure_batch(changes, processed_files)
        if infra_batch:
            batches.append(infra_batch)
        
        # 3. 层级内相关批次
        layer_batches = self._create_layer_batches(changes, processed_files)
        batches.extend(layer_batches)
        
        # 4. 跨层相关批次
        cross_batches = self._create_cross_layer_batches(changes, processed_files)
        batches.extend(cross_batches)
        
        # 5. 独立文件批次
        independent_batch = self._create_independent_batch(changes, processed_files)
        if independent_batch:
            batches.append(independent_batch)
        
        return sorted(batches, key=lambda b: b.priority)
    
    def _create_plan_driven_batch(self, changes: List[FileChangeInfo], processed: Set[str]) -> Optional[BatchGroup]:
        """创建方案计划驱动批次"""
        plan_files = []
        
        for change in changes:
            if change.path in processed:
                continue
                
            # MODULE_REFACTOR_GUIDE.yaml 相关文件
            if "MODULE_REFACTOR_GUIDE.yaml" in change.path:
                plan_files.append(change.path)
                processed.add(change.path)
                
                # 找到同模块相关文件
                layer = change.layer
                related_pattern = f"{layer}/"
                
                for related_change in changes:
                    if (related_change.path.startswith(related_pattern) and 
                        related_change.path not in processed):
                        # 同模块的README.md, __init__.py优先包含
                        if any(pattern in related_change.path for pattern in ['README.md', '__init__.py']):
                            plan_files.append(related_change.path)
                            processed.add(related_change.path)
        
        if not plan_files:
            return None
        
        return BatchGroup(
            batch_id="B001_PLAN",
            name="方案计划驱动更新",
            description="MODULE_REFACTOR_GUIDE.yaml及相关核心文件",
            priority=1,
            files=plan_files,
            dependencies=[],
            risk_level="high",
            estimated_time="30-45分钟",
            batch_type="plan_driven"
        )
    
    def _create_infrastructure_batch(self, changes: List[FileChangeInfo], processed: Set[str]) -> Optional[BatchGroup]:
        """创建基础设施批次"""
        infra_files = []
        infra_patterns = ['__init__.py', 'configuration_manager.py', 'config/', '.env']
        
        for change in changes:
            if change.path in processed:
                continue
                
            if any(pattern in change.path for pattern in infra_patterns):
                infra_files.append(change.path)
                processed.add(change.path)
        
        if not infra_files:
            return None
        
        return BatchGroup(
            batch_id="B002_INFRA",
            name="基础设施更新", 
            description="配置文件、__init__.py等基础设施",
            priority=2,
            files=infra_files,
            dependencies=["B001_PLAN"],
            risk_level="medium",
            estimated_time="15-30分钟",
            batch_type="infrastructure"
        )
    
    def _create_layer_batches(self, changes: List[FileChangeInfo], processed: Set[str]) -> List[BatchGroup]:
        """创建层级内相关批次"""
        layer_batches = []
        layer_groups = defaultdict(list)
        
        # 按层级分组未处理的文件
        for change in changes:
            if change.path in processed or not change.layer:
                continue
            layer_groups[change.layer].append(change)
        
        # 为每个层级创建批次
        for layer, layer_changes in layer_groups.items():
            if not layer_changes:
                continue
                
            # 按组件类型进一步分组
            component_groups = defaultdict(list)
            for change in layer_changes:
                component_groups[change.component].append(change)
            
            # 按相关性排序组件
            component_order = ['interfaces', 'models', 'services', 'utils', 'tests']
            
            batch_files = []
            for component in component_order:
                if component in component_groups:
                    for change in component_groups[component]:
                        batch_files.append(change.path)
                        processed.add(change.path)
            
            # 添加其他未分类的文件
            for component, changes_list in component_groups.items():
                if component not in component_order:
                    for change in changes_list:
                        if change.path not in processed:
                            batch_files.append(change.path)
                            processed.add(change.path)
            
            if batch_files:
                batch_id = f"B{len(layer_batches)+3:03d}_{layer.replace('L_', '')}"
                layer_batches.append(BatchGroup(
                    batch_id=batch_id,
                    name=f"{layer}层内更新",
                    description=f"{layer}层级内部组件更新",
                    priority=3 + len(layer_batches),
                    files=batch_files,
                    dependencies=["B002_INFRA"],
                    risk_level=self._assess_layer_risk(layer, batch_files),
                    estimated_time=self._estimate_batch_time(batch_files),
                    batch_type="layer_internal"
                ))
        
        return layer_batches
    
    def _create_cross_layer_batches(self, changes: List[FileChangeInfo], processed: Set[str]) -> List[BatchGroup]:
        """创建跨层相关批次"""
        cross_batches = []
        
        # 分析跨层影响
        storage_affected = any(c.layer == 'L_STORAGE' for c in changes if c.path not in processed)
        service_affected = any(c.layer == 'L_SERVICE' for c in changes if c.path not in processed)
        
        if storage_affected and service_affected:
            # 存储层变更影响服务层
            cross_files = []
            for change in changes:
                if (change.path not in processed and 
                    change.layer in ['L_STORAGE', 'L_ADAPTER', 'L_SERVICE']):
                    cross_files.append(change.path)
                    processed.add(change.path)
            
            if cross_files:
                cross_batches.append(BatchGroup(
                    batch_id="B900_CROSS",
                    name="跨层协调更新",
                    description="存储层变更引起的跨层影响",
                    priority=9,
                    files=cross_files,
                    dependencies=[f"B{i:03d}" for i in range(3, 8)],
                    risk_level="high",
                    estimated_time="45-60分钟",
                    batch_type="cross_layer"
                ))
        
        return cross_batches
    
    def _create_independent_batch(self, changes: List[FileChangeInfo], processed: Set[str]) -> Optional[BatchGroup]:
        """创建独立文件批次"""
        independent_files = []
        
        for change in changes:
            if change.path not in processed:
                independent_files.append(change.path)
        
        if not independent_files:
            return None
        
        return BatchGroup(
            batch_id="B999_MISC",
            name="独立文件更新",
            description="不相关的独立文件变更",
            priority=10,
            files=independent_files,
            dependencies=[],
            risk_level="low",
            estimated_time="10-20分钟",
            batch_type="miscellaneous"
        )
    
    def execute_batch_sequence(self, batches: List[BatchGroup], dry_run: bool = True) -> Dict[str, str]:
        """执行分批序列"""
        print(f"🚀 {'预览' if dry_run else '执行'}分批序列...")
        
        results = {}
        
        for batch in batches:
            print(f"\n📦 批次: {batch.name} (优先级: {batch.priority})")
            print(f"   文件数量: {len(batch.files)}")
            print(f"   风险等级: {batch.risk_level}")
            print(f"   预估时间: {batch.estimated_time}")
            
            if batch.dependencies:
                print(f"   依赖批次: {', '.join(batch.dependencies)}")
            
            if not dry_run:
                result = self._execute_single_batch(batch)
                results[batch.batch_id] = result
            else:
                print("   文件列表:")
                for file in batch.files:
                    print(f"     - {file}")
                results[batch.batch_id] = "dry_run_success"
        
        return results
    
    def _execute_single_batch(self, batch: BatchGroup) -> str:
        """执行单个批次"""
        try:
            # 根据批次类型执行不同策略
            if batch.batch_type == "plan_driven":
                return self._execute_plan_driven_batch(batch)
            elif batch.batch_type == "infrastructure":
                return self._execute_infrastructure_batch(batch)
            else:
                return self._execute_standard_batch(batch)
        except Exception as e:
            return f"error: {str(e)}"
    
    def _execute_plan_driven_batch(self, batch: BatchGroup) -> str:
        """执行方案计划驱动批次"""
        print("🎯 执行方案计划驱动批次...")
        
        # 验证是否有MODULE_REFACTOR_GUIDE.yaml
        guide_files = [f for f in batch.files if "MODULE_REFACTOR_GUIDE.yaml" in f]
        if not guide_files:
            return "warning: 缺少MODULE_REFACTOR_GUIDE.yaml文件"
        
        # 创建方案计划分支
        branch_name = f"plan-driven/{datetime.now().strftime('%Y%m%d-%H%M')}"
        subprocess.run(['git', 'checkout', '-b', branch_name], cwd=self.project_root)
        
        # 添加并提交文件
        for file in batch.files:
            subprocess.run(['git', 'add', file], cwd=self.project_root)
        
        commit_msg = f"""plan: {batch.name}

按照方案计划驱动开发原则更新:
- MODULE_REFACTOR_GUIDE.yaml配置
- 相关核心模块文件

批次ID: {batch.batch_id}
文件数量: {len(batch.files)}
风险等级: {batch.risk_level}
"""
        
        subprocess.run(['git', 'commit', '-m', commit_msg], cwd=self.project_root)
        return "success"
    
    def _execute_infrastructure_batch(self, batch: BatchGroup) -> str:
        """执行基础设施批次"""
        print("🏗️ 执行基础设施批次...")
        
        # 添加文件
        for file in batch.files:
            subprocess.run(['git', 'add', file], cwd=self.project_root)
        
        commit_msg = f"""infra: {batch.name}

基础设施更新:
{chr(10).join(f"- {file}" for file in batch.files[:10])}
{'... 等更多文件' if len(batch.files) > 10 else ''}

批次ID: {batch.batch_id}
"""
        
        subprocess.run(['git', 'commit', '-m', commit_msg], cwd=self.project_root)
        return "success"
    
    def _execute_standard_batch(self, batch: BatchGroup) -> str:
        """执行标准批次"""
        print(f"⚙️ 执行{batch.batch_type}批次...")
        
        # 添加文件
        for file in batch.files:
            subprocess.run(['git', 'add', file], cwd=self.project_root)
        
        commit_msg = f"""{batch.batch_type}: {batch.name}

{batch.description}

批次ID: {batch.batch_id}
文件数量: {len(batch.files)}
风险等级: {batch.risk_level}
"""
        
        subprocess.run(['git', 'commit', '-m', commit_msg], cwd=self.project_root)
        return "success"
    
    def generate_batch_plan_report(self, batches: List[BatchGroup]) -> str:
        """生成分批计划报告"""
        report_lines = []
        report_lines.append("# 基于相关性的分批Git管理计划")
        report_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        # 执行概要
        report_lines.append("## 📋 执行概要")
        report_lines.append(f"- **总批次数**: {len(batches)}")
        total_files = sum(len(b.files) for b in batches)
        report_lines.append(f"- **总文件数**: {total_files}")
        
        high_risk = len([b for b in batches if b.risk_level == "high"])
        if high_risk > 0:
            report_lines.append(f"- **高风险批次**: {high_risk} 个")
        
        report_lines.append("")
        
        # 批次详情
        report_lines.append("## 📦 批次详情")
        report_lines.append("")
        
        for batch in batches:
            report_lines.append(f"### {batch.name}")
            report_lines.append(f"- **批次ID**: `{batch.batch_id}`")
            report_lines.append(f"- **优先级**: {batch.priority}")
            report_lines.append(f"- **类型**: {batch.batch_type}")
            report_lines.append(f"- **风险等级**: {batch.risk_level}")
            report_lines.append(f"- **预估时间**: {batch.estimated_time}")
            report_lines.append(f"- **文件数量**: {len(batch.files)}")
            
            if batch.dependencies:
                report_lines.append(f"- **依赖批次**: {', '.join(batch.dependencies)}")
            
            report_lines.append(f"- **描述**: {batch.description}")
            report_lines.append("")
            
            report_lines.append("**包含文件**:")
            for file in batch.files:
                report_lines.append(f"- `{file}`")
            report_lines.append("")
        
        # 执行建议
        report_lines.append("## 💡 执行建议")
        report_lines.append("")
        
        plan_driven_batches = [b for b in batches if b.batch_type == "plan_driven"]
        if plan_driven_batches:
            report_lines.append("### 🎯 方案计划驱动批次")
            report_lines.append("- 严格按照MODULE_REFACTOR_GUIDE.yaml执行")
            report_lines.append("- 确保每个变更都符合方案计划")
            report_lines.append("- 如需调整方案，先获得用户授权")
            report_lines.append("")
        
        high_risk_batches = [b for b in batches if b.risk_level == "high"]
        if high_risk_batches:
            report_lines.append("### ⚠️ 高风险批次处理")
            report_lines.append("- 执行前进行完整备份")
            report_lines.append("- 逐个文件验证变更合理性")
            report_lines.append("- 完成后运行完整测试套件")
            report_lines.append("")
        
        return "\n".join(report_lines)
    
    def _parse_file_location(self, file_path: str) -> Tuple[str, str, str]:
        """解析文件位置信息"""
        path_parts = Path(file_path).parts
        
        layer = ""
        module = ""
        component = ""
        
        for part in path_parts:
            if part.startswith('L_'):
                layer = part
                break
        
        if layer and len(path_parts) > 1:
            layer_index = path_parts.index(layer)
            if layer_index + 1 < len(path_parts):
                module = path_parts[layer_index + 1]
            if layer_index + 2 < len(path_parts):
                component = path_parts[layer_index + 2]
        
        return layer, module, component
    
    def _analyze_file_dependencies(self, file_path: str) -> Set[str]:
        """分析文件依赖关系"""
        dependencies = set()
        
        try:
            if file_path.endswith('.py'):
                with open(self.project_root / file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # 查找import语句
                import_patterns = [
                    r'from\s+(L_\w+[\w\.]*)\s+import',
                    r'import\s+(L_\w+[\w\.]*)',
                ]
                
                for pattern in import_patterns:
                    matches = re.findall(pattern, content)
                    dependencies.update(matches)
        except:
            pass
        
        return dependencies
    
    def _find_related_files(self, file_path: str) -> Set[str]:
        """查找相关文件"""
        related = set()
        
        # 同目录文件
        file_dir = Path(file_path).parent
        related.add(str(file_dir / "__init__.py"))
        
        # 模块内相关文件
        if "interfaces" in file_path:
            related.add(file_path.replace("interfaces", "services"))
            related.add(file_path.replace("interfaces", "models"))
        elif "models" in file_path:
            related.add(file_path.replace("models", "services"))
        
        return related
    
    def _assess_layer_risk(self, layer: str, files: List[str]) -> str:
        """评估层级风险"""
        if layer == 'L_STORAGE':
            return "high"
        elif layer in ['L_SERVICE', 'L_ADAPTER']:
            return "medium"
        else:
            return "low"
    
    def _estimate_batch_time(self, files: List[str]) -> str:
        """估算批次处理时间"""
        file_count = len(files)
        if file_count <= 3:
            return "10-15分钟"
        elif file_count <= 8:
            return "20-30分钟"
        elif file_count <= 15:
            return "30-45分钟"
        else:
            return "45-60分钟"


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="基于相关性的分批Git管理器")
    parser.add_argument('--analyze', action='store_true', help='分析当前变更')
    parser.add_argument('--create-batches', action='store_true', help='创建分批计划')
    parser.add_argument('--execute', action='store_true', help='执行分批')
    parser.add_argument('--dry-run', action='store_true', help='预览模式')
    parser.add_argument('--output', default='scripts/git_modular_tools/reports', help='报告输出目录')
    
    args = parser.parse_args()
    
    manager = CorrelationBasedBatchManager()
    
    if args.analyze or not any([args.create_batches, args.execute]):
        # 分析当前变更
        changes = manager.analyze_current_changes()
        print(f"\n📊 发现 {len(changes)} 个文件变更")
        
        for change in changes:
            print(f"  {change.change_type} {change.path} ({change.layer}/{change.module})")
    
    if args.create_batches or args.execute:
        # 创建分批计划
        changes = manager.analyze_current_changes()
        batches = manager.create_correlation_batches(changes)
        
        # 生成报告
        report = manager.generate_batch_plan_report(batches)
        
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        report_file = output_dir / f"batch_plan_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"\n📋 分批计划已生成: {report_file}")
        
        if args.execute:
            # 执行分批
            results = manager.execute_batch_sequence(batches, dry_run=args.dry_run)
            
            print(f"\n✅ 分批执行{'预览' if args.dry_run else ''}完成")
            for batch_id, result in results.items():
                status = "✅" if result == "success" or result == "dry_run_success" else "❌"
                print(f"  {status} {batch_id}: {result}")


if __name__ == "__main__":
    main()