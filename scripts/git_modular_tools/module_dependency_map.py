#!/usr/bin/env python3
"""
模块依赖关系映射工具
用于分析和可视化五层架构的模块依赖关系
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass
import subprocess
import re

@dataclass
class ModuleInfo:
    """模块信息"""
    name: str
    layer: str
    path: str
    dependencies: Set[str]
    dependents: Set[str]
    file_count: int
    lines_of_code: int

class ModuleDependencyAnalyzer:
    """模块依赖分析器"""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.modules = {}
        self.layer_order = ['L_UI', 'L_GATEWAY', 'L_SERVICE', 'L_ADAPTER', 'L_STORAGE']
        
    def analyze_project_structure(self) -> Dict[str, ModuleInfo]:
        """分析项目结构"""
        print("🔍 开始分析项目结构...")
        
        for layer in self.layer_order:
            layer_path = self.project_root / layer
            if layer_path.exists():
                self._analyze_layer(layer, layer_path)
        
        self._analyze_dependencies()
        return self.modules
    
    def _analyze_layer(self, layer: str, layer_path: Path):
        """分析单个层级"""
        print(f"   📂 分析 {layer} 层...")
        
        # 分析主模块
        main_module = f"{layer}_main"
        self.modules[main_module] = ModuleInfo(
            name=main_module,
            layer=layer,
            path=str(layer_path),
            dependencies=set(),
            dependents=set(),
            file_count=self._count_python_files(layer_path),
            lines_of_code=self._count_lines_of_code(layer_path)
        )
        
        # 分析子模块
        for sub_dir in layer_path.iterdir():
            if sub_dir.is_dir() and not sub_dir.name.startswith('.'):
                module_name = f"{layer}_{sub_dir.name}"
                self.modules[module_name] = ModuleInfo(
                    name=module_name,
                    layer=layer,
                    path=str(sub_dir),
                    dependencies=set(),
                    dependents=set(),
                    file_count=self._count_python_files(sub_dir),
                    lines_of_code=self._count_lines_of_code(sub_dir)
                )
    
    def _count_python_files(self, path: Path) -> int:
        """统计Python文件数量"""
        return len(list(path.rglob("*.py")))
    
    def _count_lines_of_code(self, path: Path) -> int:
        """统计代码行数"""
        total_lines = 0
        for py_file in path.rglob("*.py"):
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    total_lines += len([line for line in f if line.strip() and not line.strip().startswith('#')])
            except:
                continue
        return total_lines
    
    def _analyze_dependencies(self):
        """分析模块依赖关系"""
        print("🔗 分析模块依赖关系...")
        
        for module_name, module_info in self.modules.items():
            dependencies = self._find_import_dependencies(module_info.path)
            
            for dep in dependencies:
                # 查找对应的模块
                dep_module = self._find_module_by_import(dep)
                if dep_module and dep_module in self.modules:
                    module_info.dependencies.add(dep_module)
                    self.modules[dep_module].dependents.add(module_name)
    
    def _find_import_dependencies(self, module_path: str) -> Set[str]:
        """查找模块的import依赖"""
        dependencies = set()
        module_path = Path(module_path)
        
        for py_file in module_path.rglob("*.py"):
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # 查找import语句
                import_patterns = [
                    r'from\s+(L_\w+)\s+import',
                    r'import\s+(L_\w+)',
                    r'from\s+(L_\w+\.\w+)\s+import'
                ]
                
                for pattern in import_patterns:
                    matches = re.findall(pattern, content)
                    dependencies.update(matches)
                    
            except:
                continue
                
        return dependencies
    
    def _find_module_by_import(self, import_path: str) -> str:
        """根据import路径查找模块"""
        parts = import_path.split('.')
        layer = parts[0] if parts[0].startswith('L_') else None
        
        if layer:
            if len(parts) > 1:
                return f"{layer}_{parts[1]}"
            else:
                return f"{layer}_main"
        return None
    
    def generate_dependency_graph(self) -> str:
        """生成依赖关系图"""
        print("📊 生成依赖关系图...")
        
        graph_lines = []
        graph_lines.append("# 模块依赖关系图")
        graph_lines.append("")
        
        # 按层级组织
        for layer in self.layer_order:
            layer_modules = [m for m in self.modules.values() if m.layer == layer]
            if not layer_modules:
                continue
                
            graph_lines.append(f"## {layer} 层")
            graph_lines.append("")
            
            for module in layer_modules:
                graph_lines.append(f"### {module.name}")
                graph_lines.append(f"- **路径**: `{module.path}`")
                graph_lines.append(f"- **文件数**: {module.file_count}")
                graph_lines.append(f"- **代码行数**: {module.lines_of_code}")
                
                if module.dependencies:
                    graph_lines.append("- **依赖模块**:")
                    for dep in sorted(module.dependencies):
                        graph_lines.append(f"  - {dep}")
                        
                if module.dependents:
                    graph_lines.append("- **被依赖模块**:")
                    for dep in sorted(module.dependents):
                        graph_lines.append(f"  - {dep}")
                
                graph_lines.append("")
        
        return "\n".join(graph_lines)
    
    def generate_mermaid_diagram(self) -> str:
        """生成Mermaid流程图"""
        print("🎨 生成Mermaid图表...")
        
        mermaid_lines = []
        mermaid_lines.append("```mermaid")
        mermaid_lines.append("graph TD")
        mermaid_lines.append("")
        
        # 定义节点样式
        layer_colors = {
            'L_UI': 'fill:#e1f5fe',
            'L_GATEWAY': 'fill:#f3e5f5', 
            'L_SERVICE': 'fill:#e8f5e8',
            'L_ADAPTER': 'fill:#fff3e0',
            'L_STORAGE': 'fill:#fce4ec'
        }
        
        # 添加节点定义
        for module_name, module in self.modules.items():
            short_name = module_name.replace(f"{module.layer}_", "")
            mermaid_lines.append(f"    {module_name}[{short_name}<br/>Files:{module.file_count}<br/>LOC:{module.lines_of_code}]")
        
        mermaid_lines.append("")
        
        # 添加依赖关系
        for module_name, module in self.modules.items():
            for dep in module.dependencies:
                mermaid_lines.append(f"    {module_name} --> {dep}")
        
        mermaid_lines.append("")
        
        # 添加样式
        for layer, color in layer_colors.items():
            layer_modules = [m for m in self.modules.keys() if m.startswith(layer)]
            for module in layer_modules:
                mermaid_lines.append(f"    classDef {layer.lower()}Class {color}")
                mermaid_lines.append(f"    class {module} {layer.lower()}Class")
        
        mermaid_lines.append("```")
        
        return "\n".join(mermaid_lines)
    
    def analyze_circular_dependencies(self) -> List[List[str]]:
        """检测循环依赖"""
        print("🔄 检测循环依赖...")
        
        def dfs_cycle_detection(node, visited, rec_stack, path):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            if node in self.modules:
                for neighbor in self.modules[node].dependencies:
                    if neighbor not in visited:
                        cycle = dfs_cycle_detection(neighbor, visited, rec_stack, path)
                        if cycle:
                            return cycle
                    elif neighbor in rec_stack:
                        # 找到循环
                        cycle_start = path.index(neighbor)
                        return path[cycle_start:] + [neighbor]
            
            rec_stack.remove(node)
            path.pop()
            return None
        
        cycles = []
        visited = set()
        
        for module in self.modules:
            if module not in visited:
                cycle = dfs_cycle_detection(module, visited, set(), [])
                if cycle:
                    cycles.append(cycle)
        
        return cycles
    
    def generate_impact_analysis(self, module_name: str) -> Dict:
        """生成模块影响分析"""
        if module_name not in self.modules:
            return {"error": f"Module {module_name} not found"}
        
        module = self.modules[module_name]
        
        # 递归查找所有受影响的模块
        def find_all_dependents(mod_name, visited=None):
            if visited is None:
                visited = set()
            if mod_name in visited:
                return set()
            
            visited.add(mod_name)
            all_dependents = set()
            
            if mod_name in self.modules:
                direct_dependents = self.modules[mod_name].dependents
                all_dependents.update(direct_dependents)
                
                for dep in direct_dependents:
                    all_dependents.update(find_all_dependents(dep, visited))
            
            return all_dependents
        
        all_affected = find_all_dependents(module_name)
        
        return {
            "module": module_name,
            "layer": module.layer,
            "direct_dependents": list(module.dependents),
            "all_affected_modules": list(all_affected),
            "impact_scope": len(all_affected),
            "affected_layers": list(set(
                self.modules[mod].layer for mod in all_affected if mod in self.modules
            ))
        }


def main():
    """主函数"""
    project_root = "."
    analyzer = ModuleDependencyAnalyzer(project_root)
    
    # 分析项目结构
    modules = analyzer.analyze_project_structure()
    
    # 生成依赖关系图
    dependency_graph = analyzer.generate_dependency_graph()
    
    # 生成Mermaid图
    mermaid_diagram = analyzer.generate_mermaid_diagram()
    
    # 检测循环依赖
    cycles = analyzer.analyze_circular_dependencies()
    
    # 生成报告
    output_dir = Path("scripts/git_modular_tools/reports")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存依赖关系图
    with open(output_dir / "module_dependencies.md", "w", encoding="utf-8") as f:
        f.write(dependency_graph)
        f.write("\n\n")
        f.write(mermaid_diagram)
    
    # 保存JSON数据
    modules_data = {
        name: {
            "name": mod.name,
            "layer": mod.layer,
            "path": mod.path,
            "dependencies": list(mod.dependencies),
            "dependents": list(mod.dependents),
            "file_count": mod.file_count,
            "lines_of_code": mod.lines_of_code
        }
        for name, mod in modules.items()
    }
    
    with open(output_dir / "module_data.json", "w", encoding="utf-8") as f:
        json.dump(modules_data, f, indent=2, ensure_ascii=False)
    
    # 循环依赖报告
    if cycles:
        print("⚠️  发现循环依赖:")
        for i, cycle in enumerate(cycles):
            print(f"   循环 {i+1}: {' -> '.join(cycle)}")
    else:
        print("✅ 未发现循环依赖")
    
    print(f"\n📋 分析完成!")
    print(f"   - 发现 {len(modules)} 个模块")
    print(f"   - 报告保存在: {output_dir}")
    print(f"   - 依赖图: module_dependencies.md")
    print(f"   - 数据文件: module_data.json")

if __name__ == "__main__":
    main()