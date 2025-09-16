#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
接口配置完整性验证脚本
确保所有数据接口都具备正确的配置和方法名映射

Author: 量化架构师
Date: 2025-09-02
Purpose: 验证hybrid_interface_config表的配置完整性，确保统一下载器可以正常工作
"""

import pymysql
import json
import logging
from typing import Dict, List, Tuple
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MySQL连接配置
MYSQL_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '860721',
    'database': 'lianghua_mysql',
    'charset': 'utf8mb4'
}

class InterfaceConfigValidator:
    """接口配置验证器"""
    
    def __init__(self):
        self.connection = None
        self.validation_results = {
            'total_interfaces': 0,
            'valid_interfaces': 0,
            'missing_method_config': [],
            'tushare_issues': [],
            'akshare_issues': [],
            'qmt_issues': [],
            'config_recommendations': []
        }
    
    def connect_database(self):
        """连接数据库"""
        try:
            self.connection = pymysql.connect(**MYSQL_CONFIG)
            logger.info("✅ 数据库连接成功")
            return True
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            return False
    
    def validate_tushare_interfaces(self) -> List[Dict]:
        """验证Tushare接口配置"""
        cursor = self.connection.cursor()
        
        try:
            cursor.execute("""
                SELECT interface_name, config_json 
                FROM hybrid_interface_config 
                WHERE data_source = 'Tushare' AND is_active = TRUE
                ORDER BY interface_name
            """)
            
            results = []
            for interface_name, config_json in cursor.fetchall():
                config = json.loads(config_json) if config_json else {}
                
                # 检查方法名配置
                method_fields = ['ts_api_method', 'tushare_function', 'api_function']
                has_method = any(field in config and config[field] for field in method_fields)
                
                result = {
                    'interface': interface_name,
                    'config': config,
                    'has_method_config': has_method,
                    'method_fields': {field: config.get(field) for field in method_fields},
                    'status': 'valid' if has_method else 'missing_method'
                }
                
                if not has_method:
                    self.validation_results['tushare_issues'].append(interface_name)
                    self.validation_results['missing_method_config'].append(f"Tushare.{interface_name}")
                
                results.append(result)
            
            return results
            
        finally:
            cursor.close()
    
    def validate_akshare_interfaces(self) -> List[Dict]:
        """验证AKShare接口配置"""
        cursor = self.connection.cursor()
        
        try:
            cursor.execute("""
                SELECT interface_name, config_json 
                FROM hybrid_interface_config 
                WHERE data_source = 'AKShare' AND is_active = TRUE
                ORDER BY interface_name
            """)
            
            results = []
            for interface_name, config_json in cursor.fetchall():
                config = json.loads(config_json) if config_json else {}
                
                # 检查方法名配置
                method_fields = ['ak_method', 'akshare_function', 'akshare_func']
                has_method = any(field in config and config[field] for field in method_fields)
                
                result = {
                    'interface': interface_name,
                    'config': config,
                    'has_method_config': has_method,
                    'method_fields': {field: config.get(field) for field in method_fields},
                    'status': 'valid' if has_method else 'missing_method'
                }
                
                if not has_method:
                    self.validation_results['akshare_issues'].append(interface_name)
                    self.validation_results['missing_method_config'].append(f"AKShare.{interface_name}")
                
                results.append(result)
            
            return results
            
        finally:
            cursor.close()
    
    def validate_qmt_interfaces(self) -> List[Dict]:
        """验证QMT接口配置"""
        cursor = self.connection.cursor()
        
        try:
            cursor.execute("""
                SELECT interface_name, config_json 
                FROM hybrid_interface_config 
                WHERE data_source = 'QMT' AND is_active = TRUE
                ORDER BY interface_name
            """)
            
            results = []
            for interface_name, config_json in cursor.fetchall():
                config = json.loads(config_json) if config_json else {}
                
                # QMT接口检查方法名配置
                method_fields = ['qmt_method', 'qmt_function']
                has_method = any(field in config and config[field] for field in method_fields)
                
                result = {
                    'interface': interface_name,
                    'config': config,
                    'has_method_config': has_method,
                    'method_fields': {field: config.get(field) for field in method_fields},
                    'status': 'simulated' if not has_method else 'valid'  # QMT允许模拟模式
                }
                
                if not has_method:
                    self.validation_results['qmt_issues'].append(interface_name)
                
                results.append(result)
            
            return results
            
        finally:
            cursor.close()
    
    def generate_configuration_recommendations(self, tushare_results: List[Dict], akshare_results: List[Dict]) -> List[str]:
        """生成配置优化建议"""
        recommendations = []
        
        # Tushare配置建议
        tushare_missing = [r for r in tushare_results if r['status'] == 'missing_method']
        if tushare_missing:
            recommendations.append("🔧 Tushare接口配置优化建议:")
            for result in tushare_missing:
                interface = result['interface']
                # 推荐使用接口名作为方法名
                recommendations.append(f"   - {interface}: 建议添加 'ts_api_method': '{interface}'")
        
        # AKShare配置建议
        akshare_missing = [r for r in akshare_results if r['status'] == 'missing_method']
        if akshare_missing:
            recommendations.append("🔧 AKShare接口配置优化建议:")
            for result in akshare_missing:
                interface = result['interface']
                recommendations.append(f"   - {interface}: 建议添加 'ak_method': '{interface}'")
        
        # 统一配置标准建议
        recommendations.append("\n📋 配置标准化建议:")
        recommendations.append("   1. 统一使用 'ts_api_method' 作为Tushare方法名字段")
        recommendations.append("   2. 统一使用 'ak_method' 作为AKShare方法名字段")  
        recommendations.append("   3. 统一使用 'qmt_method' 作为QMT方法名字段")
        recommendations.append("   4. 保留现有兼容字段，确保向后兼容")
        recommendations.append("   5. 建立配置验证CI/CD流程，确保新增接口符合标准")
        
        return recommendations
    
    def print_validation_report(self, tushare_results: List[Dict], akshare_results: List[Dict], qmt_results: List[Dict]):
        """打印验证报告"""
        print("🔍 接口配置完整性验证报告")
        print("=" * 80)
        
        # 统计信息
        total = len(tushare_results) + len(akshare_results) + len(qmt_results)
        valid_tushare = len([r for r in tushare_results if r['status'] == 'valid'])
        valid_akshare = len([r for r in akshare_results if r['status'] == 'valid'])
        valid_qmt = len([r for r in qmt_results if r['status'] in ['valid', 'simulated']])
        valid_total = valid_tushare + valid_akshare + valid_qmt
        
        print(f"\n📊 总体统计:")
        print(f"   总接口数: {total}")
        print(f"   有效配置: {valid_total}")
        print(f"   配置完整率: {(valid_total/total*100):.1f}%")
        print(f"   缺少方法配置: {len(self.validation_results['missing_method_config'])}")
        
        # Tushare详细报告
        print(f"\n🔥 Tushare接口 ({len(tushare_results)}个):")
        for result in tushare_results:
            status_icon = "✅" if result['status'] == 'valid' else "❌"
            method_info = ""
            for field, value in result['method_fields'].items():
                if value:
                    method_info = f" ({field}: {value})"
                    break
            print(f"   {status_icon} {result['interface']}{method_info}")
        
        # AKShare详细报告
        print(f"\n📈 AKShare接口 ({len(akshare_results)}个):")
        for result in akshare_results:
            status_icon = "✅" if result['status'] == 'valid' else "❌"
            method_info = ""
            for field, value in result['method_fields'].items():
                if value:
                    method_info = f" ({field}: {value})"
                    break
            print(f"   {status_icon} {result['interface']}{method_info}")
        
        # QMT详细报告
        print(f"\n🏦 QMT接口 ({len(qmt_results)}个):")
        for result in qmt_results:
            status_icon = "🔧" if result['status'] == 'simulated' else "✅"
            method_info = ""
            for field, value in result['method_fields'].items():
                if value:
                    method_info = f" ({field}: {value})"
                    break
            print(f"   {status_icon} {result['interface']}{method_info}")
        
        # 问题汇总
        if self.validation_results['missing_method_config']:
            print(f"\n❌ 缺少方法配置的接口:")
            for interface in self.validation_results['missing_method_config']:
                print(f"   - {interface}")
        
        # 配置建议
        recommendations = self.generate_configuration_recommendations(tushare_results, akshare_results)
        if recommendations:
            print(f"\n💡 配置优化建议:")
            for rec in recommendations:
                print(rec)
    
    def run_validation(self):
        """执行完整验证流程"""
        if not self.connect_database():
            return False
        
        try:
            # 验证各数据源接口
            tushare_results = self.validate_tushare_interfaces()
            akshare_results = self.validate_akshare_interfaces()
            qmt_results = self.validate_qmt_interfaces()
            
            # 打印验证报告
            self.print_validation_report(tushare_results, akshare_results, qmt_results)
            
            # 返回验证结果
            total_missing = len(self.validation_results['missing_method_config'])
            return total_missing == 0
            
        finally:
            if self.connection:
                self.connection.close()

def main():
    """主函数"""
    validator = InterfaceConfigValidator()
    
    print("🚀 启动接口配置完整性验证")
    print("检查hybrid_interface_config表中所有活跃接口的配置完整性...")
    
    success = validator.run_validation()
    
    if success:
        print("\n🎉 所有接口配置验证通过！可以正常使用统一下载器")
    else:
        print("\n⚠️ 发现配置问题，建议运行修复脚本: python scripts/fix_interface_config_mapping.py")
    
    return success

if __name__ == "__main__":
    main()