#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
docs_vnext目录扩展器 - Claude友好的目录结构扩展工具

功能:
1. 基于扩展规则安全地创建新目录结构
2. 分析现有文档并建议分类移动
3. 批量更新文档链接和导航配置
4. 验证扩展后的Claude友好性

使用:
  python scripts/docs_vnext_directory_expander.py --phase 1 --dry-run
  python scripts/docs_vnext_directory_expander.py --phase 1 --execute
"""

import json
import shutil
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import yaml


# 脚本位置: docs_vnext/90_文档治理体系_DocSystem/90.3_管理脚本/
# 需要往上3层到达项目根目录
ROOT = Path(__file__).resolve().parents[3]
DOCS_VNEXT = ROOT / "docs_vnext"
BACKUP_DIR = ROOT / "backup" / "docs_vnext_expansion"


class DirectoryExpansionRules:
    """目录扩展规则定义"""
    
    # Claude友好的目录扩展映射
    EXPANSION_MAP = {
        # Phase 1: 核心模块扩展
        1: {
            "20_模块开发_Modules": {
                "source": "03_模块",
                "subdirs": {
                    "L_UI层模块": ["前端框架.md", "组件设计.md", "用户体验.md"],
                    "L_GATEWAY层模块": ["API网关.md", "认证授权.md", "负载均衡.md"], 
                    "L_SERVICE层模块": ["业务服务.md", "服务编排.md", "数据处理.md"],
                    "L_ADAPTER层模块": ["数据适配器.md", "外部接口.md", "量化库集成.md"],
                    "L_STORAGE层模块": ["存储策略.md", "数据库设计.md", "缓存机制.md"],
                    "模块规范": ["模块文档模板.md", "接口标准.md", "测试规范.md"]
                }
            }
        },
        
        # Phase 2: 专业领域补充
        2: {
            "90_量化专业_Quantitative": {
                "source": None,  # 新创建
                "subdirs": {
                    "策略开发": ["策略框架.md", "因子研究.md", "风险管理.md"],
                    "数据管理": ["数据源集成.md", "数据清洗.md", "数据标准.md"],
                    "交易执行": ["执行算法.md", "订单管理.md", "风控系统.md"]
                }
            }
        },
        
        # Phase 3: 质量和运维
        3: {
            "30_测试质量_Testing": {
                "source": None,
                "subdirs": {
                    "测试策略": ["测试分层策略.md", "单元测试规范.md", "集成测试规范.md"],
                    "量化测试": ["策略回测.md", "数据质量测试.md", "性能基准测试.md"],
                    "质量保证": ["代码质量标准.md", "安全测试.md", "合规性检查.md"]
                }
            },
            "40_部署运维_Operations": {
                "source": None,
                "subdirs": {
                    "环境管理": ["开发环境.md", "测试环境.md", "生产环境.md"],
                    "部署策略": ["容器化部署.md", "蓝绿部署.md", "滚动升级.md"],
                    "监控运维": ["系统监控.md", "业务监控.md", "日志管理.md"]
                }
            }
        }
    }
    
    # 现有目录的重命名映射
    RENAME_MAP = {
        "00_总览": "00_项目总览_Overview",
        "01_架构": "10_系统架构_Architecture", 
        "02_规划": "11_项目规划_Planning",
        "03_模块": "20_模块开发_Modules",  # 将在Phase 1中扩展
        "06_工作流": "50_工作流程_Workflows",
        "07_开发首页": "60_开发工具_DevTools"
    }


class DocsVnextDirectoryExpander:
    """docs_vnext目录扩展器"""
    
    def __init__(self):
        self.rules = DirectoryExpansionRules()
        self.backup_created = False
        self.changes_log = []
    
    def expand_directory_structure(self, phase: int, dry_run: bool = True) -> Dict[str, Any]:
        """执行指定阶段的目录扩展"""
        print(f"🚀 开始执行Phase {phase}目录扩展...")
        
        if not dry_run and not self.backup_created:
            self._create_backup()
            self.backup_created = True
        
        expansion_config = self.rules.EXPANSION_MAP.get(phase, {})
        if not expansion_config:
            return {"error": f"Phase {phase}配置不存在"}
        
        results = {
            "phase": phase,
            "dry_run": dry_run,
            "changes": [],
            "created_dirs": [],
            "moved_files": [],
            "updated_files": [],
            "errors": []
        }
        
        try:
            for new_dir, config in expansion_config.items():
                result = self._expand_single_directory(new_dir, config, dry_run)
                results["changes"].extend(result.get("changes", []))
                results["created_dirs"].extend(result.get("created_dirs", []))
                results["moved_files"].extend(result.get("moved_files", []))
                results["errors"].extend(result.get("errors", []))
            
            if not dry_run:
                # 更新导航配置
                nav_result = self._update_navigation_config(phase)
                results["updated_files"].append("docs_vnext/导航.yaml")
                
                # 更新MCP知识图谱
                mcp_result = self._update_mcp_knowledge_graph(results)
                results["updated_files"].append("MCP知识图谱更新")
            
        except Exception as e:
            results["errors"].append(f"执行异常: {str(e)}")
        
        return results
    
    def _expand_single_directory(self, new_dir: str, config: Dict[str, Any], dry_run: bool) -> Dict[str, Any]:
        """扩展单个目录"""
        result = {
            "changes": [],
            "created_dirs": [],
            "moved_files": [],
            "errors": []
        }
        
        new_dir_path = DOCS_VNEXT / new_dir
        source_dir = config.get("source")
        subdirs = config.get("subdirs", {})
        
        # 1. 创建新目录结构
        if not dry_run:
            new_dir_path.mkdir(parents=True, exist_ok=True)
        result["created_dirs"].append(str(new_dir_path))
        result["changes"].append(f"创建目录: {new_dir}")
        
        # 2. 创建子目录和模板文件
        for subdir, template_files in subdirs.items():
            subdir_path = new_dir_path / subdir
            if not dry_run:
                subdir_path.mkdir(parents=True, exist_ok=True)
            result["created_dirs"].append(str(subdir_path))
            result["changes"].append(f"创建子目录: {new_dir}/{subdir}")
            
            # 创建模板文件
            for template_file in template_files:
                file_path = subdir_path / template_file
                if not dry_run and not file_path.exists():
                    self._create_template_file(file_path, new_dir, subdir)
                result["changes"].append(f"创建模板文件: {new_dir}/{subdir}/{template_file}")
        
        # 3. 移动现有文件(如果有源目录)
        if source_dir:
            source_path = DOCS_VNEXT / source_dir
            if source_path.exists():
                move_result = self._move_existing_files(source_path, new_dir_path, dry_run)
                result["moved_files"].extend(move_result["moved_files"])
                result["changes"].extend(move_result["changes"])
        
        return result
    
    def _create_template_file(self, file_path: Path, parent_dir: str, subdir: str):
        """创建模板Markdown文件"""
        title = file_path.stem
        content = f"""# {title}

> **所属模块**: {parent_dir} → {subdir}

## 📋 概述

*待完善：描述{title}的核心功能和职责*

## 🎯 设计目标

*待完善：明确设计目标和原则*

## 🔧 实现方案

*待完善：详细的实现方案和技术细节*

## 📊 关键指标

*待完善：性能指标、质量标准等*

## 🔗 相关文档

*待完善：相关文档链接*

## 📝 更新日志

- {self._get_current_date()}: 创建文档模板

---
**创建时间**: {self._get_current_date()}  
**维护人员**: Claude  
**文档状态**: 模板待完善
"""
        file_path.write_text(content, encoding='utf-8')
    
    def _move_existing_files(self, source_dir: Path, target_dir: Path, dry_run: bool) -> Dict[str, Any]:
        """移动现有文件到新目录结构"""
        result = {
            "moved_files": [],
            "changes": []
        }
        
        if not source_dir.exists():
            return result
        
        # 获取所有.md文件
        md_files = list(source_dir.rglob("*.md"))
        
        for md_file in md_files:
            # 分析文件内容决定目标子目录
            target_subdir = self._analyze_file_category(md_file)
            target_path = target_dir / target_subdir / md_file.name
            
            if not dry_run:
                target_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(md_file), str(target_path))
            
            result["moved_files"].append({
                "from": str(md_file),
                "to": str(target_path)
            })
            result["changes"].append(f"移动文件: {md_file.name} → {target_subdir}/")
        
        return result
    
    def _analyze_file_category(self, file_path: Path) -> str:
        """分析文件内容决定分类目录"""
        try:
            content = file_path.read_text(encoding='utf-8').lower()
            
            # 基于关键词分析
            if any(keyword in content for keyword in ["ui", "前端", "界面", "组件"]):
                return "L_UI层模块"
            elif any(keyword in content for keyword in ["gateway", "网关", "api", "认证"]):
                return "L_GATEWAY层模块"  
            elif any(keyword in content for keyword in ["service", "服务", "业务", "逻辑"]):
                return "L_SERVICE层模块"
            elif any(keyword in content for keyword in ["adapter", "适配", "集成", "外部"]):
                return "L_ADAPTER层模块"
            elif any(keyword in content for keyword in ["storage", "存储", "数据库", "缓存"]):
                return "L_STORAGE层模块"
            else:
                return "模块规范"  # 默认分类
                
        except Exception:
            return "模块规范"  # 异常时的默认分类
    
    def _update_navigation_config(self, phase: int) -> bool:
        """更新导航配置文件"""
        nav_file = DOCS_VNEXT / "导航.yaml"
        
        try:
            # 读取现有导航
            current_nav = yaml.safe_load(nav_file.read_text(encoding='utf-8'))
            
            # 添加新的section
            expansion_config = self.rules.EXPANSION_MAP.get(phase, {})
            
            for new_dir, config in expansion_config.items():
                # 生成新section
                new_section = {
                    "id": new_dir.lower().replace("_", ""),
                    "title": new_dir,
                    "items": []
                }
                
                # 添加子目录下的文件
                subdirs = config.get("subdirs", {})
                for subdir, files in subdirs.items():
                    for file_name in files:
                        new_section["items"].append({
                            "path": f"{new_dir}/{subdir}/{file_name}"
                        })
                
                current_nav["sections"].append(new_section)
            
            # 保存更新后的导航
            nav_file.write_text(yaml.dump(current_nav, allow_unicode=True, default_flow_style=False), encoding='utf-8')
            return True
            
        except Exception as e:
            print(f"❌ 更新导航配置失败: {e}")
            return False
    
    def _update_mcp_knowledge_graph(self, results: Dict[str, Any]) -> bool:
        """更新MCP知识图谱"""
        try:
            # 这里调用MCP导入脚本更新知识图谱
            import subprocess
            result = subprocess.run(
                ["python", "scripts/mcp_import_docs.py"],
                capture_output=True,
                text=True,
                cwd=ROOT
            )
            return result.returncode == 0
        except Exception as e:
            print(f"❌ 更新MCP知识图谱失败: {e}")
            return False
    
    def _create_backup(self):
        """创建完整备份"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = BACKUP_DIR / f"backup_{timestamp}"
        
        backup_path.mkdir(parents=True, exist_ok=True)
        shutil.copytree(DOCS_VNEXT, backup_path / "docs_vnext")
        
        print(f"✅ 创建备份: {backup_path}")
    
    def _get_current_date(self) -> str:
        """获取当前日期"""
        import datetime
        return datetime.datetime.now().strftime("%Y-%m-%d")
    
    def validate_claude_friendliness(self) -> Dict[str, Any]:
        """验证Claude友好性"""
        validation_results = {
            "directory_depth": self._check_directory_depth(),
            "naming_convention": self._check_naming_convention(),
            "file_distribution": self._check_file_distribution(),
            "navigation_integrity": self._check_navigation_integrity(),
            "overall_score": 0
        }
        
        # 计算总分
        scores = [result.get("score", 0) for result in validation_results.values() if isinstance(result, dict)]
        validation_results["overall_score"] = sum(scores) / len(scores) if scores else 0
        
        return validation_results
    
    def _check_directory_depth(self) -> Dict[str, Any]:
        """检查目录深度是否符合3层限制"""
        max_depth = 0
        violations = []
        
        for path in DOCS_VNEXT.rglob("*"):
            if path.is_dir():
                depth = len(path.relative_to(DOCS_VNEXT).parts)
                max_depth = max(max_depth, depth)
                if depth > 3:
                    violations.append(str(path))
        
        return {
            "max_depth": max_depth,
            "violations": violations,
            "score": 100 if max_depth <= 3 else 50,
            "message": "目录深度检查通过" if max_depth <= 3 else f"目录过深: {max_depth}层"
        }
    
    def _check_naming_convention(self) -> Dict[str, Any]:
        """检查命名规范"""
        pattern = re.compile(r'^\d{2}_[\u4e00-\u9fff]+_[A-Za-z]+$')
        violations = []
        
        for path in DOCS_VNEXT.iterdir():
            if path.is_dir() and not pattern.match(path.name):
                violations.append(path.name)
        
        score = 100 if not violations else max(0, 100 - len(violations) * 20)
        
        return {
            "violations": violations,
            "score": score,
            "message": "命名规范检查通过" if not violations else f"命名不规范: {violations}"
        }
    
    def _check_file_distribution(self) -> Dict[str, Any]:
        """检查文件分布是否合理"""
        dir_file_counts = {}
        
        for path in DOCS_VNEXT.rglob("*.md"):
            parent = path.parent.relative_to(DOCS_VNEXT)
            dir_file_counts[str(parent)] = dir_file_counts.get(str(parent), 0) + 1
        
        overcrowded = [d for d, count in dir_file_counts.items() if count > 20]
        
        return {
            "file_counts": dir_file_counts,
            "overcrowded_dirs": overcrowded,
            "score": 100 if not overcrowded else 70,
            "message": "文件分布合理" if not overcrowded else f"目录文件过多: {overcrowded}"
        }
    
    def _check_navigation_integrity(self) -> Dict[str, Any]:
        """检查导航完整性"""
        nav_file = DOCS_VNEXT / "导航.yaml"
        if not nav_file.exists():
            return {"score": 0, "message": "导航文件不存在"}
        
        try:
            nav_data = yaml.safe_load(nav_file.read_text(encoding='utf-8'))
            broken_links = []
            
            for section in nav_data.get("sections", []):
                for item in section.get("items", []):
                    path = DOCS_VNEXT / item["path"]
                    if not path.exists():
                        broken_links.append(item["path"])
            
            score = 100 if not broken_links else max(0, 100 - len(broken_links) * 10)
            
            return {
                "broken_links": broken_links,
                "score": score,
                "message": "导航完整" if not broken_links else f"断链: {len(broken_links)}个"
            }
            
        except Exception as e:
            return {"score": 0, "message": f"导航解析失败: {e}"}


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="docs_vnext目录扩展器")
    parser.add_argument("--phase", type=int, choices=[1, 2, 3], help="扩展阶段")
    parser.add_argument("--dry-run", action="store_true", help="预览模式，不实际执行")
    parser.add_argument("--validate", action="store_true", help="验证Claude友好性")
    
    args = parser.parse_args()
    
    expander = DocsVnextDirectoryExpander()
    
    if args.validate:
        print("🔍 执行Claude友好性验证...")
        validation = expander.validate_claude_friendliness()
        print(f"📊 验证结果:")
        for key, result in validation.items():
            if isinstance(result, dict):
                print(f"  {key}: {result.get('message', result)}")
            else:
                print(f"  {key}: {result}")
        print(f"综合评分: {validation['overall_score']:.1f}/100")
        return
    
    if not args.phase:
        parser.error("扩展模式需要指定--phase参数")
    
    print(f"🚀 执行Phase {args.phase}目录扩展...")
    print(f"模式: {'预览' if args.dry_run else '执行'}")
    
    results = expander.expand_directory_structure(args.phase, args.dry_run)
    
    print(f"\n📊 执行结果:")
    print(f"  创建目录: {len(results['created_dirs'])}个")
    print(f"  移动文件: {len(results['moved_files'])}个") 
    print(f"  更新文件: {len(results['updated_files'])}个")
    print(f"  错误数量: {len(results['errors'])}个")
    
    if results["errors"]:
        print(f"\n❌ 错误列表:")
        for error in results["errors"]:
            print(f"  - {error}")
    
    if not args.dry_run:
        print(f"\n✅ Phase {args.phase}扩展完成!")
        print("建议执行: python scripts/docs_vnext_directory_expander.py --validate")


if __name__ == "__main__":
    main()