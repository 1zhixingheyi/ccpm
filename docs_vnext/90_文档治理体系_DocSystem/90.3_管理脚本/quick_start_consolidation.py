#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速启动文档整理脚本 - 简化版本
直接执行核心整理步骤，基于您的要求立即开始整理
"""

import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import shutil

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'quick_consolidation_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class QuickConsolidationManager:
    """快速文档整理管理器"""
    
    def __init__(self):
        self.project_root = Path.cwd()
        self.backup_dir = self.project_root / "backup"
        self.docs_vnext_dir = self.project_root / "docs_vnext"
        self.claude_md_support_dir = self.project_root / "claude_md_支持"
        
        # 确保目录存在
        self.backup_dir.mkdir(exist_ok=True)
        
        self.session_id = f"QUICK_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.start_time = datetime.now()
        
        logger.info(f"快速整理管理器启动，会话ID: {self.session_id}")
    
    def analyze_current_situation(self) -> Dict[str, Any]:
        """快速分析当前文档状况"""
        logger.info("🔍 分析当前文档状况...")
        
        analysis = {
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "directories": {},
            "file_stats": {},
            "recommendations": []
        }
        
        # 分析主要目录
        key_dirs = {
            "docs_vnext": self.docs_vnext_dir,
            "claude_md_支持": self.claude_md_support_dir,
            "backup": self.backup_dir,
            "L_STORAGE": self.project_root / "L_STORAGE",
            "L_SERVICE": self.project_root / "L_SERVICE",
            "scripts": self.project_root / "scripts"
        }
        
        total_files = 0
        total_size = 0
        
        for dir_name, dir_path in key_dirs.items():
            if dir_path.exists():
                try:
                    files = list(dir_path.rglob("*"))
                    file_objects = [f for f in files if f.is_file()]
                    dir_size = sum(f.stat().st_size for f in file_objects)
                    
                    analysis["directories"][dir_name] = {
                        "exists": True,
                        "file_count": len(file_objects),
                        "size_kb": dir_size / 1024,
                        "last_modified": max(f.stat().st_mtime for f in file_objects) if file_objects else 0
                    }
                    
                    total_files += len(file_objects)
                    total_size += dir_size
                    
                except Exception as e:
                    analysis["directories"][dir_name] = {
                        "exists": True,
                        "error": str(e)
                    }
            else:
                analysis["directories"][dir_name] = {"exists": False}
        
        analysis["file_stats"] = {
            "total_files": total_files,
            "total_size_kb": total_size / 1024,
            "total_size_mb": total_size / (1024 * 1024)
        }
        
        # 生成建议
        claude_support = analysis["directories"].get("claude_md_支持", {})
        docs_vnext = analysis["directories"].get("docs_vnext", {})
        
        if claude_support.get("exists") and docs_vnext.get("exists"):
            analysis["recommendations"].append("发现claude_md_支持和docs_vnext，建议进行内容整合分析")
        
        if analysis["file_stats"]["total_files"] > 1000:
            analysis["recommendations"].append("文件数量较多，建议分批处理")
        
        if analysis["file_stats"]["total_size_mb"] > 100:
            analysis["recommendations"].append("文件总大小较大，注意存储空间")
        
        # 保存分析结果
        analysis_file = self.backup_dir / f"quick_analysis_{self.session_id}.json"
        with open(analysis_file, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📊 分析完成：{total_files}个文件，{total_size/1024/1024:.1f}MB")
        return analysis
    
    def create_safe_backup(self, source_dirs: List[str]) -> bool:
        """创建安全备份"""
        logger.info("💾 创建安全备份...")
        
        backup_session_dir = self.backup_dir / self.session_id
        backup_session_dir.mkdir(exist_ok=True)
        
        try:
            for dir_name in source_dirs:
                source_path = self.project_root / dir_name
                if source_path.exists():
                    backup_path = backup_session_dir / dir_name
                    
                    # 如果是小目录，直接复制；如果是大目录，只备份关键文件
                    if dir_name in ["docs_vnext", "claude_md_支持"]:
                        shutil.copytree(source_path, backup_path, dirs_exist_ok=True)
                        logger.info(f"✅ 完整备份: {dir_name}")
                    else:
                        # 只备份重要文件
                        backup_path.mkdir(exist_ok=True)
                        for pattern in ["*.yaml", "*.yml", "*.md", "*.py"]:
                            for file_path in source_path.glob(pattern):
                                if file_path.is_file():
                                    shutil.copy2(file_path, backup_path / file_path.name)
                        logger.info(f"✅ 选择性备份: {dir_name}")
            
            # 创建备份清单
            manifest = {
                "session_id": self.session_id,
                "backup_time": datetime.now().isoformat(),
                "backed_up_dirs": source_dirs,
                "backup_location": str(backup_session_dir)
            }
            
            manifest_file = backup_session_dir / "backup_manifest.json"
            with open(manifest_file, 'w', encoding='utf-8') as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
            
            logger.info(f"💾 备份完成，位置: {backup_session_dir}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 备份失败: {e}")
            return False
    
    def integrate_claude_md_support(self) -> Dict[str, Any]:
        """整合claude_md_支持到docs_vnext"""
        logger.info("🔄 开始整合claude_md_支持到docs_vnext...")
        
        integration_result = {
            "status": "started",
            "processed_files": 0,
            "integrated_files": 0,
            "skipped_files": 0,
            "conflicts": [],
            "new_structure": {}
        }
        
        if not self.claude_md_support_dir.exists():
            logger.warning("claude_md_支持目录不存在")
            integration_result["status"] = "source_not_found"
            return integration_result
        
        if not self.docs_vnext_dir.exists():
            logger.info("创建docs_vnext目录")
            self.docs_vnext_dir.mkdir(parents=True)
        
        try:
            # 创建整合映射
            integration_mapping = {
                "CLAUDE.md": "00_总览/CLAUDE工作指南.md",
                "README.md": "00_总览/项目总览.md",
                "全系统项目开发文档架构总览.md": "00_总览/文档架构总览.md",
                
                "01_项目规划管理": "01_架构/项目规划",
                "02_数据架构设计": "01_架构/数据架构",
                "03_系统架构设计": "01_架构/系统架构",
                "04_业务模块设计": "03_模块/业务模块",
                
                "05_质量保证体系": "06_工作流/质量保证",
                "06_部署运维体系": "06_工作流/部署运维",
                "07_工具配置管理": "07_开发首页/工具配置",
                "08_知识管理体系": "07_开发首页/知识管理",
                
                "09_AI智能体集成": "03_模块/AI集成",
                "10_规范制度体系": "02_规划/规范制度"
            }
            
            for source_name, target_path in integration_mapping.items():
                source_path = self.claude_md_support_dir / source_name
                target_full_path = self.docs_vnext_dir / target_path
                
                if source_path.exists():
                    target_full_path.parent.mkdir(parents=True, exist_ok=True)
                    
                    if source_path.is_file():
                        # 文件整合
                        if target_full_path.exists():
                            integration_result["conflicts"].append(f"{target_path} - 目标已存在")
                            # 创建合并版本
                            merge_path = target_full_path.with_suffix(f".merged_{self.session_id}.md")
                            shutil.copy2(source_path, merge_path)
                            integration_result["skipped_files"] += 1
                        else:
                            shutil.copy2(source_path, target_full_path)
                            integration_result["integrated_files"] += 1
                    
                    elif source_path.is_dir():
                        # 目录整合
                        if target_full_path.exists():
                            # 合并目录内容
                            for item in source_path.rglob("*"):
                                if item.is_file():
                                    rel_path = item.relative_to(source_path)
                                    new_target = target_full_path / rel_path
                                    new_target.parent.mkdir(parents=True, exist_ok=True)
                                    
                                    if new_target.exists():
                                        merge_name = f"{new_target.stem}.merged_{self.session_id}{new_target.suffix}"
                                        merge_target = new_target.parent / merge_name
                                        shutil.copy2(item, merge_target)
                                        integration_result["conflicts"].append(f"{rel_path} - 已合并为 {merge_name}")
                                    else:
                                        shutil.copy2(item, new_target)
                                        integration_result["integrated_files"] += 1
                        else:
                            shutil.copytree(source_path, target_full_path)
                            dir_files = len(list(source_path.rglob("*")))
                            integration_result["integrated_files"] += dir_files
                    
                    integration_result["processed_files"] += 1
            
            # 创建导航文件
            if not (self.docs_vnext_dir / "导航.yaml").exists():
                nav_content = """# docs_vnext 导航结构
# 由claude_md_支持整合生成

sections:
  - name: "00_总览"
    description: "项目总览和核心指南"
    files:
      - "CLAUDE工作指南.md"
      - "项目总览.md" 
      - "文档架构总览.md"
  
  - name: "01_架构"
    description: "系统架构设计"
    subdirs:
      - "项目规划"
      - "数据架构"
      - "系统架构"
  
  - name: "02_规划"
    description: "实施规划"
    subdirs:
      - "规范制度"
  
  - name: "03_模块"
    description: "模块设计"
    subdirs:
      - "业务模块"
      - "AI集成"
  
  - name: "06_工作流"
    description: "工作流程"
    subdirs:
      - "质量保证"
      - "部署运维"
  
  - name: "07_开发首页"
    description: "开发工具"
    subdirs:
      - "工具配置"
      - "知识管理"

# 整合信息
integration:
  source: "claude_md_支持"
  session_id: "{session_id}"
  timestamp: "{timestamp}"
""".format(
                    session_id=self.session_id,
                    timestamp=datetime.now().isoformat()
                )
                
                with open(self.docs_vnext_dir / "导航.yaml", 'w', encoding='utf-8') as f:
                    f.write(nav_content)
                
                logger.info("✅ 创建导航文件")
            
            integration_result["status"] = "completed"
            integration_result["new_structure"] = self._analyze_docs_vnext_structure()
            
            # 保存整合结果
            result_file = self.backup_dir / f"integration_result_{self.session_id}.json"
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(integration_result, f, ensure_ascii=False, indent=2)
            
            logger.info(f"🔄 整合完成：处理{integration_result['processed_files']}项，整合{integration_result['integrated_files']}个文件")
            
        except Exception as e:
            logger.error(f"❌ 整合失败: {e}")
            integration_result["status"] = "failed"
            integration_result["error"] = str(e)
        
        return integration_result
    
    def _analyze_docs_vnext_structure(self) -> Dict[str, Any]:
        """分析docs_vnext结构"""
        if not self.docs_vnext_dir.exists():
            return {"exists": False}
        
        structure = {"exists": True, "directories": {}, "files": []}
        
        try:
            for item in self.docs_vnext_dir.iterdir():
                if item.is_dir():
                    dir_files = list(item.rglob("*"))
                    structure["directories"][item.name] = {
                        "file_count": len([f for f in dir_files if f.is_file()]),
                        "subdirs": [d.name for d in item.iterdir() if d.is_dir()]
                    }
                elif item.is_file():
                    structure["files"].append(item.name)
        
        except Exception as e:
            structure["error"] = str(e)
        
        return structure
    
    def generate_quick_report(self, analysis: Dict, integration: Dict) -> Dict[str, Any]:
        """生成快速整理报告"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        report = {
            "consolidation_session": {
                "session_id": self.session_id,
                "start_time": self.start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration_seconds": duration,
                "duration_formatted": f"{int(duration//60)}分{int(duration%60)}秒"
            },
            "initial_analysis": analysis,
            "integration_result": integration,
            "summary": {
                "claude_md_support_files": analysis["directories"].get("claude_md_支持", {}).get("file_count", 0),
                "docs_vnext_created": integration["status"] == "completed",
                "files_integrated": integration.get("integrated_files", 0),
                "conflicts_found": len(integration.get("conflicts", [])),
                "backup_created": True
            },
            "next_steps": [
                "检查docs_vnext目录的整合结果",
                "解决任何文件冲突",
                "验证整合后的文档结构",
                "开始使用docs_vnext作为统一文档源",
                "考虑删除claude_md_支持中已整合的内容"
            ],
            "files_created": [
                f"backup/{self.session_id}/",
                f"backup/quick_analysis_{self.session_id}.json",
                f"backup/integration_result_{self.session_id}.json",
                "docs_vnext/90_文档治理体系_DocSystem/导航.yaml"
            ]
        }
        
        # 保存最终报告
        report_file = self.backup_dir / f"quick_consolidation_report_{self.session_id}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        return report
    
    def run_quick_consolidation(self) -> bool:
        """运行快速整理流程"""
        logger.info("🚀 开始快速文档整理")
        
        try:
            # 1. 分析当前状况
            analysis = self.analyze_current_situation()
            
            # 2. 创建安全备份
            backup_dirs = ["claude_md_支持", "docs_vnext"]
            if not self.create_safe_backup(backup_dirs):
                logger.error("备份失败，停止整理")
                return False
            
            # 3. 整合claude_md_支持到docs_vnext
            integration_result = self.integrate_claude_md_support()
            
            # 4. 生成报告
            final_report = self.generate_quick_report(analysis, integration_result)
            
            # 显示结果
            logger.info(f"""
🎯 快速文档整理完成:
- 执行时间: {final_report['consolidation_session']['duration_formatted']}
- claude_md_支持文件: {final_report['summary']['claude_md_support_files']}个
- 整合文件: {final_report['summary']['files_integrated']}个
- 冲突数量: {final_report['summary']['conflicts_found']}个
- docs_vnext: {'✅ 已创建' if final_report['summary']['docs_vnext_created'] else '❌ 创建失败'}
""")
            
            if integration_result["status"] == "completed":
                logger.info("✅ 快速整理成功完成！")
                logger.info("📁 请查看docs_vnext目录和backup/目录中的结果")
                return True
            else:
                logger.warning("⚠️ 整理部分完成，请检查错误信息")
                return False
                
        except Exception as e:
            logger.error(f"❌ 快速整理失败: {e}")
            return False

def main():
    """主函数"""
    print("⚡ 快速文档整理启动")
    print("=" * 40)
    
    manager = QuickConsolidationManager()
    
    print(f"会话ID: {manager.session_id}")
    print(f"项目根目录: {manager.project_root}")
    print()
    
    success = manager.run_quick_consolidation()
    
    if success:
        print("\n🎉 快速整理成功完成！")
        print("📋 检查以下位置的结果:")
        print("   - docs_vnext/ (整合后的文档结构)")
        print(f"   - backup/{manager.session_id}/ (安全备份)")
        print("   - backup/*.json (分析报告)")
    else:
        print("\n❌ 快速整理未完全成功")
        print("📋 请检查日志了解详情")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())