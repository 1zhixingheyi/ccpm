#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复数据库表命名规范
将包含数据源名称的表名修改为符合项目标准的命名
"""

import requests
import pymysql
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TableNamingFixer:
    """表命名规范修复器"""
    
    def __init__(self):
        # ClickHouse配置
        self.clickhouse_auth = ('default', '860721')
        self.clickhouse_url = 'http://localhost:8123'
        self.clickhouse_db = 'lianghua_clickhouse'
        
        # MySQL配置  
        self.mysql_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root',
            'password': '860721',
            'database': 'lianghua_mysql',
            'charset': 'utf8mb4'
        }
        
        # 表重命名映射 - 从不规范名称到规范名称
        self.clickhouse_rename_map = {
            # QMT实盘交易接口 -> 交易相关表
            'clickhouse_qmt_trading_orders': 'clickhouse_trading_orders',
            'clickhouse_qmt_account_assets': 'clickhouse_account_assets', 
            'clickhouse_qmt_stock_positions': 'clickhouse_stock_positions',
            'clickhouse_qmt_order_status': 'clickhouse_order_status',
            'clickhouse_qmt_cancel_orders': 'clickhouse_cancel_orders',
            
            # Tushare财务接口 -> 财务相关表
            'clickhouse_tushare_financial_indicators': 'clickhouse_financial_indicators_pro',  # 避免与现有表冲突
            'clickhouse_tushare_company_announcements': 'clickhouse_company_announcements',
            'clickhouse_tushare_trade_calendar': 'clickhouse_trade_calendar',
            
            # AKShare市场接口 -> 市场相关表
            'clickhouse_akshare_individual_fund_flow': 'clickhouse_individual_fund_flow',
            'clickhouse_akshare_market_fund_flow': 'clickhouse_market_fund_flow',
            'clickhouse_akshare_commodity_spot_price': 'clickhouse_commodity_spot_price',
            'clickhouse_akshare_industry_board': 'clickhouse_industry_board',
            'clickhouse_akshare_concept_board': 'clickhouse_concept_board'
        }
        
        self.mysql_rename_map = {
            # QMT实盘交易接口 -> 交易相关表 (避免与现有表冲突)
            'qmt_trading_orders': 'mysql_qmt_orders',  # 避免与mysql_trading_orders冲突
            'qmt_account_assets': 'mysql_account_assets',
            'qmt_stock_positions': 'mysql_qmt_positions',  # 避免与mysql_trading_positions冲突
            'qmt_order_status': 'mysql_order_status',
            'qmt_cancel_orders': 'mysql_cancel_orders',
            
            # Tushare财务接口 -> 财务相关表  
            'tushare_financial_indicators': 'mysql_financial_ratios',  # 避免冲突，更准确描述
            'tushare_company_announcements': 'mysql_company_announcements_pro',  # 避免与mysql_stock_announcements冲突
            'tushare_trade_calendar': 'mysql_trade_calendar_pro',  # 避免与mysql_trading_calendar冲突
            
            # AKShare市场接口 -> 市场相关表
            'akshare_individual_fund_flow': 'mysql_individual_fund_flow',
            'akshare_market_fund_flow': 'mysql_market_fund_flow',
            'akshare_commodity_spot_price': 'mysql_commodity_spot_prices',  # 避免与mysql_commodity_prices冲突
            'akshare_industry_board': 'mysql_industry_boards',
            'akshare_concept_board': 'mysql_concept_boards'
        }
    
    def check_table_conflicts(self):
        """检查重命名是否会产生冲突"""
        logger.info("检查表名冲突...")
        
        conflicts = []
        
        # 检查ClickHouse冲突
        try:
            response = requests.get(
                self.clickhouse_url,
                params={'query': f'SHOW TABLES FROM {self.clickhouse_db}'},
                auth=self.clickhouse_auth
            )
            
            if response.status_code == 200:
                existing_tables = set(response.text.strip().split('\n'))
                
                for new_name in self.clickhouse_rename_map.values():
                    if new_name in existing_tables:
                        conflicts.append(f"ClickHouse表冲突: {new_name}")
                        
        except Exception as e:
            logger.error(f"ClickHouse冲突检查失败: {e}")
        
        # 检查MySQL冲突
        try:
            connection = pymysql.connect(**self.mysql_config)
            cursor = connection.cursor()
            
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'lianghua_mysql'
            """)
            
            existing_tables = set([row[0] for row in cursor.fetchall()])
            
            for new_name in self.mysql_rename_map.values():
                if new_name in existing_tables:
                    conflicts.append(f"MySQL表冲突: {new_name}")
            
            cursor.close()
            connection.close()
            
        except Exception as e:
            logger.error(f"MySQL冲突检查失败: {e}")
        
        if conflicts:
            logger.warning("发现表名冲突:")
            for conflict in conflicts:
                logger.warning(f"  - {conflict}")
            return False
        else:
            logger.info("✅ 无表名冲突，可以安全重命名")
            return True
    
    def rename_clickhouse_tables(self):
        """重命名ClickHouse表"""
        logger.info("开始重命名ClickHouse表...")
        success_count = 0
        fail_count = 0
        
        for old_name, new_name in self.clickhouse_rename_map.items():
            try:
                # 检查原表是否存在
                check_sql = f"EXISTS TABLE {self.clickhouse_db}.{old_name}"
                response = requests.post(
                    self.clickhouse_url,
                    data=check_sql,
                    auth=self.clickhouse_auth
                )
                
                if response.text.strip() == '1':
                    # 执行重命名
                    rename_sql = f"RENAME TABLE {self.clickhouse_db}.{old_name} TO {self.clickhouse_db}.{new_name}"
                    response = requests.post(
                        self.clickhouse_url,
                        data=rename_sql,
                        auth=self.clickhouse_auth
                    )
                    
                    if response.status_code == 200:
                        logger.info(f"✅ ClickHouse表重命名成功: {old_name} → {new_name}")
                        success_count += 1
                    else:
                        logger.error(f"❌ ClickHouse表重命名失败: {old_name}")
                        logger.error(f"   错误信息: {response.text}")
                        fail_count += 1
                else:
                    logger.warning(f"⚠️  ClickHouse表不存在，跳过: {old_name}")
                    
            except Exception as e:
                logger.error(f"❌ ClickHouse表重命名异常: {old_name}, 错误: {e}")
                fail_count += 1
        
        logger.info(f"ClickHouse表重命名完成: 成功{success_count}个，失败{fail_count}个")
        return success_count, fail_count
    
    def rename_mysql_tables(self):
        """重命名MySQL表"""
        logger.info("开始重命名MySQL表...")
        success_count = 0
        fail_count = 0
        
        try:
            connection = pymysql.connect(**self.mysql_config)
            cursor = connection.cursor()
            
            for old_name, new_name in self.mysql_rename_map.items():
                try:
                    # 检查原表是否存在
                    cursor.execute(f"""
                        SELECT COUNT(*) 
                        FROM information_schema.tables 
                        WHERE table_schema = 'lianghua_mysql' 
                        AND table_name = '{old_name}'
                    """)
                    
                    if cursor.fetchone()[0] > 0:
                        # 执行重命名
                        rename_sql = f"RENAME TABLE {old_name} TO {new_name}"
                        cursor.execute(rename_sql)
                        
                        logger.info(f"✅ MySQL表重命名成功: {old_name} → {new_name}")
                        success_count += 1
                    else:
                        logger.warning(f"⚠️  MySQL表不存在，跳过: {old_name}")
                        
                except Exception as e:
                    logger.error(f"❌ MySQL表重命名失败: {old_name}, 错误: {e}")
                    fail_count += 1
            
            connection.commit()
            cursor.close()
            connection.close()
            
        except Exception as e:
            logger.error(f"MySQL连接失败: {e}")
            return 0, len(self.mysql_rename_map)
        
        logger.info(f"MySQL表重命名完成: 成功{success_count}个，失败{fail_count}个")
        return success_count, fail_count
    
    def verify_rename_results(self):
        """验证重命名结果"""
        logger.info("验证表重命名结果...")
        
        # 验证ClickHouse
        try:
            response = requests.get(
                self.clickhouse_url,
                params={'query': f'SHOW TABLES FROM {self.clickhouse_db}'},
                auth=self.clickhouse_auth
            )
            
            if response.status_code == 200:
                tables = response.text.strip().split('\n')
                
                # 检查新表是否存在
                new_tables = [t for t in tables if t in self.clickhouse_rename_map.values()]
                logger.info(f"ClickHouse规范化表数量: {len(new_tables)}")
                
                # 检查是否还有不规范表
                old_tables = [t for t in tables if t in self.clickhouse_rename_map.keys()]
                if old_tables:
                    logger.warning(f"ClickHouse仍有不规范表: {old_tables}")
                else:
                    logger.info("✅ ClickHouse所有表命名已规范化")
                    
        except Exception as e:
            logger.error(f"ClickHouse验证失败: {e}")
        
        # 验证MySQL
        try:
            connection = pymysql.connect(**self.mysql_config)
            cursor = connection.cursor()
            
            # 检查新表
            new_table_names = list(self.mysql_rename_map.values())
            placeholders = ','.join(['%s'] * len(new_table_names))
            
            cursor.execute(f"""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'lianghua_mysql' 
                AND table_name IN ({placeholders})
            """, new_table_names)
            
            found_new_tables = cursor.fetchall()
            logger.info(f"MySQL规范化表数量: {len(found_new_tables)}")
            
            # 检查旧表
            old_table_names = list(self.mysql_rename_map.keys())
            placeholders = ','.join(['%s'] * len(old_table_names))
            
            cursor.execute(f"""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'lianghua_mysql' 
                AND table_name IN ({placeholders})
            """, old_table_names)
            
            remaining_old_tables = cursor.fetchall()
            if remaining_old_tables:
                logger.warning(f"MySQL仍有不规范表: {[t[0] for t in remaining_old_tables]}")
            else:
                logger.info("✅ MySQL所有表命名已规范化")
            
            cursor.close()
            connection.close()
            
        except Exception as e:
            logger.error(f"MySQL验证失败: {e}")
    
    def fix_all_table_names(self):
        """修复所有表命名"""
        logger.info("🚀 开始修复数据库表命名规范")
        logger.info("="*60)
        
        # 检查冲突
        if not self.check_table_conflicts():
            logger.error("❌ 存在表名冲突，请先解决冲突再执行重命名")
            return False
        
        # 重命名ClickHouse表
        ch_success, ch_fail = self.rename_clickhouse_tables()
        
        # 重命名MySQL表
        mysql_success, mysql_fail = self.rename_mysql_tables()
        
        # 验证结果
        self.verify_rename_results()
        
        # 生成报告
        total_tables = len(self.clickhouse_rename_map) + len(self.mysql_rename_map)
        total_success = ch_success + mysql_success
        total_fail = ch_fail + mysql_fail
        
        logger.info("="*60)
        logger.info("📊 表命名规范修复总结")
        logger.info(f"需修复表数量: {total_tables}")
        logger.info(f"ClickHouse: 成功{ch_success}个, 失败{ch_fail}个")
        logger.info(f"MySQL: 成功{mysql_success}个, 失败{mysql_fail}个")
        logger.info(f"总计: 成功{total_success}个, 失败{total_fail}个")
        
        if total_fail == 0:
            logger.info("🎉 所有表命名规范修复成功!")
            return True
        else:
            logger.warning("⚠️  部分表命名修复失败，请检查错误信息")
            return False

def main():
    """主函数"""
    fixer = TableNamingFixer()
    success = fixer.fix_all_table_names()
    return success

if __name__ == "__main__":
    main()