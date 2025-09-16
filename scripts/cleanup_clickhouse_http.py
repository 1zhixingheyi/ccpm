#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ClickHouse数据库清理脚本 - HTTP接口版本
使用HTTP接口清理lianghua_clickhouse数据库中不符合命名要求的表

文件版本: v1.0
创建日期: 2025-09-02
作者: Claude AI Assistant  
目的: 通过HTTP接口实现ClickHouse数据库表名标准化
"""

import sys
import asyncio
import requests
from typing import List, Dict
from dataclasses import dataclass
from urllib.parse import quote


@dataclass
class ClickHouseHTTPConfig:
    """ClickHouse HTTP配置"""
    host: str = 'localhost'
    port: int = 8123
    user: str = 'default'
    password: str = '860721'
    database: str = 'lianghua_clickhouse'


class ClickHouseHTTPCleaner:
    """ClickHouse HTTP清理器"""
    
    def __init__(self, config: ClickHouseHTTPConfig):
        self.config = config
        self.base_url = f"http://{config.host}:{config.port}"
        self.auth = (config.user, config.password)
        
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            response = requests.get(
                f"{self.base_url}/",
                auth=self.auth,
                timeout=10,
                params={'query': 'SELECT 1'}
            )
            if response.status_code == 200:
                print(f"✅ 成功连接到ClickHouse HTTP接口: {self.config.host}:{self.config.port}")
                return True
            else:
                print(f"❌ ClickHouse HTTP响应错误: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ 连接ClickHouse HTTP接口失败: {str(e)}")
            return False
    
    def execute_query(self, query: str) -> List[List[str]]:
        """执行查询"""
        try:
            response = requests.get(
                f"{self.base_url}/",
                auth=self.auth,
                timeout=30,
                params={
                    'query': query,
                    'database': self.config.database
                }
            )
            
            if response.status_code == 200:
                result_text = response.text.strip()
                if not result_text:
                    return []
                
                # 解析结果
                lines = result_text.split('\n')
                result = []
                for line in lines:
                    if line.strip():
                        # ClickHouse HTTP接口返回制表符分隔的数据
                        row = line.split('\t')
                        result.append(row)
                return result
            else:
                print(f"❌ 查询失败: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            print(f"❌ 执行查询失败: {str(e)}")
            return []
    
    def get_all_tables(self) -> List[str]:
        """获取所有表名"""
        query = "SHOW TABLES"
        result = self.execute_query(query)
        tables = [row[0] for row in result if row]
        print(f"📊 发现 {len(tables)} 个表")
        return tables
    
    def analyze_table_compliance(self, tables: List[str]) -> Dict[str, List[str]]:
        """分析表名合规性"""
        compliant_tables = []
        non_compliant_tables = []
        
        for table in tables:
            if table.startswith('clickhouse_'):
                compliant_tables.append(table)
            else:
                non_compliant_tables.append(table)
        
        print(f"\n📋 表名合规性分析结果:")
        print(f"✅ 符合要求的表 ({len(compliant_tables)}个): {compliant_tables}")
        print(f"❌ 不符合要求的表 ({len(non_compliant_tables)}个): {non_compliant_tables}")
        
        return {
            'compliant': compliant_tables,
            'non_compliant': non_compliant_tables
        }
    
    def drop_table(self, table_name: str) -> bool:
        """删除单个表"""
        try:
            # 构造DROP TABLE语句
            drop_query = f"DROP TABLE IF EXISTS `{table_name}`"
            
            response = requests.post(
                f"{self.base_url}/",
                auth=self.auth,
                timeout=30,
                data=drop_query,
                params={'database': self.config.database}
            )
            
            if response.status_code == 200:
                return True
            else:
                print(f"❌ 删除表 {table_name} 失败: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ 删除表 {table_name} 异常: {str(e)}")
            return False
    
    def drop_non_compliant_tables(self, tables: List[str]) -> bool:
        """删除不符合要求的表"""
        if not tables:
            print("✅ 没有需要删除的表")
            return True
            
        print(f"\n🗑️ 准备删除 {len(tables)} 个不符合要求的表...")
        
        success_count = 0
        failed_tables = []
        
        for table in tables:
            print(f"🗑️ 正在删除表: {table}")
            if self.drop_table(table):
                print(f"✅ 成功删除表: {table}")
                success_count += 1
            else:
                failed_tables.append(table)
        
        print(f"\n📊 删除操作总结:")
        print(f"✅ 成功删除: {success_count} 个表")
        if failed_tables:
            print(f"❌ 删除失败: {len(failed_tables)} 个表: {failed_tables}")
            return False
        
        return True


async def main():
    """主函数"""
    print("🚀 开始ClickHouse数据库清理 (HTTP接口)...")
    print("=" * 60)
    
    # 创建配置和清理器
    config = ClickHouseHTTPConfig()
    cleaner = ClickHouseHTTPCleaner(config)
    
    try:
        # 1. 测试连接
        if not cleaner.test_connection():
            print("❌ 无法连接到ClickHouse HTTP接口，退出程序")
            return False
        
        # 2. 获取所有表
        all_tables = cleaner.get_all_tables()
        if not all_tables:
            print("📭 数据库中没有表")
            return True
        
        # 3. 分析表名合规性
        compliance_result = cleaner.analyze_table_compliance(all_tables)
        
        # 4. 删除不符合要求的表
        if compliance_result['non_compliant']:
            print(f"\n⚠️ 发现 {len(compliance_result['non_compliant'])} 个不符合要求的表")
            
            # 在脚本模式下自动确认删除
            success = cleaner.drop_non_compliant_tables(compliance_result['non_compliant'])
            if success:
                print("\n✅ 所有不符合要求的表已成功删除")
                
                # 验证删除结果
                remaining_tables = cleaner.get_all_tables()
                final_compliance = cleaner.analyze_table_compliance(remaining_tables)
                
                if not final_compliance['non_compliant']:
                    print("🎉 数据库表名现在100%符合要求!")
                else:
                    print(f"⚠️ 仍有 {len(final_compliance['non_compliant'])} 个表不符合要求")
            else:
                print("❌ 表删除过程中出现错误")
        else:
            print("✅ 所有表都符合命名要求")
        
        return True
        
    except Exception as e:
        print(f"❌ 程序执行出错: {str(e)}")
        return False
    
    finally:
        print("\n🏁 ClickHouse数据库清理完成")


if __name__ == "__main__":
    # 运行清理程序
    result = asyncio.run(main())
    sys.exit(0 if result else 1)