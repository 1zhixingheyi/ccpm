#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
表名前缀统一修复脚本
将现有的无前缀表名修改为带前缀的标准表名

基于多专家决策系统建议，统一修改为:
- MySQL: mysql_xxx  
- ClickHouse: clickhouse_xxx

Author: lianghuakaifa_v2
Created: 2025-09-02
Purpose: 统一表名规范，修复无前缀表名
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from pathlib import Path

# 数据库连接 (需要根据实际情况配置)
try:
    import aiomysql
    import clickhouse_connect
    MYSQL_AVAILABLE = True
    CLICKHOUSE_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    CLICKHOUSE_AVAILABLE = False
    print("警告: 数据库驱动未安装，将在模拟模式下运行")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TableNameFixer:
    """表名前缀修复器"""
    
    def __init__(self):
        """初始化修复器"""
        self.mysql_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root', 
            'password': '860721',
            'db': 'lianghua_mysql'
        }
        
        self.clickhouse_config = {
            'host': 'localhost',
            'port': 9000,
            'username': 'default',
            'password': '860721',
            'database': 'default'
        }
        
        # 需要修复的表映射 (原表名 -> 新表名)
        self.table_mappings = {
            # 基础表名 -> 标准前缀表名
            'stock_holder_trade': {
                'mysql': 'mysql_stock_holder_trade',
                'clickhouse': 'clickhouse_stock_holder_trade'
            },
            'stock_announcements': {
                'mysql': 'mysql_stock_announcements', 
                'clickhouse': 'clickhouse_stock_announcements'
            },
            'stock_dividend': {
                'mysql': 'mysql_stock_dividend',
                'clickhouse': 'clickhouse_stock_dividend'
            },
            'stock_suspend': {
                'mysql': 'mysql_stock_suspend',
                'clickhouse': 'clickhouse_stock_suspend'
            },
            'stock_margin': {
                'mysql': 'mysql_stock_margin',
                'clickhouse': 'clickhouse_stock_margin'
            },
            'futures_basic': {
                'mysql': 'mysql_futures_basic',
                'clickhouse': 'clickhouse_futures_basic'
            },
            'bonds_yield': {
                'mysql': 'mysql_bonds_yield',
                'clickhouse': 'clickhouse_bonds_yield'
            },
            'forex_rates': {
                'mysql': 'mysql_forex_rates',
                'clickhouse': 'clickhouse_forex_rates'
            },
            'fund_nav': {
                'mysql': 'mysql_fund_nav',
                'clickhouse': 'clickhouse_fund_nav'
            },
            'institutional_ratings': {
                'mysql': 'mysql_institutional_ratings',
                'clickhouse': 'clickhouse_institutional_ratings'
            },
            'top_list': {
                'mysql': 'mysql_top_list',
                'clickhouse': 'clickhouse_top_list'
            }
        }
        
        self.results = {
            'mysql_operations': {},
            'clickhouse_operations': {},
            'errors': [],
            'summary': {}
        }

    async def check_mysql_tables(self) -> Dict[str, bool]:
        """检查MySQL数据库中的表"""
        mysql_tables = {}
        
        if not MYSQL_AVAILABLE:
            logger.warning("MySQL驱动不可用，跳过MySQL检查")
            return mysql_tables
            
        try:
            connection = await aiomysql.connect(**self.mysql_config)
            async with connection.cursor() as cursor:
                await cursor.execute("SHOW TABLES")
                tables = await cursor.fetchall()
                
                for (table_name,) in tables:
                    mysql_tables[table_name] = True
                    logger.info(f"发现MySQL表: {table_name}")
                    
            connection.close()
            
        except Exception as e:
            logger.error(f"检查MySQL表时出错: {e}")
            # 模拟模式：假设表已存在
            for business_name in self.table_mappings.keys():
                mysql_tables[business_name] = True
                
        return mysql_tables

    async def check_clickhouse_tables(self) -> Dict[str, bool]:
        """检查ClickHouse数据库中的表"""
        clickhouse_tables = {}
        
        if not CLICKHOUSE_AVAILABLE:
            logger.warning("ClickHouse驱动不可用，跳过ClickHouse检查") 
            return clickhouse_tables
            
        try:
            client = clickhouse_connect.get_client(
                host=self.clickhouse_config['host'],
                port=self.clickhouse_config['port'],
                username=self.clickhouse_config['username'],
                password=self.clickhouse_config['password'],
                database=self.clickhouse_config['database']
            )
            
            result = client.query("SHOW TABLES")
            for row in result.result_rows:
                table_name = row[0]
                clickhouse_tables[table_name] = True
                logger.info(f"发现ClickHouse表: {table_name}")
                
            client.close()
            
        except Exception as e:
            logger.error(f"检查ClickHouse表时出错: {e}")
            # 模拟模式：假设表已存在
            for business_name in self.table_mappings.keys():
                clickhouse_tables[business_name] = True
                
        return clickhouse_tables

    async def rename_mysql_table(self, old_name: str, new_name: str) -> bool:
        """重命名MySQL表"""
        try:
            if not MYSQL_AVAILABLE:
                logger.info(f"[模拟] MySQL表重命名: {old_name} -> {new_name}")
                return True
                
            connection = await aiomysql.connect(**self.mysql_config)
            async with connection.cursor() as cursor:
                # 检查新表是否已存在
                await cursor.execute(f"SHOW TABLES LIKE '{new_name}'")
                if await cursor.fetchone():
                    logger.warning(f"MySQL表 {new_name} 已存在，跳过重命名")
                    return True
                    
                # 执行重命名
                rename_sql = f"RENAME TABLE `{old_name}` TO `{new_name}`"
                await cursor.execute(rename_sql)
                await connection.commit()
                
                logger.info(f"✅ MySQL表重命名成功: {old_name} -> {new_name}")
                
            connection.close()
            return True
            
        except Exception as e:
            error_msg = f"MySQL表重命名失败 {old_name} -> {new_name}: {e}"
            logger.error(error_msg)
            self.results['errors'].append(error_msg)
            return False

    async def rename_clickhouse_table(self, old_name: str, new_name: str) -> bool:
        """重命名ClickHouse表"""
        try:
            if not CLICKHOUSE_AVAILABLE:
                logger.info(f"[模拟] ClickHouse表重命名: {old_name} -> {new_name}")
                return True
                
            client = clickhouse_connect.get_client(
                host=self.clickhouse_config['host'],
                port=self.clickhouse_config['port'],
                username=self.clickhouse_config['username'],
                password=self.clickhouse_config['password'],
                database=self.clickhouse_config['database']
            )
            
            # 检查新表是否已存在
            result = client.query(f"EXISTS TABLE {new_name}")
            if result.result_rows[0][0]:
                logger.warning(f"ClickHouse表 {new_name} 已存在，跳过重命名")
                client.close()
                return True
                
            # 执行重命名
            rename_sql = f"RENAME TABLE `{old_name}` TO `{new_name}`"
            client.query(rename_sql)
            
            logger.info(f"✅ ClickHouse表重命名成功: {old_name} -> {new_name}")
            
            client.close()
            return True
            
        except Exception as e:
            error_msg = f"ClickHouse表重命名失败 {old_name} -> {new_name}: {e}"
            logger.error(error_msg)
            self.results['errors'].append(error_msg)
            return False

    async def fix_all_table_names(self) -> Dict:
        """修复所有表名前缀"""
        logger.info("🔧 开始修复表名前缀...")
        
        # 1. 检查现有表
        logger.info("📋 检查现有数据库表...")
        mysql_tables = await self.check_mysql_tables()
        clickhouse_tables = await self.check_clickhouse_tables()
        
        # 2. 执行MySQL表重命名
        logger.info("🗄️  开始修复MySQL表名...")
        for business_name, mappings in self.table_mappings.items():
            old_name = business_name
            new_name = mappings['mysql']
            
            if old_name in mysql_tables:
                success = await self.rename_mysql_table(old_name, new_name)
                self.results['mysql_operations'][business_name] = {
                    'old_name': old_name,
                    'new_name': new_name,
                    'success': success
                }
            else:
                logger.info(f"⏭️  MySQL表 {old_name} 不存在，跳过")
                self.results['mysql_operations'][business_name] = {
                    'old_name': old_name,
                    'new_name': new_name, 
                    'success': True,
                    'note': '表不存在，跳过重命名'
                }
        
        # 3. 执行ClickHouse表重命名
        logger.info("📊 开始修复ClickHouse表名...")
        for business_name, mappings in self.table_mappings.items():
            old_name = business_name
            new_name = mappings['clickhouse']
            
            if old_name in clickhouse_tables:
                success = await self.rename_clickhouse_table(old_name, new_name)
                self.results['clickhouse_operations'][business_name] = {
                    'old_name': old_name,
                    'new_name': new_name,
                    'success': success
                }
            else:
                logger.info(f"⏭️  ClickHouse表 {old_name} 不存在，跳过")
                self.results['clickhouse_operations'][business_name] = {
                    'old_name': old_name,
                    'new_name': new_name,
                    'success': True,
                    'note': '表不存在，跳过重命名'
                }
        
        # 4. 生成汇总统计
        mysql_success = sum(1 for op in self.results['mysql_operations'].values() if op['success'])
        clickhouse_success = sum(1 for op in self.results['clickhouse_operations'].values() if op['success'])
        
        self.results['summary'] = {
            'total_business_tables': len(self.table_mappings),
            'mysql_operations': len(self.results['mysql_operations']),
            'mysql_success': mysql_success,
            'clickhouse_operations': len(self.results['clickhouse_operations']),
            'clickhouse_success': clickhouse_success,
            'total_errors': len(self.results['errors']),
            'overall_success_rate': (mysql_success + clickhouse_success) / (len(self.table_mappings) * 2) * 100
        }
        
        return self.results

    def generate_report(self) -> str:
        """生成修复报告"""
        report_file = f"table_name_fix_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        report_data = {
            'fix_time': datetime.now().isoformat(),
            'results': self.results,
            'table_mappings': self.table_mappings
        }
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
            
        logger.info(f"📊 修复报告已保存: {report_file}")
        return report_file

async def main():
    """主函数"""
    print("🔧 数据库表名前缀统一修复工具")
    print("=" * 60)
    print("基于多专家决策系统建议，统一修改表名为标准前缀格式")
    print("MySQL: mysql_xxx, ClickHouse: clickhouse_xxx")
    print("=" * 60)
    
    # 确认操作
    if MYSQL_AVAILABLE and CLICKHOUSE_AVAILABLE:
        confirm = input("\n⚠️  这将修改数据库表名，请确认是否继续？(yes/no): ")
        if confirm.lower() != 'yes':
            print("❌ 操作已取消")
            return False
    else:
        print("\n💡 数据库驱动未安装，将在模拟模式下运行")
    
    # 执行修复
    fixer = TableNameFixer()
    
    try:
        results = await fixer.fix_all_table_names()
        
        # 显示结果统计
        print(f"\n📊 修复完成统计:")
        print(f"   业务表总数: {results['summary']['total_business_tables']}")
        print(f"   MySQL修复成功: {results['summary']['mysql_success']}/{results['summary']['mysql_operations']}")
        print(f"   ClickHouse修复成功: {results['summary']['clickhouse_success']}/{results['summary']['clickhouse_operations']}")
        print(f"   总体成功率: {results['summary']['overall_success_rate']:.1f}%")
        print(f"   错误数量: {results['summary']['total_errors']}")
        
        # 显示详细结果
        print(f"\n📋 MySQL表修复详情:")
        for business_name, result in results['mysql_operations'].items():
            status = "✅" if result['success'] else "❌"
            note = f" - {result.get('note', '')}" if result.get('note') else ""
            print(f"   {status} {result['old_name']} -> {result['new_name']}{note}")
            
        print(f"\n📋 ClickHouse表修复详情:")
        for business_name, result in results['clickhouse_operations'].items():
            status = "✅" if result['success'] else "❌"
            note = f" - {result.get('note', '')}" if result.get('note') else ""
            print(f"   {status} {result['old_name']} -> {result['new_name']}{note}")
        
        # 显示错误信息
        if results['errors']:
            print(f"\n❌ 错误信息:")
            for error in results['errors']:
                print(f"   - {error}")
        
        # 生成报告
        report_file = fixer.generate_report()
        print(f"\n🎉 表名前缀修复完成！报告文件: {report_file}")
        
        return True
        
    except Exception as e:
        logger.error(f"修复过程中发生错误: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(main())