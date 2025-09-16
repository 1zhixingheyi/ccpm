#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
检查ClickHouse连接和表
修正连接参数
"""

import asyncio

try:
    import clickhouse_connect
    CLICKHOUSE_AVAILABLE = True
except ImportError:
    CLICKHOUSE_AVAILABLE = False

async def check_clickhouse_connection():
    """检查ClickHouse连接"""
    if not CLICKHOUSE_AVAILABLE:
        print("❌ ClickHouse驱动未安装")
        return
    
    # 尝试不同的连接配置
    configs = [
        {'host': 'localhost', 'port': 8123, 'username': 'default', 'password': '860721'},  # HTTP
        {'host': 'localhost', 'port': 8123, 'username': 'default', 'password': ''},        # HTTP无密码
        {'host': 'localhost', 'port': 9000, 'username': 'default', 'password': '860721'},  # TCP
        {'host': 'localhost', 'port': 9000, 'username': 'default', 'password': ''},        # TCP无密码
    ]
    
    for i, config in enumerate(configs):
        try:
            print(f"🔍 尝试配置 {i+1}: {config}")
            client = clickhouse_connect.get_client(**config)
            
            # 测试查询
            result = client.query("SELECT version()")
            version = result.result_rows[0][0] if result.result_rows else "Unknown"
            print(f"✅ 连接成功！ClickHouse版本: {version}")
            
            # 查看表
            result = client.query("SHOW TABLES")
            tables = [row[0] for row in result.result_rows]
            print(f"📊 找到 {len(tables)} 个表:")
            for table in sorted(tables)[:10]:  # 只显示前10个
                prefix = "✅ 有前缀" if any(table.startswith(p) for p in ['mysql_', 'clickhouse_']) else "❌ 无前缀"
                print(f"   {prefix}: {table}")
            if len(tables) > 10:
                print(f"   ... 还有 {len(tables)-10} 个表")
            
            client.close()
            return config, tables
            
        except Exception as e:
            print(f"❌ 配置 {i+1} 失败: {e}")
            continue
    
    print("❌ 所有ClickHouse连接配置都失败")
    return None, []

async def main():
    """主函数"""
    print("🔍 ClickHouse连接测试")
    print("=" * 40)
    
    config, tables = await check_clickhouse_connection()
    
    if config:
        print(f"\n✅ 推荐使用配置: {config}")
    else:
        print("\n❌ 无法连接到ClickHouse，可能的原因:")
        print("   1. ClickHouse服务未启动")
        print("   2. 端口配置错误") 
        print("   3. 认证配置错误")
        print("   4. 防火墙阻止连接")

if __name__ == "__main__":
    asyncio.run(main())