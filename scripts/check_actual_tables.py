#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
检查数据库中实际存在的表名
确认当前表名格式，以制定正确的修复策略
"""

import asyncio
import logging
from typing import Dict, List

# 尝试导入数据库驱动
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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def check_mysql_tables():
    """检查MySQL数据库中的实际表"""
    if not MYSQL_AVAILABLE:
        print("❌ MySQL驱动未安装 (pip install aiomysql)")
        return []
    
    try:
        connection = await aiomysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password='860721',
            db='lianghua_mysql'
        )
        
        async with connection.cursor() as cursor:
            await cursor.execute("SHOW TABLES")
            tables = await cursor.fetchall()
            
            table_list = [table[0] for table in tables]
            
        connection.close()
        return table_list
        
    except Exception as e:
        print(f"❌ MySQL连接失败: {e}")
        return []

async def check_clickhouse_tables():
    """检查ClickHouse数据库中的实际表"""
    if not CLICKHOUSE_AVAILABLE:
        print("❌ ClickHouse驱动未安装 (pip install clickhouse-connect)")
        return []
    
    try:
        client = clickhouse_connect.get_client(
            host='localhost',
            port=9000,
            username='default',
            password='860721',
            database='default'
        )
        
        result = client.query("SHOW TABLES")
        table_list = [row[0] for row in result.result_rows]
        
        client.close()
        return table_list
        
    except Exception as e:
        print(f"❌ ClickHouse连接失败: {e}")
        return []

async def main():
    """主函数"""
    print("🔍 检查数据库中的实际表名")
    print("=" * 50)
    
    # 检查MySQL表
    print("📊 检查MySQL数据库...")
    mysql_tables = await check_mysql_tables()
    if mysql_tables:
        print(f"✅ 找到 {len(mysql_tables)} 个MySQL表:")
        for table in sorted(mysql_tables):
            prefix = "✅ 有前缀" if any(table.startswith(p) for p in ['mysql_', 'clickhouse_']) else "❌ 无前缀"
            print(f"   {prefix}: {table}")
    else:
        print("   💡 未找到MySQL表或连接失败")
    
    print()
    
    # 检查ClickHouse表  
    print("📈 检查ClickHouse数据库...")
    clickhouse_tables = await check_clickhouse_tables()
    if clickhouse_tables:
        print(f"✅ 找到 {len(clickhouse_tables)} 个ClickHouse表:")
        for table in sorted(clickhouse_tables):
            prefix = "✅ 有前缀" if any(table.startswith(p) for p in ['mysql_', 'clickhouse_']) else "❌ 无前缀"
            print(f"   {prefix}: {table}")
    else:
        print("   💡 未找到ClickHouse表或连接失败")
    
    print()
    print("📋 表名分析:")
    
    all_tables = mysql_tables + clickhouse_tables
    prefixed_tables = [t for t in all_tables if any(t.startswith(p) for p in ['mysql_', 'clickhouse_'])]
    unprefixed_tables = [t for t in all_tables if not any(t.startswith(p) for p in ['mysql_', 'clickhouse_'])]
    
    print(f"   总表数: {len(all_tables)}")
    print(f"   带前缀表: {len(prefixed_tables)}")
    print(f"   无前缀表: {len(unprefixed_tables)}")
    
    if unprefixed_tables:
        print(f"\n❗ 需要修复的无前缀表:")
        for table in sorted(unprefixed_tables):
            print(f"   - {table}")
            
    if prefixed_tables:
        print(f"\n✅ 已符合规范的表:")
        for table in sorted(prefixed_tables):
            print(f"   - {table}")

if __name__ == "__main__":
    asyncio.run(main())