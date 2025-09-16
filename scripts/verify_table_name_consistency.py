#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
表名一致性验证脚本
验证服务层配置与数据库重命名脚本的表名映射是否一致
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from L_SERVICE.data_interfaces.enhanced_data_interfaces import EnhancedDataDownloader
import logging
from typing import Dict, List, Tuple

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TableNameConsistencyVerifier:
    """表名一致性验证器"""
    
    def __init__(self):
        # 从重命名脚本中获取目标表名映射
        self.expected_mysql_tables = {
            # QMT实盘交易接口 -> 目标表名
            "买卖下单": "mysql_qmt_orders",
            "账户资产": "mysql_account_assets", 
            "股票持仓": "mysql_qmt_positions",
            "委托订单状态": "mysql_order_status",
            "撤销委托": "mysql_cancel_orders",
            
            # Tushare财务接口 -> 目标表名
            "关键财务比率": "mysql_financial_ratios",
            "龙虎榜上榜数据": "mysql_top_list",
            "上市公司公告": "mysql_company_announcements_pro",
            "A股交易日历": "mysql_trade_calendar_pro",
            
            # AKShare市场接口 -> 目标表名
            "个股资金净流入": "mysql_individual_fund_flow",
            "全市场资金流向": "mysql_market_fund_flow",
            "商品现货价格": "mysql_commodity_spot_prices",
            "行业板块数据": "mysql_industry_boards",
            "概念板块数据": "mysql_concept_boards"
        }
        
        self.expected_clickhouse_tables = {
            # QMT实盘交易接口 -> 目标表名
            "买卖下单": "clickhouse_trading_orders",
            "账户资产": "clickhouse_account_assets",
            "股票持仓": "clickhouse_stock_positions", 
            "委托订单状态": "clickhouse_order_status",
            "撤销委托": "clickhouse_cancel_orders",
            
            # Tushare财务接口 -> 目标表名
            "关键财务比率": "clickhouse_financial_indicators_pro",
            "龙虎榜上榜数据": "clickhouse_top_list",
            "上市公司公告": "clickhouse_company_announcements",
            "A股交易日历": "clickhouse_trade_calendar",
            
            # AKShare市场接口 -> 目标表名
            "个股资金净流入": "clickhouse_individual_fund_flow",
            "全市场资金流向": "clickhouse_market_fund_flow", 
            "商品现货价格": "clickhouse_commodity_spot_price",
            "行业板块数据": "clickhouse_industry_board",
            "概念板块数据": "clickhouse_concept_board"
        }
        
    def verify_service_layer_consistency(self) -> Tuple[List[str], List[str]]:
        """验证服务层配置的表名一致性"""
        logger.info("开始验证服务层配置与目标表名的一致性...")
        
        # 初始化服务层下载器
        downloader = EnhancedDataDownloader()
        interfaces = downloader.interfaces
        
        inconsistencies = []
        all_checks = []
        
        # 验证所有14个接口
        for interface_name in self.expected_mysql_tables.keys():
            if interface_name not in interfaces:
                inconsistencies.append(f"❌ 接口 '{interface_name}' 在服务层配置中不存在")
                continue
                
            interface = interfaces[interface_name]
            
            # 验证MySQL表名
            expected_mysql = self.expected_mysql_tables[interface_name]
            actual_mysql = interface.mysql_table
            mysql_check = f"MySQL - {interface_name}: 期望={expected_mysql}, 实际={actual_mysql}"
            
            if expected_mysql != actual_mysql:
                inconsistencies.append(f"❌ {mysql_check}")
            else:
                all_checks.append(f"✅ {mysql_check}")
            
            # 验证ClickHouse表名 
            expected_clickhouse = self.expected_clickhouse_tables[interface_name]
            actual_clickhouse = interface.clickhouse_table
            clickhouse_check = f"ClickHouse - {interface_name}: 期望={expected_clickhouse}, 实际={actual_clickhouse}"
            
            if expected_clickhouse != actual_clickhouse:
                inconsistencies.append(f"❌ {clickhouse_check}")
            else:
                all_checks.append(f"✅ {clickhouse_check}")
                
        return inconsistencies, all_checks
    
    def generate_consistency_report(self) -> bool:
        """生成一致性验证报告"""
        logger.info("🚀 开始执行表名一致性验证")
        logger.info("="*70)
        
        inconsistencies, all_checks = self.verify_service_layer_consistency()
        
        # 统计结果
        total_interfaces = len(self.expected_mysql_tables)
        total_checks = len(all_checks) + len(inconsistencies)
        passed_checks = len(all_checks)
        failed_checks = len(inconsistencies)
        
        logger.info("📊 验证结果统计")
        logger.info(f"总接口数量: {total_interfaces}")
        logger.info(f"总检查项数: {total_checks} (每接口2项: MySQL + ClickHouse)")
        logger.info(f"通过检查: {passed_checks}")
        logger.info(f"失败检查: {failed_checks}")
        logger.info(f"一致性比例: {(passed_checks/total_checks)*100:.1f}%")
        logger.info("-"*70)
        
        # 显示所有通过的检查
        if all_checks:
            logger.info("✅ 通过检查的表名映射:")
            for check in all_checks:
                logger.info(f"  {check}")
            logger.info("-"*70)
        
        # 显示所有不一致的项目
        if inconsistencies:
            logger.info("❌ 发现表名不一致的项目:")
            for inconsistency in inconsistencies:
                logger.info(f"  {inconsistency}")
            logger.info("-"*70)
        
        # 生成修复建议
        if inconsistencies:
            logger.info("🔧 修复建议:")
            logger.info("  1. 更新 L_SERVICE/data_interfaces/enhanced_data_interfaces.py")
            logger.info("  2. 确保表名映射与重命名脚本目标一致")
            logger.info("  3. 重新运行此验证脚本确认修复")
            logger.warning("⚠️  验证失败: 存在表名不一致问题")
            return False
        else:
            logger.info("🎉 验证成功: 所有表名映射完全一致!")
            logger.info("✅ 服务层配置与重命名脚本目标表名100%匹配")
            return True
    
    def generate_mapping_reference(self):
        """生成表名映射参考文档"""
        logger.info("📋 生成表名映射参考:")
        logger.info("-"*70)
        
        logger.info("MySQL表名映射 (14个接口):")
        for interface, table in self.expected_mysql_tables.items():
            logger.info(f"  {interface:<15} -> {table}")
        logger.info("")
        
        logger.info("ClickHouse表名映射 (14个接口):")
        for interface, table in self.expected_clickhouse_tables.items():
            logger.info(f"  {interface:<15} -> {table}")
        logger.info("="*70)

def main():
    """主函数"""
    verifier = TableNameConsistencyVerifier()
    
    # 生成映射参考
    verifier.generate_mapping_reference()
    
    # 执行一致性验证
    success = verifier.generate_consistency_report()
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)