#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
文档版本管理系统测试脚本
Document Management System Test Script
"""

import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

def setup_logging():
    """设置日志"""
    log_dir = project_root / "knowledge_management" / "logs"
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / f"document_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    return logging.getLogger(__name__)

def test_document_version_manager(logger):
    """测试文档版本管理器"""
    logger.info("🧪 测试 1/3: 文档版本管理器")
    
    try:
        from knowledge_management.tools.document_version_manager import DocumentVersionManager
        
        manager = DocumentVersionManager()
        
        # 测试版本检测
        test_files = [
            "test_v1.0.md",
            "test_v2.0.md", 
            "test_final.md",
            "another_doc.md"
        ]
        
        logger.info("✅ 文档版本管理器导入成功")
        
        # 测试版本检测功能
        for test_file in test_files:
            version_info = manager.detect_version(test_file)
            logger.info(f"  文件: {test_file} -> 版本: {version_info.get('version', 'unknown')}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 文档版本管理器测试失败: {e}")
        return False

def test_document_organizer(logger):
    """测试文档整理器"""
    logger.info("🧪 测试 2/3: 文档整理器")
    
    try:
        from knowledge_management.tools.document_organizer import DocumentOrganizer
        
        organizer = DocumentOrganizer()
        
        logger.info("✅ 文档整理器初始化成功")
        
        # 测试扫描功能
        scan_result = organizer.scan_documents()
        
        logger.info(f"📊 扫描结果:")
        logger.info(f"  - 总文件数: {scan_result['statistics']['total_files']}")
        logger.info(f"  - 文档文件数: {scan_result['statistics']['doc_files']}")
        logger.info(f"  - 扫描目录数: {len(scan_result['statistics']['scanned_dirs'])}")
        
        # 如果找到文档，测试分析功能
        if scan_result['documents']:
            logger.info("🔬 测试文档分析功能...")
            
            # 只分析前5个文档，避免过长
            test_docs = scan_result['documents'][:5]
            analysis_result = organizer.analyze_documents(test_docs)
            
            logger.info(f"📈 分析结果:")
            logger.info(f"  - 分析文档数: {analysis_result['total_documents']}")
            logger.info(f"  - 版本组数: {len(analysis_result['version_groups'])}")
            logger.info(f"  - 重复组数: {len(analysis_result['duplicates'])}")
            logger.info(f"  - 建议数: {len(analysis_result['recommendations'])}")
            
            # 显示前3个建议
            for i, rec in enumerate(analysis_result['recommendations'][:3], 1):
                logger.info(f"  建议{i}: [{rec['priority']}] {rec['description']}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 文档整理器测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def test_real_documents(logger):
    """测试真实文档分析"""
    logger.info("🧪 测试 3/3: 真实文档分析")
    
    try:
        from knowledge_management.tools.document_organizer import DocumentOrganizer
        
        organizer = DocumentOrganizer()
        
        # 专门测试Claude文档体系
        claude_docs_dir = project_root / "Claude文档体系"
        
        if claude_docs_dir.exists():
            logger.info(f"📁 测试Claude文档体系: {claude_docs_dir}")
            
            # 扫描Claude文档
            scan_result = organizer.scan_documents(["Claude文档体系"])
            
            if scan_result['documents']:
                logger.info(f"🔍 发现 {len(scan_result['documents'])} 个Claude文档")
                
                # 分析前10个文档
                sample_docs = scan_result['documents'][:10]
                analysis_result = organizer.analyze_documents(sample_docs)
                
                # 生成详细报告
                report = {
                    "test_timestamp": datetime.now().isoformat(),
                    "test_target": "Claude文档体系",
                    "scan_statistics": scan_result['statistics'],
                    "analysis_summary": {
                        "total_analyzed": analysis_result['total_documents'],
                        "version_groups": len(analysis_result['version_groups']),
                        "duplicate_groups": len(analysis_result['duplicates']),
                        "recommendations": len(analysis_result['recommendations'])
                    },
                    "sample_recommendations": analysis_result['recommendations'][:5],
                    "sample_version_groups": dict(list(analysis_result['version_groups'].items())[:3])
                }
                
                # 保存测试报告
                report_file = project_root / "knowledge_management" / "logs" / f"document_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(report_file, 'w', encoding='utf-8') as f:
                    json.dump(report, f, indent=2, ensure_ascii=False)
                
                logger.info(f"📋 测试报告已保存: {report_file}")
                
                # 显示关键信息
                logger.info("📊 分析摘要:")
                logger.info(f"  - 版本组: {report['analysis_summary']['version_groups']}")
                logger.info(f"  - 重复组: {report['analysis_summary']['duplicate_groups']}")
                logger.info(f"  - 建议数: {report['analysis_summary']['recommendations']}")
                
                return True
            else:
                logger.warning("⚠️ Claude文档体系目录为空")
                return True
        else:
            logger.warning("⚠️ Claude文档体系目录不存在")
            return True
            
    except Exception as e:
        logger.error(f"❌ 真实文档分析测试失败: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def demonstrate_usage(logger):
    """演示使用方法"""
    logger.info("💡 文档版本管理系统使用方法:")
    
    usage_examples = [
        {
            "scenario": "快速扫描并分析文档",
            "code": """
from knowledge_management.tools.document_organizer import DocumentOrganizer

organizer = DocumentOrganizer()
result = organizer.quick_organize(auto_approve=False)
print(f"整理完成: {result['organized_directory']}")
"""
        },
        {
            "scenario": "仅分析不执行整理",
            "code": """
organizer = DocumentOrganizer()
scan_result = organizer.scan_documents()
analysis = organizer.analyze_documents(scan_result['documents'])

for rec in analysis['recommendations']:
    print(f"[{rec['priority']}] {rec['description']}")
"""
        },
        {
            "scenario": "命令行使用",
            "code": """
# 仅分析
python knowledge_management/tools/document_organizer.py --analyze-only

# 完整整理
python knowledge_management/tools/document_organizer.py --auto-approve

# 指定目录
python knowledge_management/tools/document_organizer.py --scan-dirs "docs" "Claude文档体系"
"""
        }
    ]
    
    for i, example in enumerate(usage_examples, 1):
        logger.info(f"\n{i}. {example['scenario']}:")
        for line in example['code'].strip().split('\n'):
            logger.info(f"   {line}")

def main():
    """主函数"""
    print("🧪 文档版本管理系统测试...")
    print("=" * 50)
    
    logger = setup_logging()
    
    # 定义测试函数列表
    tests = [
        ("文档版本管理器", test_document_version_manager),
        ("文档整理器", test_document_organizer),
        ("真实文档分析", test_real_documents)
    ]
    
    # 执行测试
    test_results = {}
    
    for test_name, test_func in tests:
        try:
            result = test_func(logger)
            test_results[test_name] = result
            status = "通过" if result else "失败"
            logger.info(f"{'✅' if result else '❌'} {test_name}: {status}\n")
        except Exception as e:
            test_results[test_name] = False
            logger.error(f"❌ {test_name}: 异常 - {e}\n")
    
    # 显示测试结果
    passed_tests = sum(1 for result in test_results.values() if result)
    total_tests = len(test_results)
    
    print("=" * 50)
    print(f"🧪 测试完成！通过率: {passed_tests}/{total_tests} ({passed_tests/total_tests*100:.1f}%)")
    
    if passed_tests == total_tests:
        print("🎉 所有测试通过，文档版本管理系统已就绪！")
        print("\n💡 系统功能:")
        print("1. 自动检测文档版本和重复内容")
        print("2. 智能分析文档有效性")
        print("3. 生成详细的整理建议")
        print("4. 自动化文档整理和归档")
        
        # 演示使用方法
        demonstrate_usage(logger)
        
    else:
        print("⚠️ 部分测试失败，请检查错误日志")
        failed_tests = [name for name, result in test_results.items() if not result]
        print(f"失败的测试: {', '.join(failed_tests)}")
    
    return passed_tests == total_tests

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)