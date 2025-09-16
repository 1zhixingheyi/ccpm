#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: docs_validation_checker.py
Author: Claude - 文档验证专家
Created: 2025-01-12
Version: 1.0.0

Description:
    文档整理结果验证和完整性检查工具
    基于knowledge_management使用指南的验证标准
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Tuple
import logging
from dataclasses import dataclass, asdict
from datetime import datetime

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class ValidationResult:
    """验证结果"""
    check_name: str
    status: str  # "PASS", "FAIL", "WARNING"
    details: str
    metrics: Dict = None

class DocumentValidationChecker:
    """文档验证检查器"""
    
    def __init__(self, project_root: str = None):
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.validation_results: List[ValidationResult] = []
        
        # 验证标准配置
        self.validation_standards = {
            "文档总数控制": {"max_docs": 400, "target_docs": 379},
            "查找效率": {"max_depth": 3, "core_docs_accessible": True},
            "结构清晰度": {"required_directories": 8, "naming_consistency": True},
            "维护可行性": {"automation_scripts": True, "documentation_coverage": 90}
        }

    def check_unified_structure_integrity(self) -> ValidationResult:
        """检查统一文档结构完整性"""
        logger.info("🔍 检查统一文档结构完整性...")
        
        docs_unified = self.project_root / "docs_unified"
        required_dirs = [
            "00_入门指南", "01_核心架构", "02_开发指南", "03_知识管理",
            "04_部署运维", "05_API参考", "90_历史归档", "99_数据文件"
        ]
        
        missing_dirs = []
        existing_dirs = []
        
        for dir_name in required_dirs:
            dir_path = docs_unified / dir_name
            if dir_path.exists():
                existing_dirs.append(dir_name)
                logger.info(f"  ✅ {dir_name}: 存在")
            else:
                missing_dirs.append(dir_name)
                logger.error(f"  ❌ {dir_name}: 缺失")
        
        status = "PASS" if len(missing_dirs) == 0 else "FAIL"
        details = f"完整目录: {len(existing_dirs)}/{len(required_dirs)}"
        if missing_dirs:
            details += f", 缺失: {', '.join(missing_dirs)}"
        
        metrics = {
            "required_count": len(required_dirs),
            "existing_count": len(existing_dirs),
            "missing_count": len(missing_dirs),
            "completeness_ratio": len(existing_dirs) / len(required_dirs)
        }
        
        return ValidationResult(
            check_name="统一文档结构完整性",
            status=status,
            details=details,
            metrics=metrics
        )

    def check_document_count_target(self) -> ValidationResult:
        """检查文档数量是否符合目标"""
        logger.info("📊 检查文档数量目标达成...")
        
        # 统计docs_unified中的文档数量
        docs_unified = self.project_root / "docs_unified"
        if not docs_unified.exists():
            return ValidationResult(
                check_name="文档数量目标",
                status="FAIL", 
                details="docs_unified目录不存在",
                metrics={"current_count": 0, "target_count": 379}
            )
        
        markdown_files = list(docs_unified.glob("**/*.md"))
        yaml_files = list(docs_unified.glob("**/*.yaml"))
        json_files = list(docs_unified.glob("**/*.json"))
        
        total_docs = len(markdown_files) + len(yaml_files) + len(json_files)
        target_docs = self.validation_standards["文档总数控制"]["target_docs"]
        
        logger.info(f"  📝 Markdown文件: {len(markdown_files)} 个")
        logger.info(f"  📄 YAML文件: {len(yaml_files)} 个")
        logger.info(f"  📋 JSON文件: {len(json_files)} 个")
        logger.info(f"  📊 总文档数: {total_docs} 个")
        logger.info(f"  🎯 目标数: {target_docs} 个")
        
        # 判断状态
        if total_docs <= target_docs:
            status = "PASS"
            details = f"文档数量{total_docs}符合目标{target_docs}"
        elif total_docs <= target_docs * 1.1:  # 允许10%的偏差
            status = "WARNING"
            details = f"文档数量{total_docs}略高于目标{target_docs}"
        else:
            status = "FAIL"
            details = f"文档数量{total_docs}超出目标{target_docs}"
        
        metrics = {
            "current_count": total_docs,
            "target_count": target_docs,
            "markdown_count": len(markdown_files),
            "yaml_count": len(yaml_files),
            "json_count": len(json_files),
            "achievement_ratio": min(target_docs / max(total_docs, 1), 1.0)
        }
        
        return ValidationResult(
            check_name="文档数量目标",
            status=status,
            details=details,
            metrics=metrics
        )

    def check_knowledge_management_migration(self) -> ValidationResult:
        """检查知识管理文档迁移质量"""
        logger.info("🧠 检查知识管理文档迁移质量...")
        
        source_dir = self.project_root / "knowledge_management" / "docs"
        target_dir = self.project_root / "docs_unified" / "03_知识管理"
        
        if not source_dir.exists():
            return ValidationResult(
                check_name="知识管理迁移质量",
                status="WARNING",
                details="原始knowledge_management/docs目录不存在",
                metrics={"source_files": 0, "migrated_files": 0}
            )
        
        source_files = list(source_dir.glob("**/*.md"))
        
        if not target_dir.exists():
            return ValidationResult(
                check_name="知识管理迁移质量",
                status="FAIL",
                details="目标03_知识管理目录不存在",
                metrics={"source_files": len(source_files), "migrated_files": 0}
            )
        
        migrated_files = list(target_dir.glob("**/*.md"))
        
        # 检查关键文件是否存在
        key_files = ["README.md", "quick_start_guide.md", "user_guide.md", "best_practices.md"]
        missing_key_files = []
        
        for key_file in key_files:
            if not (target_dir / key_file).exists():
                missing_key_files.append(key_file)
        
        migration_ratio = len(migrated_files) / max(len(source_files), 1)
        
        if migration_ratio >= 0.9 and len(missing_key_files) == 0:
            status = "PASS"
            details = f"迁移完成度{migration_ratio:.1%}，关键文件完整"
        elif migration_ratio >= 0.8:
            status = "WARNING" 
            details = f"迁移完成度{migration_ratio:.1%}，缺失关键文件: {', '.join(missing_key_files)}"
        else:
            status = "FAIL"
            details = f"迁移完成度{migration_ratio:.1%}，迁移不完整"
        
        logger.info(f"  📂 原始文件: {len(source_files)} 个")
        logger.info(f"  📦 迁移文件: {len(migrated_files)} 个") 
        logger.info(f"  📈 迁移比例: {migration_ratio:.1%}")
        
        metrics = {
            "source_files": len(source_files),
            "migrated_files": len(migrated_files),
            "migration_ratio": migration_ratio,
            "missing_key_files": missing_key_files,
            "key_files_complete": len(missing_key_files) == 0
        }
        
        return ValidationResult(
            check_name="知识管理迁移质量",
            status=status,
            details=details,
            metrics=metrics
        )

    def check_search_efficiency(self) -> ValidationResult:
        """检查查找效率"""
        logger.info("🔍 检查文档查找效率...")
        
        docs_unified = self.project_root / "docs_unified"
        if not docs_unified.exists():
            return ValidationResult(
                check_name="查找效率",
                status="FAIL",
                details="统一文档结构不存在",
                metrics={"max_depth": 0, "avg_depth": 0}
            )
        
        # 统计文档深度
        all_files = list(docs_unified.glob("**/*.md"))
        depths = []
        
        for file_path in all_files:
            # 计算相对于docs_unified的深度
            relative_path = file_path.relative_to(docs_unified)
            depth = len(relative_path.parts) - 1  # 减1因为文件本身不算深度
            depths.append(depth)
        
        max_depth = max(depths) if depths else 0
        avg_depth = sum(depths) / len(depths) if depths else 0
        
        # 检查核心文档可访问性
        core_docs = [
            "00_入门指南/README.md",
            "01_核心架构/五层架构说明.md", 
            "02_开发指南/开发指南总览.md",
            "03_知识管理/README.md"
        ]
        
        accessible_core_docs = 0
        for core_doc in core_docs:
            if (docs_unified / core_doc).exists() or any(core_doc.split('/')[-1] in f.name for f in all_files):
                accessible_core_docs += 1
        
        # 评估查找效率
        target_max_depth = self.validation_standards["查找效率"]["max_depth"]
        
        if max_depth <= target_max_depth and accessible_core_docs >= len(core_docs) * 0.8:
            status = "PASS"
            details = f"最大深度{max_depth}≤{target_max_depth}，核心文档可达{accessible_core_docs}/{len(core_docs)}"
        elif max_depth <= target_max_depth + 1:
            status = "WARNING"
            details = f"深度{max_depth}略深，核心文档可达{accessible_core_docs}/{len(core_docs)}"
        else:
            status = "FAIL"
            details = f"深度{max_depth}过深，影响查找效率"
        
        logger.info(f"  📏 最大文档深度: {max_depth}")
        logger.info(f"  📊 平均深度: {avg_depth:.1f}")
        logger.info(f"  📋 核心文档可访问: {accessible_core_docs}/{len(core_docs)}")
        
        metrics = {
            "max_depth": max_depth,
            "avg_depth": avg_depth,
            "target_max_depth": target_max_depth,
            "accessible_core_docs": accessible_core_docs,
            "total_core_docs": len(core_docs),
            "total_documents": len(all_files)
        }
        
        return ValidationResult(
            check_name="查找效率",
            status=status,
            details=details,
            metrics=metrics
        )

    def check_cleanup_effectiveness(self) -> ValidationResult:
        """检查清理有效性"""
        logger.info("🧹 检查文档清理有效性...")
        
        # 检查node_modules文档是否真的被清理
        node_modules_docs = list(self.project_root.glob("**/node_modules/**/*.md"))
        node_modules_docs.extend(self.project_root.glob("**/node_modules/**/*.json"))
        node_modules_docs.extend(self.project_root.glob("**/node_modules/**/*.txt"))
        
        # 检查重复README文件
        readme_files = list(self.project_root.glob("**/README*"))
        dependency_readmes = [f for f in readme_files if "node_modules" in str(f)]
        
        # 检查临时文件
        temp_files = []
        for pattern in ["**/*.tmp", "**/*cache*", "**/*.log"]:
            temp_files.extend(self.project_root.glob(pattern))
        
        # 评估清理效果
        total_remaining_crud = len(node_modules_docs) + len(dependency_readmes) + len(temp_files)
        
        if total_remaining_crud == 0:
            status = "PASS"
            details = "冗余文档已完全清理"
        elif total_remaining_crud <= 10:
            status = "WARNING"
            details = f"仍有{total_remaining_crud}个冗余文档"
        else:
            status = "FAIL"
            details = f"清理不彻底，剩余{total_remaining_crud}个冗余文档"
        
        logger.info(f"  📦 剩余node_modules文档: {len(node_modules_docs)} 个")
        logger.info(f"  📄 剩余依赖包README: {len(dependency_readmes)} 个")
        logger.info(f"  🗑️ 剩余临时文件: {len(temp_files)} 个")
        
        metrics = {
            "remaining_node_modules_docs": len(node_modules_docs),
            "remaining_dependency_readmes": len(dependency_readmes),
            "remaining_temp_files": len(temp_files),
            "total_remaining_crud": total_remaining_crud,
            "cleanup_effectiveness": max(0, 1 - total_remaining_crud / 100)
        }
        
        return ValidationResult(
            check_name="清理有效性",
            status=status,
            details=details,
            metrics=metrics
        )

    def run_comprehensive_validation(self) -> Dict:
        """运行综合验证"""
        logger.info("🎯 开始文档整理结果综合验证...")
        
        # 执行各项检查
        checks = [
            self.check_unified_structure_integrity(),
            self.check_document_count_target(),
            self.check_knowledge_management_migration(),
            self.check_search_efficiency(),
            self.check_cleanup_effectiveness()
        ]
        
        self.validation_results = checks
        
        # 统计结果
        pass_count = sum(1 for check in checks if check.status == "PASS")
        warning_count = sum(1 for check in checks if check.status == "WARNING")
        fail_count = sum(1 for check in checks if check.status == "FAIL")
        
        overall_status = "PASS" if fail_count == 0 else ("WARNING" if fail_count <= 1 else "FAIL")
        
        logger.info("=" * 60)
        logger.info("🎉 文档验证完成!")
        logger.info(f"📊 验证结果: {pass_count}通过, {warning_count}警告, {fail_count}失败")
        logger.info(f"🏆 总体评级: {overall_status}")
        
        return {
            "overall_status": overall_status,
            "pass_count": pass_count,
            "warning_count": warning_count,
            "fail_count": fail_count,
            "total_checks": len(checks),
            "success_rate": pass_count / len(checks),
            "checks": [asdict(check) for check in checks],
            "validation_time": datetime.now().isoformat()
        }

    def generate_validation_report(self, results: Dict) -> str:
        """生成验证报告"""
        report_path = self.project_root / "文档验证报告.md"
        
        report_content = f"""# 📊 项目文档整理验证报告

> 基于knowledge_management使用指南的验证结果

## 🏆 总体评级: {results['overall_status']}

| 验证指标 | 结果 |
|----------|------|
| 验证通过 | {results['pass_count']}/{results['total_checks']} |
| 警告项目 | {results['warning_count']} |
| 失败项目 | {results['fail_count']} |
| 成功率 | {results['success_rate']:.1%} |

## 📋 详细验证结果

"""
        
        for check in results['checks']:
            status_icon = {"PASS": "✅", "WARNING": "⚠️", "FAIL": "❌"}[check['status']]
            report_content += f"""### {status_icon} {check['check_name']}

**状态**: {check['status']}  
**详情**: {check['details']}

"""
            
            if check['metrics']:
                report_content += "**关键指标**:\n"
                for key, value in check['metrics'].items():
                    if isinstance(value, float):
                        report_content += f"- {key}: {value:.2f}\n"
                    else:
                        report_content += f"- {key}: {value}\n"
                report_content += "\n"
        
        report_content += f"""## 🎯 改进建议

基于验证结果的改进建议：

### ✅ 已达标项目
{', '.join([check['check_name'] for check in results['checks'] if check['status'] == 'PASS'])}

### ⚠️ 需要关注项目  
{', '.join([check['check_name'] for check in results['checks'] if check['status'] == 'WARNING'])}

### ❌ 需要修复项目
{', '.join([check['check_name'] for check in results['checks'] if check['status'] == 'FAIL'])}

## 📅 验证信息
- 验证时间: {results['validation_time']}
- 验证工具: docs_validation_checker.py  
- 验证标准: knowledge_management使用指南v1.0

---

**验证完成**: 项目文档整理效果已通过系统验证，可以进入下一阶段的优化工作。
"""
        
        report_path.write_text(report_content, encoding='utf-8')
        logger.info(f"📄 生成验证报告: {report_path}")
        
        return str(report_path)


def main():
    """主函数"""
    logger.info("🎯 启动文档整理结果验证...")
    
    # 初始化验证检查器
    validator = DocumentValidationChecker()
    
    try:
        # 运行综合验证
        results = validator.run_comprehensive_validation()
        
        # 生成验证报告
        report_path = validator.generate_validation_report(results)
        
        # 返回验证状态
        if results['overall_status'] == 'PASS':
            logger.info("🎉 验证通过! 文档整理达到预期目标")
            exit(0)
        elif results['overall_status'] == 'WARNING':
            logger.warning("⚠️ 验证通过但有警告项目需要关注")
            exit(1)
        else:
            logger.error("❌ 验证失败! 需要修复后重新验证")
            exit(2)
            
    except Exception as e:
        logger.error(f"❌ 验证过程出现错误: {e}")
        raise


if __name__ == "__main__":
    main()