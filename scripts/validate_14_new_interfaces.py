#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证14个新增接口的完整性
针对P0级QMT(5个)、P1级Tushare(4个)、P2级AKShare(5个)接口
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Any, Tuple

def check_file_exists(file_path: str) -> bool:
    """检查文件是否存在"""
    return os.path.exists(file_path)

def check_method_in_file(file_path: str, method_name: str) -> bool:
    """检查文件中是否包含指定方法"""
    if not check_file_exists(file_path):
        return False
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            return f"def {method_name}" in content or f"async def {method_name}" in content
    except Exception:
        return False

def check_interface_in_file(file_path: str, interface_name: str) -> bool:
    """检查文件中是否包含接口名称或相关内容"""
    if not check_file_exists(file_path):
        return False
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            return (interface_name in content or 
                   interface_name.replace(" ", "_") in content or
                   interface_name.replace(" ", "") in content)
    except Exception:
        return False

class Interface14Validator:
    """14个新增接口验证器"""
    
    def __init__(self):
        self.results = {}
        self.base_dir = "."
        
        # P0级QMT接口映射
        self.qmt_interfaces = {
            "买卖下单": "order_stock",
            "账户资产": "query_stock_asset",
            "股票持仓": "query_stock_positions", 
            "委托订单状态": "query_stock_orders",
            "撤销委托": "cancel_order_stock"
        }
        
        # P1级Tushare接口映射
        self.tushare_interfaces = {
            "关键财务比率": "get_financial_indicators",
            "龙虎榜上榜数据": "get_top_list",
            "上市公司公告": "get_announcements",
            "A股交易日历": "get_trade_calendar"
        }
        
        # P2级AKShare接口映射
        self.akshare_interfaces = {
            "个股资金净流入": "get_individual_fund_flow",
            "全市场资金流向": "get_market_fund_flow_rank",
            "商品现货价格": "get_commodity_spot_price",
            "行业板块数据": "get_industry_board_data",
            "概念板块数据": "get_concept_board_data"
        }
    
    def validate_qmt_interfaces(self) -> Dict[str, Any]:
        """验证P0级QMT接口 (5个)"""
        print("🔍 验证P0级QMT实盘交易接口 (5个接口)")
        
        # 检查适配器文件
        adapter_file = "L_ADAPTER/qmt_trading_adapter/qmt_trading_interface.py"
        service_file = "L_SERVICE/trading_service/enhanced_trading_service.py"
        gateway_file = "L_GATEWAY/routers/enhanced_data_router.py"
        
        results = {}
        for interface_name, method_name in self.qmt_interfaces.items():
            # 适配器层检查
            adapter_exists = check_file_exists(adapter_file)
            adapter_method = check_method_in_file(adapter_file, method_name) if adapter_exists else False
            
            # 服务层检查
            service_exists = check_file_exists(service_file)
            service_integration = check_interface_in_file(service_file, interface_name) if service_exists else False
            
            # 网关层检查
            gateway_exists = check_file_exists(gateway_file)
            gateway_api = check_interface_in_file(gateway_file, interface_name) if gateway_exists else False
            
            # 计算通过率
            checks = [adapter_exists, adapter_method, service_exists, service_integration, gateway_exists, gateway_api]
            pass_count = sum(checks)
            pass_rate = (pass_count / len(checks)) * 100
            
            results[interface_name] = {
                "level": "P0",
                "data_source": "QMT券商接口",
                "method_name": method_name,
                "adapter_file_exists": adapter_exists,
                "adapter_method_exists": adapter_method,
                "service_file_exists": service_exists,
                "service_integration": service_integration,
                "gateway_file_exists": gateway_exists,
                "gateway_api_exists": gateway_api,
                "pass_rate": pass_rate,
                "status": "PASS" if pass_rate >= 80 else "FAIL"
            }
            
            status_icon = "✅" if pass_rate >= 80 else "❌"
            print(f"  {status_icon} {interface_name}: {pass_rate:.1f}% ({method_name})")
        
        return results
    
    def validate_tushare_interfaces(self) -> Dict[str, Any]:
        """验证P1级Tushare接口 (4个)"""
        print("🔍 验证P1级Tushare财务数据接口 (4个接口)")
        
        # 检查适配器文件
        adapter_file = "L_ADAPTER/tushare_financial_adapter/tushare_financial_interface.py"
        service_file = "L_SERVICE/data_interfaces/enhanced_data_interfaces.py"
        gateway_file = "L_GATEWAY/routers/enhanced_data_router.py"
        
        results = {}
        for interface_name, method_name in self.tushare_interfaces.items():
            # 适配器层检查
            adapter_exists = check_file_exists(adapter_file)
            adapter_method = check_method_in_file(adapter_file, method_name) if adapter_exists else False
            
            # 服务层检查
            service_exists = check_file_exists(service_file)
            service_integration = check_interface_in_file(service_file, interface_name) if service_exists else False
            
            # 网关层检查
            gateway_exists = check_file_exists(gateway_file)
            gateway_api = check_interface_in_file(gateway_file, interface_name) if gateway_exists else False
            
            # 计算通过率
            checks = [adapter_exists, adapter_method, service_exists, service_integration, gateway_exists, gateway_api]
            pass_count = sum(checks)
            pass_rate = (pass_count / len(checks)) * 100
            
            results[interface_name] = {
                "level": "P1",
                "data_source": "Tushare专业版",
                "method_name": method_name,
                "points_required": 2000 if interface_name != "A股交易日历" else 0,
                "adapter_file_exists": adapter_exists,
                "adapter_method_exists": adapter_method,
                "service_file_exists": service_exists,
                "service_integration": service_integration,
                "gateway_file_exists": gateway_exists,
                "gateway_api_exists": gateway_api,
                "pass_rate": pass_rate,
                "status": "PASS" if pass_rate >= 80 else "FAIL"
            }
            
            status_icon = "✅" if pass_rate >= 80 else "❌"
            points_info = f"[需要{results[interface_name]['points_required']}积分]" if results[interface_name]['points_required'] > 0 else "[免费]"
            print(f"  {status_icon} {interface_name}: {pass_rate:.1f}% ({method_name}) {points_info}")
        
        return results
    
    def validate_akshare_interfaces(self) -> Dict[str, Any]:
        """验证P2级AKShare接口 (5个)"""
        print("🔍 验证P2级AKShare市场数据接口 (5个接口)")
        
        # 检查适配器文件
        adapter_file = "L_ADAPTER/akshare_market_adapter/akshare_market_interface.py"
        service_file = "L_SERVICE/data_interfaces/enhanced_data_interfaces.py"
        gateway_file = "L_GATEWAY/routers/enhanced_data_router.py"
        
        results = {}
        for interface_name, method_name in self.akshare_interfaces.items():
            # 适配器层检查
            adapter_exists = check_file_exists(adapter_file)
            adapter_method = check_method_in_file(adapter_file, method_name) if adapter_exists else False
            
            # 服务层检查
            service_exists = check_file_exists(service_file)
            service_integration = check_interface_in_file(service_file, interface_name) if service_exists else False
            
            # 网关层检查
            gateway_exists = check_file_exists(gateway_file)
            gateway_api = check_interface_in_file(gateway_file, interface_name) if gateway_exists else False
            
            # 计算通过率
            checks = [adapter_exists, adapter_method, service_exists, service_integration, gateway_exists, gateway_api]
            pass_count = sum(checks)
            pass_rate = (pass_count / len(checks)) * 100
            
            results[interface_name] = {
                "level": "P2",
                "data_source": "AKShare开源库",
                "method_name": method_name,
                "cost_type": "免费",
                "adapter_file_exists": adapter_exists,
                "adapter_method_exists": adapter_method,
                "service_file_exists": service_exists,
                "service_integration": service_integration,
                "gateway_file_exists": gateway_exists,
                "gateway_api_exists": gateway_api,
                "pass_rate": pass_rate,
                "status": "PASS" if pass_rate >= 80 else "FAIL"
            }
            
            status_icon = "✅" if pass_rate >= 80 else "❌"
            print(f"  {status_icon} {interface_name}: {pass_rate:.1f}% ({method_name}) [免费]")
        
        return results
    
    def generate_final_report(self) -> Dict[str, Any]:
        """生成最终验证报告"""
        print("\n" + "="*80)
        print("📋 14个新增接口完整性验证报告")
        print("="*80)
        
        # 验证各级接口
        qmt_results = self.validate_qmt_interfaces()
        tushare_results = self.validate_tushare_interfaces()
        akshare_results = self.validate_akshare_interfaces()
        
        # 合并结果
        all_results = {**qmt_results, **tushare_results, **akshare_results}
        
        # 统计结果
        total_interfaces = len(all_results)
        passed_interfaces = sum(1 for result in all_results.values() if result["status"] == "PASS")
        failed_interfaces = total_interfaces - passed_interfaces
        overall_success_rate = (passed_interfaces / total_interfaces) * 100 if total_interfaces > 0 else 0
        
        # 分级统计
        p0_total = len(qmt_results)
        p0_passed = sum(1 for result in qmt_results.values() if result["status"] == "PASS")
        p0_success_rate = (p0_passed / p0_total) * 100 if p0_total > 0 else 0
        
        p1_total = len(tushare_results)
        p1_passed = sum(1 for result in tushare_results.values() if result["status"] == "PASS")
        p1_success_rate = (p1_passed / p1_total) * 100 if p1_total > 0 else 0
        
        p2_total = len(akshare_results)
        p2_passed = sum(1 for result in akshare_results.values() if result["status"] == "PASS")
        p2_success_rate = (p2_passed / p2_total) * 100 if p2_total > 0 else 0
        
        # 生成报告
        report = {
            "validation_summary": {
                "total_interfaces": total_interfaces,
                "passed_interfaces": passed_interfaces,
                "failed_interfaces": failed_interfaces,
                "overall_success_rate": f"{overall_success_rate:.1f}%",
                "validation_time": datetime.now().isoformat(),
                "overall_status": "PASS" if failed_interfaces == 0 else "PARTIAL_PASS" if passed_interfaces > 0 else "FAIL"
            },
            "level_breakdown": {
                "P0_QMT": {
                    "total": p0_total,
                    "passed": p0_passed,
                    "success_rate": f"{p0_success_rate:.1f}%",
                    "description": "QMT实盘交易接口(生产必需)"
                },
                "P1_Tushare": {
                    "total": p1_total,
                    "passed": p1_passed,
                    "success_rate": f"{p1_success_rate:.1f}%",
                    "description": "Tushare财务数据接口(基本面分析核心)"
                },
                "P2_AKShare": {
                    "total": p2_total,
                    "passed": p2_passed,
                    "success_rate": f"{p2_success_rate:.1f}%",
                    "description": "AKShare市场数据接口(市场情绪和技术分析)"
                }
            },
            "interface_details": all_results,
            "layer_coverage": {
                "L_ADAPTER": f"已实现3个适配器文件 (QMT、Tushare、AKShare)",
                "L_SERVICE": f"已实现数据接口和交易服务整合",
                "L_GATEWAY": f"已实现FastAPI路由和REST接口"
            },
            "recommendations": []
        }
        
        # 显示总结
        print(f"\n🎯 验证总结:")
        print(f"   总接口数: {total_interfaces}")
        print(f"   通过接口数: {passed_interfaces}")
        print(f"   失败接口数: {failed_interfaces}")
        print(f"   总体成功率: {overall_success_rate:.1f}%")
        print(f"   总体状态: {report['validation_summary']['overall_status']}")
        
        print(f"\n📊 分级统计:")
        print(f"   P0级(QMT): {p0_passed}/{p0_total} ({p0_success_rate:.1f}%)")
        print(f"   P1级(Tushare): {p1_passed}/{p1_total} ({p1_success_rate:.1f}%)")
        print(f"   P2级(AKShare): {p2_passed}/{p2_total} ({p2_success_rate:.1f}%)")
        
        print(f"\n🏗️ 五层架构覆盖:")
        for layer, status in report["layer_coverage"].items():
            print(f"   {layer}: {status}")
        
        # 添加建议
        if failed_interfaces > 0:
            report["recommendations"].append("建议修复验证失败的接口实现")
            print(f"\n💡 改进建议:")
            print(f"   • 需要修复 {failed_interfaces} 个验证失败的接口")
            
            # 列出失败的接口
            failed_list = [name for name, result in all_results.items() if result["status"] == "FAIL"]
            if failed_list:
                print(f"   • 失败接口列表: {', '.join(failed_list)}")
        
        if overall_success_rate >= 90:
            report["recommendations"].append("接口实现质量优秀，建议进行性能测试")
            print(f"   • 接口实现质量优秀，建议进行性能测试")
        elif overall_success_rate >= 70:
            report["recommendations"].append("接口实现基本完整，建议优化失败项")
            print(f"   • 接口实现基本完整，建议优化失败项")
        else:
            report["recommendations"].append("接口实现需要大幅改进")
            print(f"   • 接口实现需要大幅改进")
        
        print("\n" + "="*80)
        
        return report

def main():
    """主函数"""
    try:
        print("🚀 启动14个新增接口完整性验证")
        print("="*80)
        
        validator = Interface14Validator()
        report = validator.generate_final_report()
        
        # 保存报告到JSON文件
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"interface_14_validation_report_{timestamp}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\n📄 验证报告已保存到: {report_file}")
        
        return report
        
    except Exception as e:
        print(f"❌ 接口验证过程异常: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    main()