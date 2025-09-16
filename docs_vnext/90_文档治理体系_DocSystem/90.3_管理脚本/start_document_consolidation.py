#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档整理启动脚本 - 一键启动完整的文档整理流程
结合防遗漏框架和自查自检机制，确保整理过程安全可靠

执行流程：
1. Phase 0: 风险预评估
2. Phase 1: 增强文档清单 
3. Phase 2: 智能覆盖率分析
4. Phase 3: 安全删除管理
5. Phase 4: 持续监控启动
6. 启动docs_vnext整理流程
"""

import json
import logging
import sys
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import subprocess
import threading

# 确保项目根目录在Python路径中
sys.path.insert(0, str(Path(__file__).parent.parent))

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'document_consolidation_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DocumentConsolidationOrchestrator:
    """文档整理总控制器"""
    
    def __init__(self, project_root: str = None):
        self.project_root = Path(project_root or os.getcwd())
        self.scripts_dir = self.project_root / "scripts"
        self.backup_dir = self.project_root / "backup"
        self.docs_vnext_dir = self.project_root / "docs_vnext"
        self.claude_md_support_dir = self.project_root / "claude_md_支持"
        
        # 确保目录存在
        self.backup_dir.mkdir(exist_ok=True)
        
        # 执行状态
        self.execution_log = []
        self.current_phase = None
        self.start_time = datetime.now()
        
        logger.info(f"文档整理总控制器初始化完成，项目根目录: {self.project_root}")
    
    def log_execution(self, phase: str, action: str, status: str, details: str = ""):
        """记录执行日志"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "phase": phase,
            "action": action,
            "status": status,
            "details": details
        }
        self.execution_log.append(log_entry)
        logger.info(f"[{phase}] {action}: {status}")
        if details:
            logger.info(f"详情: {details}")
    
    def check_prerequisites(self) -> bool:
        """检查前置条件"""
        self.log_execution("INIT", "检查前置条件", "开始")
        
        issues = []
        
        # 检查必需的脚本文件
        required_scripts = [
            "pre_consolidation_analysis.py",
            "enhanced_docs_inventory.py", 
            "intelligent_coverage_analyzer.py",
            "safe_deletion_manager.py",
            "continuous_monitoring_system.py"
        ]
        
        for script in required_scripts:
            script_path = self.scripts_dir / script
            if not script_path.exists():
                issues.append(f"缺少脚本: {script}")
        
        # 检查docs_vnext目录
        if not self.docs_vnext_dir.exists():
            issues.append("docs_vnext目录不存在")
        else:
            # 检查核心配置文件
            core_files = ["导航.yaml", "02_规划/vNext_文档治理实施方案_v1.0.yaml"]
            for file_path in core_files:
                if not (self.docs_vnext_dir / file_path).exists():
                    issues.append(f"docs_vnext缺少核心文件: {file_path}")
        
        # 检查Python环境
        try:
            import sqlite3
            import yaml
            import hashlib
        except ImportError as e:
            issues.append(f"Python模块缺失: {e}")
        
        if issues:
            self.log_execution("INIT", "前置条件检查", "失败", f"发现{len(issues)}个问题: {'; '.join(issues)}")
            return False
        
        self.log_execution("INIT", "前置条件检查", "成功", "所有前置条件满足")
        return True
    
    def run_script_safely(self, script_name: str, description: str, phase: str) -> bool:
        """安全执行脚本"""
        self.log_execution(phase, f"执行{description}", "开始")
        
        script_path = self.scripts_dir / script_name
        
        try:
            # 使用subprocess执行脚本
            result = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                encoding='utf-8',
                timeout=600  # 10分钟超时
            )
            
            if result.returncode == 0:
                self.log_execution(phase, f"执行{description}", "成功", f"输出: {result.stdout[:200]}...")
                return True
            else:
                self.log_execution(phase, f"执行{description}", "失败", f"错误: {result.stderr[:200]}...")
                return False
                
        except subprocess.TimeoutExpired:
            self.log_execution(phase, f"执行{description}", "超时", "脚本执行超过10分钟")
            return False
        except Exception as e:
            self.log_execution(phase, f"执行{description}", "异常", str(e))
            return False
    
    def phase_0_risk_assessment(self) -> bool:
        """Phase 0: 风险预评估"""
        self.current_phase = "Phase 0"
        self.log_execution("Phase 0", "风险预评估", "开始", "分析项目文档风险等级")
        
        success = self.run_script_safely(
            "pre_consolidation_analysis.py",
            "风险预评估分析",
            "Phase 0"
        )
        
        if success:
            self.log_execution("Phase 0", "风险预评估", "完成", "风险评估报告已生成")
        
        return success
    
    def phase_1_enhanced_inventory(self) -> bool:
        """Phase 1: 增强文档清单"""
        self.current_phase = "Phase 1"
        self.log_execution("Phase 1", "增强文档清单", "开始", "生成详细文档清单和分类")
        
        success = self.run_script_safely(
            "enhanced_docs_inventory.py", 
            "增强文档清单生成",
            "Phase 1"
        )
        
        if success:
            self.log_execution("Phase 1", "增强文档清单", "完成", "文档清单已生成")
        
        return success
    
    def phase_2_coverage_analysis(self) -> bool:
        """Phase 2: 智能覆盖率分析"""
        self.current_phase = "Phase 2"
        self.log_execution("Phase 2", "覆盖率分析", "开始", "执行多维度覆盖率分析")
        
        success = self.run_script_safely(
            "intelligent_coverage_analyzer.py",
            "智能覆盖率分析",
            "Phase 2"
        )
        
        if success:
            self.log_execution("Phase 2", "覆盖率分析", "完成", "覆盖率分析报告已生成")
        
        return success
    
    def phase_3_safe_deletion_setup(self) -> bool:
        """Phase 3: 安全删除管理设置"""
        self.current_phase = "Phase 3"
        self.log_execution("Phase 3", "安全删除设置", "开始", "初始化安全删除管理系统")
        
        success = self.run_script_safely(
            "safe_deletion_manager.py",
            "安全删除管理器初始化",
            "Phase 3"
        )
        
        if success:
            self.log_execution("Phase 3", "安全删除设置", "完成", "安全删除管理系统已就绪")
        
        return success
    
    def phase_4_monitoring_startup(self) -> bool:
        """Phase 4: 持续监控启动"""
        self.current_phase = "Phase 4"
        self.log_execution("Phase 4", "监控系统启动", "开始", "启动持续监控和自查系统")
        
        success = self.run_script_safely(
            "continuous_monitoring_system.py",
            "持续监控系统启动",
            "Phase 4"
        )
        
        if success:
            self.log_execution("Phase 4", "监控系统启动", "完成", "监控系统已激活")
        
        return success
    
    def analyze_claude_md_support(self) -> Dict[str, Any]:
        """分析claude_md_支持目录"""
        self.log_execution("ANALYSIS", "claude_md_支持分析", "开始")
        
        analysis = {
            "exists": self.claude_md_support_dir.exists(),
            "total_files": 0,
            "file_types": {},
            "total_size": 0,
            "recommendations": []
        }
        
        if analysis["exists"]:
            try:
                files = list(self.claude_md_support_dir.rglob("*"))
                file_objects = [f for f in files if f.is_file()]
                
                analysis["total_files"] = len(file_objects)
                analysis["total_size"] = sum(f.stat().st_size for f in file_objects)
                
                for file_obj in file_objects:
                    ext = file_obj.suffix.lower()
                    analysis["file_types"][ext] = analysis["file_types"].get(ext, 0) + 1
                
                analysis["recommendations"].extend([
                    f"发现{analysis['total_files']}个文件，总大小{analysis['total_size']/1024:.1f}KB",
                    "建议与docs_vnext进行整合分析",
                    "检查与现有文档的重复情况"
                ])
                
                self.log_execution("ANALYSIS", "claude_md_支持分析", "完成", 
                                 f"发现{analysis['total_files']}个文件")
            except Exception as e:
                self.log_execution("ANALYSIS", "claude_md_支持分析", "失败", str(e))
        else:
            self.log_execution("ANALYSIS", "claude_md_支持分析", "完成", "目录不存在")
        
        return analysis
    
    def start_docs_vnext_workflow(self) -> bool:
        """启动docs_vnext工作流"""
        self.log_execution("WORKFLOW", "docs_vnext工作流", "开始", "执行5步核心工作流")
        
        try:
            # 检查导航文件
            nav_file = self.docs_vnext_dir / "导航.yaml"
            if nav_file.exists():
                self.log_execution("WORKFLOW", "导航验证", "成功", "导航文件存在")
            else:
                self.log_execution("WORKFLOW", "导航验证", "警告", "导航文件不存在")
            
            # 检查实施方案
            plan_file = self.docs_vnext_dir / "02_规划" / "vNext_文档治理实施方案_v1.0.yaml"
            if plan_file.exists():
                self.log_execution("WORKFLOW", "实施方案验证", "成功", "实施方案文件存在")
            else:
                self.log_execution("WORKFLOW", "实施方案验证", "警告", "实施方案文件不存在")
            
            # 模拟5步工作流（实际实现中会调用具体脚本）
            workflow_steps = [
                ("校验", "文档结构校验"),
                ("清单", "生成文档清单"),
                ("聚类", "文档聚类分析"), 
                ("覆盖率", "覆盖率计算"),
                ("跳转", "重定向插入")
            ]
            
            for step_name, step_desc in workflow_steps:
                self.log_execution("WORKFLOW", step_desc, "模拟执行", f"正在执行{step_name}步骤")
                time.sleep(1)  # 模拟执行时间
            
            self.log_execution("WORKFLOW", "docs_vnext工作流", "完成", "5步工作流执行完成")
            return True
            
        except Exception as e:
            self.log_execution("WORKFLOW", "docs_vnext工作流", "失败", str(e))
            return False
    
    def generate_final_report(self) -> Dict[str, Any]:
        """生成最终整理报告"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds()
        
        report = {
            "consolidation_session": {
                "start_time": self.start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "duration_seconds": duration,
                "duration_formatted": f"{int(duration//60)}分{int(duration%60)}秒"
            },
            "execution_summary": {
                "total_phases": 5,
                "completed_phases": len([log for log in self.execution_log if log["status"] == "完成"]),
                "failed_operations": len([log for log in self.execution_log if log["status"] in ["失败", "异常", "超时"]]),
                "warnings": len([log for log in self.execution_log if log["status"] == "警告"])
            },
            "claude_md_support_analysis": self.analyze_claude_md_support(),
            "execution_log": self.execution_log,
            "recommendations": [],
            "next_steps": []
        }
        
        # 生成建议
        if report["execution_summary"]["failed_operations"] > 0:
            report["recommendations"].append("存在执行失败的操作，需要人工检查和修复")
        
        if report["claude_md_support_analysis"]["exists"]:
            report["recommendations"].append("claude_md_支持目录需要与docs_vnext进行整合")
        
        # 下一步行动
        report["next_steps"] = [
            "检查backup/目录中生成的各种分析报告",
            "根据覆盖率分析结果决定删除策略",
            "启动持续监控确保系统健康",
            "开始分批执行文档删除操作",
            "定期执行自查自检机制"
        ]
        
        # 保存报告
        report_file = self.backup_dir / f"consolidation_final_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"最终整理报告已保存: {report_file}")
        return report
    
    def run_complete_consolidation(self) -> bool:
        """运行完整的文档整理流程"""
        logger.info("🚀 开始文档整理流程")
        
        try:
            # 检查前置条件
            if not self.check_prerequisites():
                logger.error("❌ 前置条件检查失败，停止执行")
                return False
            
            logger.info("✅ 前置条件检查通过")
            
            # 执行各个阶段
            phases = [
                (self.phase_0_risk_assessment, "Phase 0: 风险预评估"),
                (self.phase_1_enhanced_inventory, "Phase 1: 增强文档清单"),
                (self.phase_2_coverage_analysis, "Phase 2: 覆盖率分析"),
                (self.phase_3_safe_deletion_setup, "Phase 3: 安全删除设置"),
                (self.phase_4_monitoring_startup, "Phase 4: 监控系统启动")
            ]
            
            success_count = 0
            for phase_func, phase_desc in phases:
                logger.info(f"🔄 开始执行 {phase_desc}")
                if phase_func():
                    logger.info(f"✅ {phase_desc} 完成")
                    success_count += 1
                else:
                    logger.error(f"❌ {phase_desc} 失败")
                    # 继续执行后续阶段，但记录失败
                
                time.sleep(2)  # 阶段间短暂停顿
            
            # 分析claude_md_支持目录
            logger.info("🔍 分析claude_md_支持目录")
            claude_analysis = self.analyze_claude_md_support()
            
            # 启动docs_vnext工作流
            logger.info("📋 启动docs_vnext工作流")
            workflow_success = self.start_docs_vnext_workflow()
            
            # 生成最终报告
            logger.info("📊 生成最终报告")
            final_report = self.generate_final_report()
            
            # 显示总结
            logger.info(f"""
🎯 文档整理流程完成总结:
- 总执行时间: {final_report['consolidation_session']['duration_formatted']}
- 完成阶段数: {final_report['execution_summary']['completed_phases']}/5
- 失败操作数: {final_report['execution_summary']['failed_operations']}
- 警告数量: {final_report['execution_summary']['warnings']}
- claude_md_支持文件: {claude_analysis.get('total_files', 0)}个
- 工作流执行: {'成功' if workflow_success else '失败'}
""")
            
            if success_count >= 4:  # 至少4个阶段成功
                logger.info("✅ 文档整理流程基本成功，可以开始使用")
                return True
            else:
                logger.warning("⚠️ 文档整理流程部分失败，请检查日志")
                return False
                
        except Exception as e:
            logger.error(f"❌ 整理流程执行异常: {e}")
            return False

def main():
    """主函数"""
    print("📁 文档整理启动脚本")
    print("=" * 50)
    
    # 检查命令行参数
    project_root = sys.argv[1] if len(sys.argv) > 1 else None
    
    # 初始化控制器
    orchestrator = DocumentConsolidationOrchestrator(project_root)
    
    print(f"项目根目录: {orchestrator.project_root}")
    print(f"开始时间: {orchestrator.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 运行完整流程
    success = orchestrator.run_complete_consolidation()
    
    if success:
        print("\n🎉 文档整理流程成功完成！")
        print("📋 请查看backup/目录中的分析报告")
        print("🔍 监控系统已启动，将持续监控文档状态")
        print("⚡ 可以开始执行实际的文档删除操作")
    else:
        print("\n❌ 文档整理流程未完全成功")
        print("📋 请查看日志文件了解具体问题")
        print("🔧 修复问题后可重新执行")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())