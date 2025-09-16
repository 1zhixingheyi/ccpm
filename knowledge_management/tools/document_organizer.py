#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
文档自动整理工具
Document Organizer Tool

基于document_version_manager.py提供的版本管理能力，实现自动化文档整理工具
"""

import sys
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import shutil

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from knowledge_management.tools.document_version_manager import DocumentVersionManager


class DocumentOrganizer:
    """文档整理器 - 自动化文档版本管理和整理"""
    
    def __init__(self, target_dir: str = None):
        """
        初始化文档整理器
        
        Args:
            target_dir: 目标整理目录，默认为项目根目录
        """
        self.target_dir = Path(target_dir) if target_dir else project_root
        self.version_manager = DocumentVersionManager()
        
        # 设置整理目录结构
        self.organized_dir = self.target_dir / "docs_organized"
        self.archive_dir = self.organized_dir / "archive"
        self.duplicates_dir = self.organized_dir / "duplicates"
        self.current_dir = self.organized_dir / "current"
        
        # 创建必要目录
        for dir_path in [self.organized_dir, self.archive_dir, self.duplicates_dir, self.current_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
            
        self.setup_logging()
    
    def setup_logging(self):
        """设置日志"""
        log_dir = self.target_dir / "knowledge_management" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / f"document_organizer_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
    
    def scan_documents(self, scan_dirs: List[str] = None) -> Dict[str, Any]:
        """
        扫描文档目录，识别所有文档文件
        
        Args:
            scan_dirs: 要扫描的目录列表，默认扫描常见文档目录
            
        Returns:
            扫描结果统计
        """
        self.logger.info("🔍 开始扫描文档文件...")
        
        if scan_dirs is None:
            scan_dirs = [
                "docs",
                "Claude文档体系", 
                "documentation",
                "文档",
                "说明"
            ]
        
        doc_files = []
        scan_stats = {
            "total_files": 0,
            "doc_files": 0,
            "scanned_dirs": [],
            "file_types": {}
        }
        
        # 文档文件扩展名
        doc_extensions = {'.md', '.txt', '.doc', '.docx', '.pdf', '.yaml', '.yml', '.rst'}
        
        for scan_dir in scan_dirs:
            scan_path = self.target_dir / scan_dir
            if scan_path.exists() and scan_path.is_dir():
                scan_stats["scanned_dirs"].append(str(scan_path))
                self.logger.info(f"📁 扫描目录: {scan_path}")
                
                for file_path in scan_path.rglob("*"):
                    if file_path.is_file():
                        scan_stats["total_files"] += 1
                        
                        if file_path.suffix.lower() in doc_extensions:
                            doc_files.append(str(file_path))
                            scan_stats["doc_files"] += 1
                            
                            # 统计文件类型
                            ext = file_path.suffix.lower()
                            scan_stats["file_types"][ext] = scan_stats["file_types"].get(ext, 0) + 1
        
        self.logger.info(f"✅ 扫描完成: 发现 {scan_stats['doc_files']} 个文档文件")
        return {
            "documents": doc_files,
            "statistics": scan_stats
        }
    
    def analyze_documents(self, documents: List[str]) -> Dict[str, Any]:
        """
        分析文档版本和重复情况
        
        Args:
            documents: 文档文件路径列表
            
        Returns:
            分析结果
        """
        self.logger.info("🔬 开始分析文档版本和重复情况...")
        
        # 使用版本管理器分析文档
        analysis_result = self.version_manager.analyze_document_versions(documents)
        
        # 增强分析结果
        enhanced_result = {
            "total_documents": len(documents),
            "version_groups": analysis_result.get("version_groups", {}),
            "duplicates": analysis_result.get("duplicates", []),
            "cleanup_plan": analysis_result.get("cleanup_plan", {}),
            "recommendations": self._generate_recommendations(analysis_result)
        }
        
        self.logger.info(f"📊 分析完成:")
        self.logger.info(f"  - 版本组: {len(enhanced_result['version_groups'])}")
        self.logger.info(f"  - 重复文档: {len(enhanced_result['duplicates'])}")
        self.logger.info(f"  - 清理建议: {len(enhanced_result['cleanup_plan'])}")
        
        return enhanced_result
    
    def _generate_recommendations(self, analysis_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成整理建议"""
        recommendations = []
        
        # 基于版本组的建议
        version_groups = analysis_result.get("version_groups", {})
        for group_name, group_info in version_groups.items():
            if len(group_info.get("versions", [])) > 1:
                recommendations.append({
                    "type": "version_consolidation",
                    "priority": "high",
                    "description": f"版本组 '{group_name}' 有 {len(group_info['versions'])} 个版本，建议保留最新版本",
                    "action": "consolidate_versions",
                    "target": group_name,
                    "details": group_info
                })
        
        # 基于重复文档的建议
        duplicates = analysis_result.get("duplicates", [])
        for duplicate_group in duplicates:
            if len(duplicate_group.get("files", [])) > 1:
                recommendations.append({
                    "type": "duplicate_removal",
                    "priority": "medium",
                    "description": f"发现 {len(duplicate_group['files'])} 个重复文档",
                    "action": "remove_duplicates",
                    "target": duplicate_group.get("representative_file"),
                    "details": duplicate_group
                })
        
        # 基于清理计划的建议
        cleanup_plan = analysis_result.get("cleanup_plan", {})
        for action, files in cleanup_plan.items():
            if files:
                recommendations.append({
                    "type": "cleanup_action",
                    "priority": "low" if action == "archive" else "medium",
                    "description": f"建议对 {len(files)} 个文件执行 '{action}' 操作",
                    "action": action,
                    "target": f"{len(files)} files",
                    "details": {"files": files}
                })
        
        return sorted(recommendations, key=lambda x: {"high": 3, "medium": 2, "low": 1}[x["priority"]], reverse=True)
    
    def execute_organization(self, analysis_result: Dict[str, Any], auto_approve: bool = False) -> Dict[str, Any]:
        """
        执行文档整理操作
        
        Args:
            analysis_result: 分析结果
            auto_approve: 是否自动执行所有操作
            
        Returns:
            执行结果统计
        """
        self.logger.info("🚀 开始执行文档整理...")
        
        execution_stats = {
            "moved_files": 0,
            "archived_files": 0,
            "removed_duplicates": 0,
            "errors": [],
            "operations": []
        }
        
        # 执行清理计划
        cleanup_plan = analysis_result.get("cleanup_plan", {})
        
        # 1. 移动当前版本到current目录
        keep_files = cleanup_plan.get("keep", [])
        for file_path in keep_files:
            try:
                self._move_to_current(file_path)
                execution_stats["moved_files"] += 1
                execution_stats["operations"].append(f"移动到current: {file_path}")
            except Exception as e:
                error_msg = f"移动文件失败 {file_path}: {e}"
                self.logger.error(error_msg)
                execution_stats["errors"].append(error_msg)
        
        # 2. 归档旧版本
        archive_files = cleanup_plan.get("archive", [])
        for file_path in archive_files:
            try:
                self._move_to_archive(file_path)
                execution_stats["archived_files"] += 1
                execution_stats["operations"].append(f"归档: {file_path}")
            except Exception as e:
                error_msg = f"归档文件失败 {file_path}: {e}"
                self.logger.error(error_msg)
                execution_stats["errors"].append(error_msg)
        
        # 3. 处理重复文档
        duplicates = analysis_result.get("duplicates", [])
        for duplicate_group in duplicates:
            try:
                self._handle_duplicates(duplicate_group)
                execution_stats["removed_duplicates"] += len(duplicate_group.get("files", [])) - 1
                execution_stats["operations"].append(f"处理重复文档组: {duplicate_group.get('representative_file')}")
            except Exception as e:
                error_msg = f"处理重复文档失败: {e}"
                self.logger.error(error_msg)
                execution_stats["errors"].append(error_msg)
        
        # 4. 生成整理报告
        self._generate_organization_report(analysis_result, execution_stats)
        
        self.logger.info("✅ 文档整理完成")
        self.logger.info(f"📊 执行统计:")
        self.logger.info(f"  - 移动文件: {execution_stats['moved_files']}")
        self.logger.info(f"  - 归档文件: {execution_stats['archived_files']}")
        self.logger.info(f"  - 清理重复: {execution_stats['removed_duplicates']}")
        self.logger.info(f"  - 错误数量: {len(execution_stats['errors'])}")
        
        return execution_stats
    
    def _move_to_current(self, file_path: str):
        """移动文件到current目录"""
        source = Path(file_path)
        target = self.current_dir / source.name
        
        # 如果目标文件已存在，添加时间戳
        if target.exists():
            stem = target.stem
            suffix = target.suffix
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target = self.current_dir / f"{stem}_{timestamp}{suffix}"
        
        shutil.move(str(source), str(target))
        self.logger.info(f"📁 移动到current: {source.name} -> {target}")
    
    def _move_to_archive(self, file_path: str):
        """移动文件到archive目录"""
        source = Path(file_path)
        
        # 保持原始目录结构
        relative_path = source.relative_to(self.target_dir)
        target = self.archive_dir / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.move(str(source), str(target))
        self.logger.info(f"📦 归档: {source.name} -> {target}")
    
    def _handle_duplicates(self, duplicate_group: Dict[str, Any]):
        """处理重复文档"""
        files = duplicate_group.get("files", [])
        representative = duplicate_group.get("representative_file")
        
        if not representative or len(files) <= 1:
            return
        
        # 将非代表文件移动到duplicates目录
        for file_path in files:
            if file_path != representative:
                source = Path(file_path)
                target = self.duplicates_dir / source.name
                
                # 处理文件名冲突
                counter = 1
                while target.exists():
                    stem = source.stem
                    suffix = source.suffix
                    target = self.duplicates_dir / f"{stem}_dup{counter}{suffix}"
                    counter += 1
                
                shutil.move(str(source), str(target))
                self.logger.info(f"🔄 移动重复文档: {source.name} -> {target}")
    
    def _generate_organization_report(self, analysis_result: Dict[str, Any], execution_stats: Dict[str, Any]):
        """生成整理报告"""
        report = {
            "organization_timestamp": datetime.now().isoformat(),
            "analysis_summary": {
                "total_documents": analysis_result.get("total_documents", 0),
                "version_groups": len(analysis_result.get("version_groups", {})),
                "duplicates_found": len(analysis_result.get("duplicates", [])),
                "recommendations": len(analysis_result.get("recommendations", []))
            },
            "execution_summary": execution_stats,
            "directory_structure": {
                "current": str(self.current_dir),
                "archive": str(self.archive_dir),
                "duplicates": str(self.duplicates_dir)
            },
            "recommendations": analysis_result.get("recommendations", [])
        }
        
        report_file = self.organized_dir / f"organization_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"📋 整理报告已生成: {report_file}")
    
    def quick_organize(self, scan_dirs: List[str] = None, auto_approve: bool = False) -> Dict[str, Any]:
        """
        快速整理文档 - 一键式操作
        
        Args:
            scan_dirs: 要扫描的目录列表
            auto_approve: 是否自动执行所有操作
            
        Returns:
            完整的整理结果
        """
        self.logger.info("🚀 开始快速文档整理...")
        
        # 1. 扫描文档
        scan_result = self.scan_documents(scan_dirs)
        
        # 2. 分析文档
        analysis_result = self.analyze_documents(scan_result["documents"])
        
        # 3. 执行整理
        execution_result = self.execute_organization(analysis_result, auto_approve)
        
        # 4. 合并结果
        complete_result = {
            "scan_statistics": scan_result["statistics"],
            "analysis_result": analysis_result,
            "execution_result": execution_result,
            "organization_completed": True,
            "organized_directory": str(self.organized_dir)
        }
        
        self.logger.info("🎉 快速文档整理完成！")
        self.logger.info(f"📁 整理结果保存在: {self.organized_dir}")
        
        return complete_result


def main():
    """主函数 - 命令行使用"""
    import argparse
    
    parser = argparse.ArgumentParser(description="文档自动整理工具")
    parser.add_argument("--target-dir", type=str, help="目标目录路径")
    parser.add_argument("--scan-dirs", nargs="+", help="要扫描的目录列表")
    parser.add_argument("--auto-approve", action="store_true", help="自动执行所有操作")
    parser.add_argument("--analyze-only", action="store_true", help="仅分析不执行整理")
    
    args = parser.parse_args()
    
    # 创建文档整理器
    organizer = DocumentOrganizer(args.target_dir)
    
    try:
        if args.analyze_only:
            # 仅分析模式
            scan_result = organizer.scan_documents(args.scan_dirs)
            analysis_result = organizer.analyze_documents(scan_result["documents"])
            
            print("\n📊 分析结果:")
            print(f"  - 总文档数: {analysis_result['total_documents']}")
            print(f"  - 版本组数: {len(analysis_result['version_groups'])}")
            print(f"  - 重复文档组: {len(analysis_result['duplicates'])}")
            print(f"  - 整理建议: {len(analysis_result['recommendations'])}")
            
            # 显示前5个建议
            for i, rec in enumerate(analysis_result['recommendations'][:5], 1):
                print(f"  {i}. [{rec['priority']}] {rec['description']}")
                
        else:
            # 完整整理模式
            result = organizer.quick_organize(args.scan_dirs, args.auto_approve)
            
            print("\n🎉 整理完成！")
            print(f"📁 整理结果: {result['organized_directory']}")
            print(f"📊 统计: 移动{result['execution_result']['moved_files']}个，归档{result['execution_result']['archived_files']}个")
            
    except Exception as e:
        print(f"❌ 整理失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()