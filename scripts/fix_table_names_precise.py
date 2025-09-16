#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
精准表名前缀修复脚本
基于实际数据库检查结果，精准修复需要添加前缀的表

Target: 只修复Phase 1和Phase 2实现的11个业务表
- stock_holder_trade, stock_announcements, stock_dividend
- stock_suspend, stock_margin, futures_basic, bonds_yield
- forex_rates, fund_nav, institutional_ratings, top_list
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional

try:
    import aiomysql
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False

try:
    import clickhouse_connect
    CLICKHOUSE_AVAILABLE = True
except ImportError:
    CLICKHOUSE_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PreciseTableNameFixer:
    """精准表名前缀修复器"""
    
    def __init__(self):
        """初始化修复器"""
        self.mysql_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root', 
            'password': '860721',
            'db': 'lianghua_mysql'
        }
        
        # ClickHouse HTTP配置 (经过测试的有效配置)
        self.clickhouse_config = {
            'host': 'localhost', 
            'port': 8123,
            'username': 'default',
            'password': '860721'
        }
        
        # 只修复Phase 1和Phase 2实现的11个业务表
        self.target_tables = [
            'stock_holder_trade',    # Phase 1
            'stock_margin',          # Phase 1
            'stock_suspend',         # Phase 1  
            'institutional_ratings', # Phase 1 (stk_surv)
            'top_list',              # Phase 1
            'stock_announcements',   # Phase 2 (anns)
            'stock_dividend',        # Phase 2 (dividend)
            'futures_basic',         # Phase 2 (fut_basic)
            'bonds_yield',           # Phase 2 (yc_cb)
            'forex_rates'            # Phase 2 (fx_oanda)
        ]
        
        self.results = {
            'mysql_operations': {},
            'clickhouse_operations': {},
            'errors': [],
            'summary': {}
        }

    async def check_table_exists_mysql(self, table_name: str) -> bool:
        """检查MySQL表是否存在"""
        if not MYSQL_AVAILABLE:
            return False
            
        try:
            connection = await aiomysql.connect(**self.mysql_config)
            async with connection.cursor() as cursor:
                await cursor.execute(f"SHOW TABLES LIKE '{table_name}'")
                result = await cursor.fetchone()
                
            connection.close()
            return result is not None
            
        except Exception as e:
            logger.error(f"检查MySQL表 {table_name} 时出错: {e}")
            return False

    async def check_table_exists_clickhouse(self, table_name: str) -> bool:
        """检查ClickHouse表是否存在"""
        if not CLICKHOUSE_AVAILABLE:
            return False
            
        try:
            client = clickhouse_connect.get_client(**self.clickhouse_config)
            result = client.query(f"EXISTS TABLE {table_name}")
            exists = result.result_rows[0][0] if result.result_rows else False
            client.close()
            return exists
            
        except Exception as e:
            logger.error(f"检查ClickHouse表 {table_name} 时出错: {e}")
            return False

    async def rename_mysql_table(self, old_name: str, new_name: str) -> Tuple[bool, str]:
        """重命名MySQL表"""
        if not MYSQL_AVAILABLE:
            return True, "模拟模式：MySQL驱动不可用"
            
        try:
            connection = await aiomysql.connect(**self.mysql_config)
            async with connection.cursor() as cursor:
                # 检查新表是否已存在
                if await self.check_table_exists_mysql(new_name):
                    connection.close()
                    return True, f"目标表 {new_name} 已存在，跳过重命名"
                
                # 执行重命名
                rename_sql = f"RENAME TABLE `{old_name}` TO `{new_name}`"
                await cursor.execute(rename_sql)
                await connection.commit()
                
            connection.close()
            return True, f"成功重命名 {old_name} -> {new_name}"
            
        except Exception as e:
            error_msg = f"MySQL重命名失败: {e}"
            return False, error_msg

    async def rename_clickhouse_table(self, old_name: str, new_name: str) -> Tuple[bool, str]:
        """重命名ClickHouse表"""
        if not CLICKHOUSE_AVAILABLE:
            return True, "模拟模式：ClickHouse驱动不可用"
            
        try:
            client = clickhouse_connect.get_client(**self.clickhouse_config)
            
            # 检查新表是否已存在
            if await self.check_table_exists_clickhouse(new_name):
                client.close()
                return True, f"目标表 {new_name} 已存在，跳过重命名"
            
            # 执行重命名
            rename_sql = f"RENAME TABLE `{old_name}` TO `{new_name}`"
            client.query(rename_sql)
            
            client.close()
            return True, f"成功重命名 {old_name} -> {new_name}"
            
        except Exception as e:
            error_msg = f"ClickHouse重命名失败: {e}"
            return False, error_msg

    async def fix_target_tables(self) -> Dict:
        """修复目标表名前缀"""
        logger.info("🔧 开始修复Phase 1和Phase 2业务表前缀...")
        
        total_operations = 0
        success_operations = 0
        
        for table_name in self.target_tables:
            logger.info(f"\n📋 处理业务表: {table_name}")
            
            # 1. 处理MySQL表
            mysql_old_name = table_name
            mysql_new_name = f"mysql_{table_name}"
            
            mysql_exists = await self.check_table_exists_mysql(mysql_old_name)
            
            if mysql_exists:
                success, message = await self.rename_mysql_table(mysql_old_name, mysql_new_name)
                status = "✅" if success else "❌"
                logger.info(f"   {status} MySQL: {message}")
                
                self.results['mysql_operations'][table_name] = {
                    'old_name': mysql_old_name,
                    'new_name': mysql_new_name,
                    'success': success,
                    'message': message
                }
                
                if not success:
                    self.results['errors'].append(f"MySQL {table_name}: {message}")
                    
                total_operations += 1
                if success:
                    success_operations += 1
            else:
                logger.info(f"   ⏭️  MySQL表 {mysql_old_name} 不存在，跳过")
                self.results['mysql_operations'][table_name] = {
                    'old_name': mysql_old_name,
                    'new_name': mysql_new_name,
                    'success': True,
                    'message': '表不存在，跳过'
                }
            
            # 2. 处理ClickHouse表
            clickhouse_old_name = table_name
            clickhouse_new_name = f"clickhouse_{table_name}"
            
            clickhouse_exists = await self.check_table_exists_clickhouse(clickhouse_old_name)
            
            if clickhouse_exists:
                success, message = await self.rename_clickhouse_table(clickhouse_old_name, clickhouse_new_name)
                status = "✅" if success else "❌"
                logger.info(f"   {status} ClickHouse: {message}")
                
                self.results['clickhouse_operations'][table_name] = {
                    'old_name': clickhouse_old_name,
                    'new_name': clickhouse_new_name,
                    'success': success,
                    'message': message
                }
                
                if not success:
                    self.results['errors'].append(f"ClickHouse {table_name}: {message}")
                    
                total_operations += 1
                if success:
                    success_operations += 1
            else:
                logger.info(f"   ⏭️  ClickHouse表 {clickhouse_old_name} 不存在，跳过")
                self.results['clickhouse_operations'][table_name] = {
                    'old_name': clickhouse_old_name,
                    'new_name': clickhouse_new_name,
                    'success': True,
                    'message': '表不存在，跳过'
                }
        
        # 生成汇总统计
        self.results['summary'] = {
            'target_tables': len(self.target_tables),
            'total_operations': total_operations,
            'success_operations': success_operations,
            'error_count': len(self.results['errors']),
            'success_rate': (success_operations / total_operations * 100) if total_operations > 0 else 100
        }
        
        return self.results

    def generate_report(self) -> str:
        """生成修复报告"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"precise_table_name_fix_report_{timestamp}.json"
        
        report_data = {
            'fix_time': datetime.now().isoformat(),
            'target_tables': self.target_tables,
            'results': self.results
        }
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
            
        return report_file

async def main():
    """主函数"""
    print("🎯 Phase 1&2 业务表前缀精准修复工具")
    print("=" * 60)
    print("目标: 修复11个业务表的前缀")
    print("MySQL: table_name -> mysql_table_name")
    print("ClickHouse: table_name -> clickhouse_table_name")
    print("=" * 60)
    
    # 检查驱动可用性
    if not MYSQL_AVAILABLE:
        print("⚠️  MySQL驱动不可用，将跳过MySQL操作")
    if not CLICKHOUSE_AVAILABLE:
        print("⚠️  ClickHouse驱动不可用，将跳过ClickHouse操作")
        
    if not (MYSQL_AVAILABLE or CLICKHOUSE_AVAILABLE):
        print("❌ 无数据库驱动可用，无法执行修复")
        return False
    
    # 确认操作
    confirm = input("\n⚠️  这将修改数据库表名，请确认是否继续？(yes/no): ")
    if confirm.lower() != 'yes':
        print("❌ 操作已取消")
        return False
    
    # 执行修复
    fixer = PreciseTableNameFixer()
    
    try:
        results = await fixer.fix_target_tables()
        
        # 显示结果统计
        summary = results['summary']
        print(f"\n📊 修复完成统计:")
        print(f"   目标表数量: {summary['target_tables']}")
        print(f"   执行操作数: {summary['total_operations']}")
        print(f"   成功操作数: {summary['success_operations']}")
        print(f"   错误数量: {summary['error_count']}")
        print(f"   成功率: {summary['success_rate']:.1f}%")
        
        # 显示详细结果
        print(f"\n📋 MySQL表修复详情:")
        for table_name, result in results['mysql_operations'].items():
            status = "✅" if result['success'] else "❌"
            print(f"   {status} {result['old_name']} -> {result['new_name']}: {result['message']}")
            
        print(f"\n📊 ClickHouse表修复详情:")
        for table_name, result in results['clickhouse_operations'].items():
            status = "✅" if result['success'] else "❌"
            print(f"   {status} {result['old_name']} -> {result['new_name']}: {result['message']}")
        
        # 显示错误信息
        if results['errors']:
            print(f"\n❌ 错误详情:")
            for error in results['errors']:
                print(f"   - {error}")
        
        # 生成报告
        report_file = fixer.generate_report()
        print(f"\n🎉 表名前缀修复完成！")
        print(f"📊 详细报告: {report_file}")
        
        return True
        
    except Exception as e:
        logger.error(f"修复过程中发生错误: {e}")
        print(f"❌ 修复失败: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(main())