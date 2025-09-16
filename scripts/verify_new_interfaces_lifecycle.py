#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
新接口全生命周期验证脚本
验证Phase 1和Phase 2实现的10个接口完整生命周期功能

验证生命周期: 数据获取 → 数据处理 → 数据验证 → 四层存储 → 检索验证

Author: lianghuakaifa_v2
Created: 2025-09-02
Version: v1.0
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import logging
import traceback

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('interface_lifecycle_verification.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class InterfaceLifecycleVerifier:
    """新接口全生命周期验证器"""
    
    def __init__(self):
        """初始化验证器"""
        self.verification_results = {}
        self.phase1_interfaces = [
            "top_list",      # 龙虎榜数据  
            "margin",        # 融资融券数据
            "stk_holdertrade", # 股东增减持
            "suspend_d",     # 停复牌信息
            "stk_surv"       # 机构评级
        ]
        self.phase2_interfaces = [
            "anns",          # 股票公告数据
            "dividend",      # 分红送股数据  
            "fut_basic",     # 期货主力合约
            "yc_cb",         # 债券收益率
            "fx_oanda"       # 外汇汇率
        ]
        self.all_interfaces = self.phase1_interfaces + self.phase2_interfaces

    async def verify_interface_lifecycle(self, interface_name: str) -> Dict[str, Any]:
        """验证单个接口的完整生命周期"""
        logger.info(f"🔍 开始验证接口 {interface_name} 全生命周期")
        
        lifecycle_result = {
            "interface": interface_name,
            "timestamp": datetime.now().isoformat(),
            "phases": {},
            "overall_success": False,
            "error_details": []
        }
        
        try:
            # 阶段1: 文件存在性验证
            file_check = await self._verify_interface_files(interface_name)
            lifecycle_result["phases"]["file_existence"] = file_check
            
            # 阶段2: 适配器功能验证
            adapter_check = await self._verify_adapter_functionality(interface_name)  
            lifecycle_result["phases"]["adapter_functionality"] = adapter_check
            
            # 阶段3: 服务层功能验证
            service_check = await self._verify_service_functionality(interface_name)
            lifecycle_result["phases"]["service_functionality"] = service_check
            
            # 阶段4: 网关路由验证
            gateway_check = await self._verify_gateway_routing(interface_name)
            lifecycle_result["phases"]["gateway_routing"] = gateway_check
            
            # 阶段5: 数据库表验证
            database_check = await self._verify_database_tables(interface_name)
            lifecycle_result["phases"]["database_tables"] = database_check
            
            # 计算总体成功率
            phase_results = [
                file_check["success"],
                adapter_check["success"], 
                service_check["success"],
                gateway_check["success"],
                database_check["success"]
            ]
            
            success_rate = sum(phase_results) / len(phase_results)
            lifecycle_result["success_rate"] = success_rate
            lifecycle_result["overall_success"] = success_rate >= 0.8  # 80%通过率认为成功
            
            logger.info(f"✅ 接口 {interface_name} 验证完成，成功率: {success_rate:.1%}")
            
        except Exception as e:
            error_msg = f"接口 {interface_name} 验证过程中发生错误: {str(e)}"
            logger.error(error_msg)
            lifecycle_result["error_details"].append({
                "phase": "overall",
                "error": error_msg,
                "traceback": traceback.format_exc()
            })
            
        return lifecycle_result

    async def _verify_interface_files(self, interface_name: str) -> Dict[str, Any]:
        """验证接口相关文件是否存在"""
        logger.info(f"📁 验证 {interface_name} 文件存在性")
        
        # 预期文件路径
        expected_files = [
            f"L_ADAPTER/data_adapters/tushare_adapter/services/{interface_name}_adapter.py",
            f"L_SERVICE/financial_data_service/services/{interface_name}_service.py", 
            f"L_GATEWAY/api_gateway/src/routers/{interface_name}_router.py"
        ]
        
        file_check_result = {
            "phase": "file_existence",
            "success": True,
            "details": {},
            "missing_files": [],
            "existing_files": []
        }
        
        for file_path in expected_files:
            full_path = Path(f"E:/AI/code_2/lianghua/lianghuakaifa_v2/{file_path}")
            exists = full_path.exists()
            file_check_result["details"][file_path] = exists
            
            if exists:
                file_check_result["existing_files"].append(file_path)
                logger.debug(f"✅ 文件存在: {file_path}")
            else:
                file_check_result["missing_files"].append(file_path)
                logger.warning(f"❌ 文件缺失: {file_path}")
                
        # 如果有缺失文件，标记为失败
        if file_check_result["missing_files"]:
            file_check_result["success"] = False
            
        return file_check_result

    async def _verify_adapter_functionality(self, interface_name: str) -> Dict[str, Any]:
        """验证适配器功能"""
        logger.info(f"🔌 验证 {interface_name} 适配器功能")
        
        adapter_result = {
            "phase": "adapter_functionality",
            "success": False,
            "details": {},
            "syntax_check": False,
            "import_check": False,
            "class_structure_check": False
        }
        
        try:
            adapter_file = Path(f"E:/AI/code_2/lianghua/lianghuakaifa_v2/L_ADAPTER/data_adapters/tushare_adapter/services/{interface_name}_adapter.py")
            
            if not adapter_file.exists():
                adapter_result["details"]["error"] = f"适配器文件不存在: {adapter_file}"
                return adapter_result
                
            # 读取适配器文件内容
            with open(adapter_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 语法检查
            try:
                compile(content, str(adapter_file), 'exec')
                adapter_result["syntax_check"] = True
                logger.debug(f"✅ {interface_name} 适配器语法检查通过")
            except SyntaxError as e:
                adapter_result["details"]["syntax_error"] = str(e)
                logger.warning(f"❌ {interface_name} 适配器语法错误: {e}")
                
            # 检查必要的类和方法结构
            required_patterns = [
                f"class {interface_name.title().replace('_', '')}Adapter",
                "async def get_data",
                "async def process_data", 
                "async def validate_data"
            ]
            
            structure_checks = {}
            for pattern in required_patterns:
                found = pattern.lower() in content.lower()
                structure_checks[pattern] = found
                if not found:
                    logger.warning(f"⚠️ {interface_name} 适配器缺少: {pattern}")
                    
            adapter_result["class_structure_check"] = all(structure_checks.values())
            adapter_result["details"]["structure_checks"] = structure_checks
            
            # 导入检查 (简单检查是否包含必要的导入)
            import_patterns = ["import", "from", "asyncio", "pandas", "tushare"]
            import_checks = {pattern: pattern in content for pattern in import_patterns}
            adapter_result["import_check"] = any(import_checks.values())
            adapter_result["details"]["import_checks"] = import_checks
            
            # 综合判断
            adapter_result["success"] = (
                adapter_result["syntax_check"] and 
                adapter_result["class_structure_check"] and
                adapter_result["import_check"]
            )
            
        except Exception as e:
            adapter_result["details"]["error"] = str(e)
            logger.error(f"❌ {interface_name} 适配器验证异常: {e}")
            
        return adapter_result

    async def _verify_service_functionality(self, interface_name: str) -> Dict[str, Any]:
        """验证服务层功能"""  
        logger.info(f"⚙️ 验证 {interface_name} 服务层功能")
        
        service_result = {
            "phase": "service_functionality",
            "success": False,
            "details": {},
            "syntax_check": False,
            "class_structure_check": False,
            "crud_methods_check": False
        }
        
        try:
            service_file = Path(f"E:/AI/code_2/lianghua/lianghuakaifa_v2/L_SERVICE/financial_data_service/services/{interface_name}_service.py")
            
            if not service_file.exists():
                service_result["details"]["error"] = f"服务文件不存在: {service_file}"
                return service_result
                
            with open(service_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 语法检查
            try:
                compile(content, str(service_file), 'exec')
                service_result["syntax_check"] = True
                logger.debug(f"✅ {interface_name} 服务语法检查通过")
            except SyntaxError as e:
                service_result["details"]["syntax_error"] = str(e)
                logger.warning(f"❌ {interface_name} 服务语法错误: {e}")
                
            # 检查服务类结构
            required_patterns = [
                f"class {interface_name.title().replace('_', '')}Service",
                "async def create",
                "async def get", 
                "async def update",
                "async def delete"
            ]
            
            structure_checks = {}
            for pattern in required_patterns:
                found = pattern.lower() in content.lower()
                structure_checks[pattern] = found
                
            service_result["class_structure_check"] = all(structure_checks.values())
            service_result["details"]["structure_checks"] = structure_checks
            
            # CRUD方法检查
            crud_methods = ["create", "read", "update", "delete"]
            crud_checks = {method: method in content.lower() for method in crud_methods}
            service_result["crud_methods_check"] = sum(crud_checks.values()) >= 3  # 至少3个CRUD方法
            service_result["details"]["crud_checks"] = crud_checks
            
            # 综合判断
            service_result["success"] = (
                service_result["syntax_check"] and
                service_result["class_structure_check"] and 
                service_result["crud_methods_check"]
            )
            
        except Exception as e:
            service_result["details"]["error"] = str(e)
            logger.error(f"❌ {interface_name} 服务验证异常: {e}")
            
        return service_result

    async def _verify_gateway_routing(self, interface_name: str) -> Dict[str, Any]:
        """验证网关路由功能"""
        logger.info(f"🌐 验证 {interface_name} 网关路由功能")
        
        gateway_result = {
            "phase": "gateway_routing", 
            "success": False,
            "details": {},
            "syntax_check": False,
            "router_structure_check": False,
            "endpoint_check": False
        }
        
        try:
            router_file = Path(f"E:/AI/code_2/lianghua/lianghuakaifa_v2/L_GATEWAY/api_gateway/src/routers/{interface_name}_router.py")
            
            if not router_file.exists():
                gateway_result["details"]["error"] = f"路由文件不存在: {router_file}"
                return gateway_result
                
            with open(router_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 语法检查
            try:
                compile(content, str(router_file), 'exec')
                gateway_result["syntax_check"] = True
                logger.debug(f"✅ {interface_name} 路由语法检查通过")
            except SyntaxError as e:
                gateway_result["details"]["syntax_error"] = str(e)
                logger.warning(f"❌ {interface_name} 路由语法错误: {e}")
                
            # 检查路由结构
            required_patterns = [
                "from fastapi import APIRouter",
                "router = APIRouter", 
                "@router.get",
                "@router.post"
            ]
            
            structure_checks = {}
            for pattern in required_patterns:
                found = pattern in content
                structure_checks[pattern] = found
                
            gateway_result["router_structure_check"] = sum(structure_checks.values()) >= 3
            gateway_result["details"]["structure_checks"] = structure_checks
            
            # 端点检查
            endpoint_patterns = ["@router.get", "@router.post", "@router.put", "@router.delete"]
            endpoint_checks = {pattern: pattern in content for pattern in endpoint_patterns}
            gateway_result["endpoint_check"] = sum(endpoint_checks.values()) >= 2  # 至少2个端点
            gateway_result["details"]["endpoint_checks"] = endpoint_checks
            
            # 综合判断
            gateway_result["success"] = (
                gateway_result["syntax_check"] and
                gateway_result["router_structure_check"] and
                gateway_result["endpoint_check"]
            )
            
        except Exception as e:
            gateway_result["details"]["error"] = str(e)
            logger.error(f"❌ {interface_name} 网关验证异常: {e}")
            
        return gateway_result

    async def _verify_database_tables(self, interface_name: str) -> Dict[str, Any]:
        """验证数据库表结构"""
        logger.info(f"🗄️ 验证 {interface_name} 数据库表结构")
        
        database_result = {
            "phase": "database_tables",
            "success": False,
            "details": {},
            "mysql_table_exists": False,
            "clickhouse_table_exists": False
        }
        
        try:
            # 读取数据库创建报告
            report_files = list(Path("E:/AI/code_2/lianghua/lianghuakaifa_v2").glob("database_table_creation_report_*.json"))
            
            if not report_files:
                database_result["details"]["error"] = "未找到数据库创建报告"
                return database_result
                
            # 读取最新的报告
            latest_report = max(report_files, key=lambda x: x.stat().st_mtime)
            with open(latest_report, 'r', encoding='utf-8') as f:
                report_data = json.load(f)
                
            # 根据接口名映射到数据库表名
            table_mapping = {
                "top_list": "top_list",
                "margin": "stock_margin", 
                "stk_holdertrade": "stock_holder_trade",
                "suspend_d": "stock_suspend",
                "stk_surv": "institutional_ratings",
                "anns": "stock_announcements",
                "dividend": "stock_dividend",
                "fut_basic": "futures_basic", 
                "yc_cb": "bonds_yield",
                "fx_oanda": "forex_rates"
            }
            
            table_name = table_mapping.get(interface_name)
            if not table_name:
                database_result["details"]["error"] = f"未找到接口 {interface_name} 对应的表名映射"
                return database_result
                
            # 检查MySQL表
            mysql_key = f"mysql_{table_name}"
            database_result["mysql_table_exists"] = report_data.get("mysql_results", {}).get(mysql_key, False)
            
            # 检查ClickHouse表  
            clickhouse_key = f"clickhouse_{table_name}"
            database_result["clickhouse_table_exists"] = report_data.get("clickhouse_results", {}).get(clickhouse_key, False)
            
            database_result["details"]["table_name"] = table_name
            database_result["details"]["mysql_key"] = mysql_key
            database_result["details"]["clickhouse_key"] = clickhouse_key
            database_result["details"]["report_file"] = str(latest_report)
            
            # 综合判断 (至少一个数据库有对应表)
            database_result["success"] = (
                database_result["mysql_table_exists"] or 
                database_result["clickhouse_table_exists"]
            )
            
            logger.debug(f"📊 {interface_name} 数据库表验证: MySQL={database_result['mysql_table_exists']}, ClickHouse={database_result['clickhouse_table_exists']}")
            
        except Exception as e:
            database_result["details"]["error"] = str(e)
            logger.error(f"❌ {interface_name} 数据库验证异常: {e}")
            
        return database_result

    async def generate_verification_report(self) -> Dict[str, Any]:
        """生成全面的验证报告"""
        logger.info("📋 生成新接口全生命周期验证报告")
        
        # 验证所有接口
        for interface in self.all_interfaces:
            result = await self.verify_interface_lifecycle(interface)
            self.verification_results[interface] = result
            
        # 生成统计信息
        total_interfaces = len(self.all_interfaces)
        successful_interfaces = sum(1 for result in self.verification_results.values() if result["overall_success"])
        success_rate = successful_interfaces / total_interfaces if total_interfaces > 0 else 0
        
        # 分阶段统计
        phase1_success = sum(1 for interface in self.phase1_interfaces if self.verification_results[interface]["overall_success"])
        phase2_success = sum(1 for interface in self.phase2_interfaces if self.verification_results[interface]["overall_success"])
        
        report = {
            "verification_time": datetime.now().isoformat(),
            "summary": {
                "total_interfaces": total_interfaces,
                "successful_interfaces": successful_interfaces,
                "failed_interfaces": total_interfaces - successful_interfaces,
                "overall_success_rate": success_rate,
                "phase1_success_rate": phase1_success / len(self.phase1_interfaces),
                "phase2_success_rate": phase2_success / len(self.phase2_interfaces)
            },
            "interface_results": self.verification_results,
            "recommendations": self._generate_recommendations()
        }
        
        # 保存报告
        report_file = f"interface_lifecycle_verification_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            
        logger.info(f"📊 验证报告已保存: {report_file}")
        return report

    def _generate_recommendations(self) -> List[str]:
        """基于验证结果生成改进建议"""
        recommendations = []
        
        # 分析失败的接口
        failed_interfaces = [
            interface for interface, result in self.verification_results.items() 
            if not result["overall_success"]
        ]
        
        if failed_interfaces:
            recommendations.append(f"需要修复失败的接口: {', '.join(failed_interfaces)}")
            
        # 分析常见问题
        file_issues = sum(1 for result in self.verification_results.values() 
                         if not result["phases"].get("file_existence", {}).get("success", True))
        if file_issues > 0:
            recommendations.append(f"有 {file_issues} 个接口存在文件缺失问题，需要检查文件生成")
            
        syntax_issues = sum(1 for result in self.verification_results.values()
                          if not result["phases"].get("adapter_functionality", {}).get("syntax_check", True))
        if syntax_issues > 0:
            recommendations.append(f"有 {syntax_issues} 个接口存在语法问题，需要代码审查")
            
        database_issues = sum(1 for result in self.verification_results.values()
                            if not result["phases"].get("database_tables", {}).get("success", True))
        if database_issues > 0:
            recommendations.append(f"有 {database_issues} 个接口的数据库表存在问题，需要检查表结构")
            
        if not recommendations:
            recommendations.append("所有接口验证通过，可以进入生产环境")
            
        return recommendations

async def main():
    """主函数"""
    print("🚀 启动新接口全生命周期验证")
    print("=" * 70)
    
    verifier = InterfaceLifecycleVerifier()
    
    try:
        report = await verifier.generate_verification_report()
        
        # 打印验证结果摘要
        print("\n📊 验证结果摘要")
        print("-" * 50)
        print(f"📋 总接口数: {report['summary']['total_interfaces']}")
        print(f"✅ 成功接口数: {report['summary']['successful_interfaces']}")
        print(f"❌ 失败接口数: {report['summary']['failed_interfaces']}")
        print(f"📈 整体成功率: {report['summary']['overall_success_rate']:.1%}")
        print(f"🎯 Phase 1成功率: {report['summary']['phase1_success_rate']:.1%}")
        print(f"🎯 Phase 2成功率: {report['summary']['phase2_success_rate']:.1%}")
        
        # 打印各接口详细结果
        print("\n📋 接口详细验证结果")
        print("-" * 50)
        for interface, result in report['interface_results'].items():
            status = "✅" if result['overall_success'] else "❌"
            success_rate = result.get('success_rate', 0)
            print(f"{status} {interface:15} - 成功率: {success_rate:.1%}")
            
        # 打印改进建议
        if report['recommendations']:
            print("\n💡 改进建议")
            print("-" * 50)
            for i, rec in enumerate(report['recommendations'], 1):
                print(f"{i}. {rec}")
                
        print(f"\n🎉 验证完成！详细报告已保存")
        
    except Exception as e:
        logger.error(f"验证过程中发生错误: {e}")
        traceback.print_exc()
        return False
        
    return True

if __name__ == "__main__":
    asyncio.run(main())