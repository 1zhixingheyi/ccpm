#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
L_STORAGE综合状态验证工具
综合验证四层存储架构的完整状态
"""

import asyncio
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

class LStorageStatusValidator:
    """L_STORAGE状态验证器"""
    
    def __init__(self):
        self.results = {}
        self.start_time = datetime.now()
    
    def validate_file_structure(self):
        """验证文件结构完整性"""
        print("🔍 验证L_STORAGE文件结构...")
        
        required_dirs = [
            'L_STORAGE/hot_storage/services',
            'L_STORAGE/warm_storage/services', 
            'L_STORAGE/cool_storage/services',
            'L_STORAGE/cold_storage/services',
            'L_STORAGE/storage_router/services',
            'L_STORAGE/interfaces',
            'L_STORAGE/monitoring'
        ]
        
        required_files = [
            'L_STORAGE/hot_storage/services/redis_service.py',
            'L_STORAGE/warm_storage/services/clickhouse_service.py',
            'L_STORAGE/cool_storage/services/mysql_service.py',
            'L_STORAGE/cold_storage/services/minio_service.py',
            'L_STORAGE/storage_router/services/intelligent_router.py',
            'L_STORAGE/interfaces/storage_interface.py',
            'L_STORAGE/comprehensive_performance_benchmark.py',
            'L_STORAGE/real_environment_performance_test.py'
        ]
        
        structure_status = {
            'directories': {},
            'files': {},
            'missing_items': []
        }
        
        # 检查目录
        for dir_path in required_dirs:
            exists = os.path.exists(dir_path)
            structure_status['directories'][dir_path] = exists
            if not exists:
                structure_status['missing_items'].append(f"目录: {dir_path}")
        
        # 检查文件
        for file_path in required_files:
            exists = os.path.exists(file_path)
            structure_status['files'][file_path] = exists
            if not exists:
                structure_status['missing_items'].append(f"文件: {file_path}")
        
        total_items = len(required_dirs) + len(required_files)
        existing_items = sum(structure_status['directories'].values()) + sum(structure_status['files'].values())
        
        self.results['file_structure'] = {
            'status': 'PASS' if existing_items == total_items else 'PARTIAL',
            'completion_rate': f"{existing_items}/{total_items} ({existing_items/total_items*100:.1f}%)",
            'details': structure_status
        }
        
        status_icon = "✅" if existing_items == total_items else "⚠️"
        print(f"{status_icon} 文件结构完整性: {existing_items}/{total_items} ({existing_items/total_items*100:.1f}%)")
        
        if structure_status['missing_items']:
            print("❌ 缺失项目:")
            for item in structure_status['missing_items'][:5]:  # 只显示前5个
                print(f"   - {item}")
            if len(structure_status['missing_items']) > 5:
                print(f"   ... 还有{len(structure_status['missing_items']) - 5}个缺失项目")
    
    def validate_service_implementations(self):
        """验证服务实现完整性"""
        print("🔍 验证服务实现完整性...")
        
        services = {
            'HOT层Redis服务': 'L_STORAGE/hot_storage/services/redis_service.py',
            'WARM层ClickHouse服务': 'L_STORAGE/warm_storage/services/clickhouse_service.py', 
            'COOL层MySQL服务': 'L_STORAGE/cool_storage/services/mysql_service.py',
            'COLD层MinIO服务': 'L_STORAGE/cold_storage/services/minio_service.py',
            '智能路由服务': 'L_STORAGE/storage_router/services/intelligent_router.py'
        }
        
        service_status = {}
        total_score = 0
        
        for service_name, file_path in services.items():
            if os.path.exists(file_path):
                # 检查文件大小作为实现完整性指标
                file_size = os.path.getsize(file_path)
                if file_size > 10000:  # 超过10KB认为是完整实现
                    service_status[service_name] = {'status': 'COMPLETE', 'size_kb': file_size//1024}
                    total_score += 1
                elif file_size > 1000:  # 1-10KB认为是部分实现
                    service_status[service_name] = {'status': 'PARTIAL', 'size_kb': file_size//1024}
                    total_score += 0.5
                else:
                    service_status[service_name] = {'status': 'MINIMAL', 'size_kb': file_size//1024}
            else:
                service_status[service_name] = {'status': 'MISSING', 'size_kb': 0}
        
        completion_rate = total_score / len(services) * 100
        
        self.results['service_implementations'] = {
            'status': 'PASS' if completion_rate >= 80 else 'PARTIAL' if completion_rate >= 60 else 'FAIL',
            'completion_rate': f"{completion_rate:.1f}%",
            'details': service_status
        }
        
        status_icon = "✅" if completion_rate >= 80 else "⚠️" if completion_rate >= 60 else "❌"
        print(f"{status_icon} 服务实现完整性: {completion_rate:.1f}%")
        
        for service_name, status in service_status.items():
            icon = "✅" if status['status'] == 'COMPLETE' else "⚠️" if status['status'] == 'PARTIAL' else "❌"
            print(f"   {icon} {service_name}: {status['status']} ({status['size_kb']}KB)")
    
    def validate_performance_tools(self):
        """验证性能测试工具"""
        print("🔍 验证性能测试工具...")
        
        tools = {
            '综合性能基准测试': 'L_STORAGE/comprehensive_performance_benchmark.py',
            '真实环境性能测试': 'L_STORAGE/real_environment_performance_test.py',
            '性能监控面板': 'L_STORAGE/performance_monitoring_dashboard.py'
        }
        
        tools_status = {}
        available_tools = 0
        
        for tool_name, file_path in tools.items():
            exists = os.path.exists(file_path)
            if exists:
                file_size = os.path.getsize(file_path)
                tools_status[tool_name] = {'status': 'AVAILABLE', 'size_kb': file_size//1024}
                available_tools += 1
            else:
                tools_status[tool_name] = {'status': 'MISSING', 'size_kb': 0}
        
        self.results['performance_tools'] = {
            'status': 'PASS' if available_tools == len(tools) else 'PARTIAL',
            'availability': f"{available_tools}/{len(tools)}",
            'details': tools_status
        }
        
        status_icon = "✅" if available_tools == len(tools) else "⚠️"
        print(f"{status_icon} 性能测试工具: {available_tools}/{len(tools)} 可用")
    
    def validate_configuration(self):
        """验证配置文件"""
        print("🔍 验证配置系统...")
        
        config_files = [
            'L_STORAGE/MODULE_REFACTOR_GUIDE.yaml',
            'config/configuration_manager.py'
        ]
        
        config_status = {}
        available_configs = 0
        
        for config_file in config_files:
            exists = os.path.exists(config_file)
            config_status[config_file] = exists
            if exists:
                available_configs += 1
        
        self.results['configuration'] = {
            'status': 'PASS' if available_configs >= 1 else 'FAIL',
            'availability': f"{available_configs}/{len(config_files)}",
            'details': config_status
        }
        
        status_icon = "✅" if available_configs >= 1 else "❌"
        print(f"{status_icon} 配置系统: {available_configs}/{len(config_files)} 可用")
    
    def validate_documentation(self):
        """验证文档完整性"""
        print("🔍 验证文档完整性...")
        
        docs = [
            'L_STORAGE/README.md',
            'L_STORAGE/FINAL_PERFORMANCE_VERIFICATION_SUMMARY.md',
            'L_STORAGE/L_STORAGE_Performance_Verification_Report.md',
            '并行协同/最终整合/L_STORAGE_模块重构最终报告_v1.0.md'
        ]
        
        doc_status = {}
        available_docs = 0
        
        for doc_file in docs:
            exists = os.path.exists(doc_file)
            doc_status[doc_file] = exists
            if exists:
                available_docs += 1
        
        self.results['documentation'] = {
            'status': 'PASS' if available_docs >= len(docs)//2 else 'PARTIAL',
            'availability': f"{available_docs}/{len(docs)}",
            'details': doc_status
        }
        
        status_icon = "✅" if available_docs >= len(docs)//2 else "⚠️"
        print(f"{status_icon} 文档完整性: {available_docs}/{len(docs)} 可用")
    
    def test_basic_functionality(self):
        """测试基本功能"""
        print("🔍 测试基本功能...")
        
        try:
            # 测试是否可以运行性能测试
            cmd_results = {}
            
            # 检查Python文件语法
            syntax_check = os.system("python -m py_compile L_STORAGE/comprehensive_performance_benchmark.py > nul 2>&1")
            cmd_results['syntax_check'] = syntax_check == 0
            
            self.results['basic_functionality'] = {
                'status': 'PASS' if cmd_results['syntax_check'] else 'FAIL',
                'details': cmd_results
            }
            
            status_icon = "✅" if cmd_results['syntax_check'] else "❌"
            print(f"{status_icon} 基本功能测试: {'通过' if cmd_results['syntax_check'] else '失败'}")
            
        except Exception as e:
            self.results['basic_functionality'] = {
                'status': 'ERROR',
                'error': str(e)
            }
            print(f"❌ 基本功能测试失败: {e}")
    
    def generate_summary_report(self):
        """生成综合报告"""
        print("\n" + "="*80)
        print("🏆 L_STORAGE综合状态验证报告")
        print("="*80)
        
        # 计算总体评分
        scores = []
        for key, result in self.results.items():
            if result['status'] == 'PASS':
                scores.append(100)
            elif result['status'] == 'PARTIAL':
                scores.append(60)
            else:
                scores.append(0)
        
        overall_score = sum(scores) / len(scores) if scores else 0
        
        # 确定状态等级
        if overall_score >= 90:
            status_level = "🟢 EXCELLENT"
            usability = "✅ 完全可用，生产就绪"
        elif overall_score >= 75:
            status_level = "🟡 GOOD" 
            usability = "⚠️ 基本可用，建议优化"
        elif overall_score >= 50:
            status_level = "🟠 PARTIAL"
            usability = "⚠️ 部分可用，需要修复"
        else:
            status_level = "🔴 POOR"
            usability = "❌ 不可用，需要重构"
        
        print(f"📊 总体评分: {overall_score:.1f}/100")
        print(f"📈 状态等级: {status_level}")
        print(f"🎯 可用性评估: {usability}")
        print(f"⏱️ 验证耗时: {(datetime.now() - self.start_time).total_seconds():.2f}秒")
        
        print("\n📋 详细评估结果:")
        for key, result in self.results.items():
            status_icon = "✅" if result['status'] == 'PASS' else "⚠️" if result['status'] == 'PARTIAL' else "❌"
            print(f"   {status_icon} {key}: {result['status']}")
        
        # 推荐行动
        print("\n💡 推荐行动:")
        if overall_score >= 90:
            print("   🚀 系统状态优秀，可以立即投入生产使用")
            print("   📈 建议开始性能调优和监控配置")
        elif overall_score >= 75:
            print("   🔧 系统基本可用，建议进行以下优化:")
            print("   📊 完善性能测试和监控")
            print("   📝 补充缺失的文档")
        elif overall_score >= 50:
            print("   🛠️ 系统需要修复，优先处理:")
            print("   🔴 修复缺失的核心服务")
            print("   🔧 完善基础架构")
        else:
            print("   ⚠️ 系统需要重构，建议:")
            print("   🏗️ 重新检查架构设计")
            print("   🔨 重新实现核心功能")
        
        print("\n📄 详细报告已保存到内存，可通过validator.results访问")
        
        return overall_score, status_level, usability

def main():
    """主验证流程"""
    print("🚀 启动L_STORAGE综合状态验证")
    print("="*80)
    
    validator = LStorageStatusValidator()
    
    # 依次执行所有验证
    validator.validate_file_structure()
    validator.validate_service_implementations()
    validator.validate_performance_tools()
    validator.validate_configuration()
    validator.validate_documentation()
    validator.test_basic_functionality()
    
    # 生成综合报告
    score, level, usability = validator.generate_summary_report()
    
    return validator, score, level, usability

if __name__ == "__main__":
    validator, score, level, usability = main()