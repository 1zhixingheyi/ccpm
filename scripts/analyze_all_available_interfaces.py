#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析所有可用接口和数据下载能力
检查14个新增接口之外的其他接口实现状态
"""

import logging
import requests
import mysql.connector
from typing import Dict, List, Tuple, Set
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class InterfaceAvailabilityAnalyzer:
    """接口可用性分析器"""
    
    def __init__(self):
        self.mysql_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root',
            'password': '860721',
            'database': 'lianghua_mysql'
        }
        
        self.clickhouse_auth = ('default', '860721')
        self.clickhouse_url = 'http://localhost:8123'
        
        # 14个新增关键接口列表
        self.new_interfaces = {
            # P0级QMT接口
            "买卖下单", "账户资产", "股票持仓", "委托订单状态", "撤销委托",
            # P1级Tushare接口  
            "关键财务比率", "龙虎榜上榜数据", "上市公司公告", "A股交易日历",
            # P2级AKShare接口
            "个股资金净流入", "全市场资金流向", "商品现货价格", "行业板块数据", "概念板块数据"
        }
        
        # 14个新增接口对应的表名
        self.new_interface_tables = {
            # P0级QMT接口对应的表
            'mysql_qmt_orders', 'mysql_account_assets', 'mysql_qmt_positions', 
            'mysql_order_status', 'mysql_cancel_orders',
            'clickhouse_trading_orders', 'clickhouse_account_assets', 'clickhouse_stock_positions',
            'clickhouse_order_status', 'clickhouse_cancel_orders',
            
            # P1级Tushare接口对应的表
            'mysql_financial_ratios', 'mysql_top_list', 'mysql_company_announcements_pro', 'mysql_trade_calendar_pro',
            'clickhouse_financial_indicators_pro', 'clickhouse_top_list', 'clickhouse_company_announcements', 'clickhouse_trade_calendar',
            
            # P2级AKShare接口对应的表
            'mysql_individual_fund_flow', 'mysql_market_fund_flow', 'mysql_commodity_spot_prices', 
            'mysql_industry_boards', 'mysql_concept_boards',
            'clickhouse_individual_fund_flow', 'clickhouse_market_fund_flow', 'clickhouse_commodity_spot_price',
            'clickhouse_industry_board', 'clickhouse_concept_board'
        }
    
    def get_all_database_tables(self) -> Tuple[Set[str], Set[str]]:
        """获取所有数据库表"""
        mysql_tables = set()
        clickhouse_tables = set()
        
        # 获取MySQL表
        try:
            connection = mysql.connector.connect(**self.mysql_config)
            cursor = connection.cursor()
            cursor.execute("SHOW TABLES")
            mysql_tables = {row[0] for row in cursor.fetchall()}
            cursor.close()
            connection.close()
            logger.info(f"✅ MySQL表数量: {len(mysql_tables)}")
        except Exception as e:
            logger.error(f"❌ MySQL查询失败: {e}")
        
        # 获取ClickHouse表
        try:
            response = requests.get(
                self.clickhouse_url,
                params={'query': 'SHOW TABLES FROM lianghua_clickhouse'},
                auth=self.clickhouse_auth
            )
            if response.status_code == 200:
                clickhouse_tables = set(response.text.strip().split('\n'))
                logger.info(f"✅ ClickHouse表数量: {len(clickhouse_tables)}")
        except Exception as e:
            logger.error(f"❌ ClickHouse查询失败: {e}")
        
        return mysql_tables, clickhouse_tables
    
    def analyze_original_interfaces(self, mysql_tables: Set[str], clickhouse_tables: Set[str]) -> Dict:
        """分析原有接口（非14个新增接口）"""
        logger.info("🔍 分析原有接口实现状态...")
        
        # 所有表
        all_mysql_tables = mysql_tables
        all_clickhouse_tables = clickhouse_tables
        
        # 移除14个新增接口对应的表，剩下的就是原有接口的表
        original_mysql_tables = all_mysql_tables - self.new_interface_tables
        original_clickhouse_tables = all_clickhouse_tables - self.new_interface_tables
        
        logger.info(f"原有MySQL表数量: {len(original_mysql_tables)}")
        logger.info(f"原有ClickHouse表数量: {len(original_clickhouse_tables)}")
        
        # 按功能分类原有表
        original_interfaces = {
            "股票数据类": {
                "mysql": [t for t in original_mysql_tables if any(keyword in t for keyword in ['stock', 'kline', 'daily', 'realtime'])],
                "clickhouse": [t for t in original_clickhouse_tables if any(keyword in t for keyword in ['stock', 'kline', 'daily', 'realtime'])]
            },
            "财务数据类": {
                "mysql": [t for t in original_mysql_tables if any(keyword in t for keyword in ['financial', 'balance', 'income'])],
                "clickhouse": [t for t in original_clickhouse_tables if any(keyword in t for keyword in ['financial', 'balance', 'income'])]
            },
            "市场数据类": {
                "mysql": [t for t in original_mysql_tables if any(keyword in t for keyword in ['index', 'market', 'board'])],
                "clickhouse": [t for t in original_clickhouse_tables if any(keyword in t for keyword in ['index', 'market', 'board'])]
            },
            "交易数据类": {
                "mysql": [t for t in original_mysql_tables if any(keyword in t for keyword in ['trading', 'money_flow', 'margin', 'suspend'])],
                "clickhouse": [t for t in original_clickhouse_tables if any(keyword in t for keyword in ['trading', 'money_flow', 'margin', 'suspend'])]
            },
            "债券期货类": {
                "mysql": [t for t in original_mysql_tables if any(keyword in t for keyword in ['bonds', 'futures', 'forex'])],
                "clickhouse": [t for t in original_clickhouse_tables if any(keyword in t for keyword in ['bonds', 'futures', 'forex'])]
            },
            "基础数据类": {
                "mysql": [t for t in original_mysql_tables if any(keyword in t for keyword in ['basic', 'sources', 'calendar', 'announcements'])],
                "clickhouse": [t for t in original_clickhouse_tables if any(keyword in t for keyword in ['basic', 'sources', 'calendar', 'announcements'])]
            },
            "其他数据类": {
                "mysql": [t for t in original_mysql_tables if not any(keyword in t for keyword in 
                         ['stock', 'kline', 'daily', 'realtime', 'financial', 'balance', 'income', 
                          'index', 'market', 'board', 'trading', 'money_flow', 'margin', 'suspend',
                          'bonds', 'futures', 'forex', 'basic', 'sources', 'calendar', 'announcements'])],
                "clickhouse": [t for t in original_clickhouse_tables if not any(keyword in t for keyword in 
                             ['stock', 'kline', 'daily', 'realtime', 'financial', 'balance', 'income',
                              'index', 'market', 'board', 'trading', 'money_flow', 'margin', 'suspend', 
                              'bonds', 'futures', 'forex', 'basic', 'sources', 'calendar', 'announcements'])]
            }
        }
        
        return original_interfaces
    
    def check_data_availability(self, mysql_tables: Set[str], clickhouse_tables: Set[str]) -> Dict:
        """检查各表的数据可用性"""
        logger.info("🔍 检查数据表的实际数据状态...")
        
        data_status = {
            "mysql": {},
            "clickhouse": {}
        }
        
        # 检查MySQL表数据
        try:
            connection = mysql.connector.connect(**self.mysql_config)
            cursor = connection.cursor()
            
            for table in list(mysql_tables)[:15]:  # 检查前15个表避免太慢
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    data_status["mysql"][table] = count
                except Exception as e:
                    data_status["mysql"][table] = f"错误: {str(e)}"
            
            cursor.close()
            connection.close()
            
        except Exception as e:
            logger.error(f"❌ MySQL数据检查失败: {e}")
        
        # 检查ClickHouse表数据
        try:
            for table in list(clickhouse_tables)[:15]:  # 检查前15个表
                try:
                    response = requests.get(
                        self.clickhouse_url,
                        params={'query': f'SELECT COUNT(*) FROM lianghua_clickhouse.{table}'},
                        auth=self.clickhouse_auth
                    )
                    if response.status_code == 200:
                        count = int(response.text.strip())
                        data_status["clickhouse"][table] = count
                    else:
                        data_status["clickhouse"][table] = f"查询失败: {response.status_code}"
                except Exception as e:
                    data_status["clickhouse"][table] = f"错误: {str(e)}"
        
        except Exception as e:
            logger.error(f"❌ ClickHouse数据检查失败: {e}")
        
        return data_status
    
    def generate_comprehensive_report(self):
        """生成全面的接口可用性报告"""
        logger.info("🚀 开始分析所有可用接口")
        logger.info("="*70)
        
        # 获取所有数据库表
        mysql_tables, clickhouse_tables = self.get_all_database_tables()
        
        # 分析原有接口
        original_interfaces = self.analyze_original_interfaces(mysql_tables, clickhouse_tables)
        
        # 检查数据可用性
        data_status = self.check_data_availability(mysql_tables, clickhouse_tables)
        
        # 生成报告
        logger.info("="*70)
        logger.info("📊 接口可用性分析报告")
        logger.info("-"*70)
        
        logger.info("🎯 总体统计:")
        logger.info(f"   MySQL总表数: {len(mysql_tables)}")
        logger.info(f"   ClickHouse总表数: {len(clickhouse_tables)}")
        logger.info(f"   新增接口表数: {len(self.new_interface_tables)}")
        logger.info(f"   原有接口表数: {len(mysql_tables) + len(clickhouse_tables) - len(self.new_interface_tables)}")
        
        logger.info("")
        logger.info("📋 原有接口分类分析:")
        
        total_original_mysql = 0
        total_original_clickhouse = 0
        
        for category, tables in original_interfaces.items():
            mysql_count = len(tables["mysql"])
            clickhouse_count = len(tables["clickhouse"])
            total_original_mysql += mysql_count
            total_original_clickhouse += clickhouse_count
            
            logger.info(f"   {category}:")
            logger.info(f"     MySQL: {mysql_count}个表")
            logger.info(f"     ClickHouse: {clickhouse_count}个表")
            
            if mysql_count > 0:
                logger.info(f"     MySQL表示例: {', '.join(tables['mysql'][:3])}")
            if clickhouse_count > 0:
                logger.info(f"     ClickHouse表示例: {', '.join(tables['clickhouse'][:3])}")
            logger.info("")
        
        logger.info(f"✅ 原有接口覆盖统计:")
        logger.info(f"   原有MySQL表: {total_original_mysql}个")
        logger.info(f"   原有ClickHouse表: {total_original_clickhouse}个")
        logger.info(f"   原有接口估算: ~{(total_original_mysql + total_original_clickhouse) // 2}个")
        
        logger.info("")
        logger.info("💾 数据可用性检查 (抽样前15张表):")
        
        # MySQL数据状态
        mysql_with_data = sum(1 for count in data_status["mysql"].values() if isinstance(count, int) and count > 0)
        mysql_empty = sum(1 for count in data_status["mysql"].values() if isinstance(count, int) and count == 0)
        mysql_error = len(data_status["mysql"]) - mysql_with_data - mysql_empty
        
        logger.info(f"   MySQL表状态:")
        logger.info(f"     有数据: {mysql_with_data}个表")
        logger.info(f"     无数据: {mysql_empty}个表") 
        logger.info(f"     错误: {mysql_error}个表")
        
        # ClickHouse数据状态
        clickhouse_with_data = sum(1 for count in data_status["clickhouse"].values() if isinstance(count, int) and count > 0)
        clickhouse_empty = sum(1 for count in data_status["clickhouse"].values() if isinstance(count, int) and count == 0)
        clickhouse_error = len(data_status["clickhouse"]) - clickhouse_with_data - clickhouse_empty
        
        logger.info(f"   ClickHouse表状态:")
        logger.info(f"     有数据: {clickhouse_with_data}个表")
        logger.info(f"     无数据: {clickhouse_empty}个表")
        logger.info(f"     错误: {clickhouse_error}个表")
        
        # 显示有数据的表
        logger.info("")
        logger.info("📊 有数据的表示例:")
        for db, tables in data_status.items():
            logger.info(f"   {db.upper()}:")
            for table, count in list(tables.items())[:5]:
                if isinstance(count, int) and count > 0:
                    logger.info(f"     {table}: {count:,}行")
        
        logger.info("="*70)
        logger.info("🎯 结论:")
        
        estimated_working_interfaces = mysql_with_data + clickhouse_with_data
        
        if estimated_working_interfaces >= 10:
            logger.info("🎉 原有接口大部分可用!")
            logger.info(f"   估算可用接口数量: ~{estimated_working_interfaces//2}个 (基于有数据的表)")
            logger.info("   ✅ 除了14个新增关键接口外，还有大量原有接口可以立即使用")
        elif estimated_working_interfaces >= 5:
            logger.info("⚠️ 原有接口部分可用")
            logger.info(f"   估算可用接口数量: ~{estimated_working_interfaces//2}个")
            logger.info("   🔧 建议优先使用有数据的接口，同时修复无数据的接口")
        else:
            logger.info("🔧 原有接口需要数据补充")
            logger.info("   建议重点使用14个新增关键接口，同时逐步完善原有接口数据")
        
        return {
            "total_tables": {"mysql": len(mysql_tables), "clickhouse": len(clickhouse_tables)},
            "original_interfaces": original_interfaces,
            "data_status": data_status,
            "estimated_working_interfaces": estimated_working_interfaces
        }

def main():
    """主函数"""
    analyzer = InterfaceAvailabilityAnalyzer()
    report = analyzer.generate_comprehensive_report()
    return report

if __name__ == "__main__":
    main()