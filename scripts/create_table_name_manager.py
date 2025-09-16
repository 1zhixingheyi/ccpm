#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
表名管理工具类
基于多专家决策系统建议，实现统一的表名管理规范

Author: lianghuakaifa_v2 多专家决策系统
Created: 2025-09-02
Purpose: 统一管理带前缀的数据库表名规范
"""

from typing import Dict, Tuple, List, Optional
from enum import Enum
import re
from dataclasses import dataclass

class StorageType(Enum):
    """存储类型枚举"""
    MYSQL = "mysql"
    CLICKHOUSE = "clickhouse" 
    REDIS = "redis"
    ELASTICSEARCH = "elasticsearch"
    MINIO = "minio"

@dataclass
class TableInfo:
    """表信息数据类"""
    storage_type: str
    business_name: str
    full_name: str
    description: str = ""
    
class TableNameManager:
    """
    表名管理器
    统一管理四层存储架构中的表名规范
    
    规范: {storage_type}_{business_domain}_{data_type}
    示例: mysql_stock_holder_trade, clickhouse_stock_announcements
    """
    
    # 存储类型前缀映射
    STORAGE_PREFIXES: Dict[str, str] = {
        'mysql': 'mysql_',
        'clickhouse': 'clickhouse_', 
        'redis': 'redis_',
        'elasticsearch': 'elasticsearch_',
        'minio': 'minio_'
    }
    
    # 业务域分类
    BUSINESS_DOMAINS = {
        'stock': ['holder_trade', 'announcements', 'dividend', 'suspend', 'margin'],
        'futures': ['basic', 'daily', 'continuous'],
        'bonds': ['yield', 'info', 'trading'],
        'forex': ['rates', 'daily'],
        'fund': ['nav', 'info', 'portfolio'],
        'institution': ['ratings', 'research'],
        'market': ['top_list', 'index', 'sector']
    }
    
    def __init__(self):
        """初始化表名管理器"""
        self.registered_tables: Dict[str, TableInfo] = {}
        self._load_existing_tables()
    
    def _load_existing_tables(self):
        """加载现有表定义"""
        # 基于已创建的表结构定义
        existing_tables = [
            ("mysql", "stock_holder_trade", "股东增减持数据表"),
            ("clickhouse", "stock_holder_trade", "股东增减持数据表"),
            ("mysql", "stock_announcements", "股票公告数据表"),
            ("clickhouse", "stock_announcements", "股票公告数据表"),
            ("mysql", "stock_dividend", "股票分红送股数据表"),
            ("clickhouse", "stock_dividend", "股票分红送股数据表"),
            ("mysql", "stock_suspend", "股票停复牌信息表"),
            ("clickhouse", "stock_suspend", "股票停复牌信息表"),
            ("mysql", "stock_margin", "融资融券数据表"),
            ("clickhouse", "stock_margin", "融资融券数据表"),
            ("mysql", "futures_basic", "期货基础信息表"),
            ("clickhouse", "futures_basic", "期货基础信息表"),
            ("mysql", "bonds_yield", "债券收益率数据表"),
            ("clickhouse", "bonds_yield", "债券收益率数据表"),
            ("mysql", "forex_rates", "外汇汇率数据表"),
            ("clickhouse", "forex_rates", "外汇汇率数据表"),
            ("mysql", "fund_nav", "基金净值数据表"),
            ("clickhouse", "fund_nav", "基金净值数据表"),
            ("mysql", "institutional_ratings", "机构评级数据表"),
            ("clickhouse", "institutional_ratings", "机构评级数据表"),
            ("mysql", "top_list", "龙虎榜数据表"),
            ("clickhouse", "top_list", "龙虎榜数据表"),
        ]
        
        for storage_type, business_name, description in existing_tables:
            full_name = self.get_table_name(storage_type, business_name)
            table_info = TableInfo(
                storage_type=storage_type,
                business_name=business_name, 
                full_name=full_name,
                description=description
            )
            self.registered_tables[full_name] = table_info
    
    @classmethod
    def get_table_name(cls, storage_type: str, business_name: str) -> str:
        """
        获取标准表名
        
        Args:
            storage_type: 存储类型 (mysql, clickhouse, redis, etc.)
            business_name: 业务名称 (stock_holder_trade, futures_basic, etc.)
            
        Returns:
            标准表名 (mysql_stock_holder_trade)
        """
        if storage_type not in cls.STORAGE_PREFIXES:
            raise ValueError(f"不支持的存储类型: {storage_type}")
            
        prefix = cls.STORAGE_PREFIXES[storage_type]
        return f"{prefix}{business_name}"
    
    @classmethod 
    def parse_table_name(cls, table_name: str) -> Tuple[str, str]:
        """
        解析表名获取存储类型和业务名称
        
        Args:
            table_name: 完整表名
            
        Returns:
            (storage_type, business_name) 元组
        """
        for storage_type, prefix in cls.STORAGE_PREFIXES.items():
            if table_name.startswith(prefix):
                business_name = table_name[len(prefix):]
                return storage_type, business_name
                
        return 'unknown', table_name
    
    def register_table(self, storage_type: str, business_name: str, description: str = "") -> str:
        """
        注册新表
        
        Args:
            storage_type: 存储类型
            business_name: 业务名称  
            description: 表描述
            
        Returns:
            生成的完整表名
        """
        full_name = self.get_table_name(storage_type, business_name)
        
        table_info = TableInfo(
            storage_type=storage_type,
            business_name=business_name,
            full_name=full_name, 
            description=description
        )
        
        self.registered_tables[full_name] = table_info
        return full_name
    
    def get_paired_tables(self, business_name: str) -> Dict[str, str]:
        """
        获取同一业务的配对表 (MySQL + ClickHouse)
        
        Args:
            business_name: 业务名称
            
        Returns:
            配对表字典 {'mysql': 'mysql_xxx', 'clickhouse': 'clickhouse_xxx'}
        """
        paired_tables = {}
        
        for storage_type in ['mysql', 'clickhouse']:
            table_name = self.get_table_name(storage_type, business_name)
            if table_name in self.registered_tables:
                paired_tables[storage_type] = table_name
                
        return paired_tables
    
    def validate_table_name(self, table_name: str) -> Tuple[bool, str]:
        """
        验证表名是否符合规范
        
        Args:
            table_name: 表名
            
        Returns:
            (是否有效, 错误信息)
        """
        if not table_name:
            return False, "表名不能为空"
            
        # 检查前缀
        storage_type, business_name = self.parse_table_name(table_name)
        if storage_type == 'unknown':
            return False, f"表名缺少有效的存储类型前缀: {list(self.STORAGE_PREFIXES.keys())}"
            
        # 检查业务名称格式
        if not re.match(r'^[a-z][a-z0-9_]*[a-z0-9]$', business_name):
            return False, "业务名称必须是小写字母、数字和下划线的组合，以字母开头"
            
        # 检查长度
        if len(table_name) > 64:
            return False, "表名长度不能超过64个字符"
            
        return True, ""
    
    def get_all_tables(self, storage_type: Optional[str] = None) -> List[TableInfo]:
        """
        获取所有表信息
        
        Args:
            storage_type: 可选的存储类型过滤
            
        Returns:
            表信息列表
        """
        tables = list(self.registered_tables.values())
        
        if storage_type:
            tables = [t for t in tables if t.storage_type == storage_type]
            
        return sorted(tables, key=lambda x: x.full_name)
    
    def get_business_domains(self) -> Dict[str, List[str]]:
        """获取业务域分类"""
        return self.BUSINESS_DOMAINS.copy()
    
    def generate_create_sql_mapping(self) -> Dict[str, List[str]]:
        """
        生成SQL创建脚本的映射关系
        
        Returns:
            按存储类型分组的表名列表
        """
        mapping = {}
        
        for storage_type in self.STORAGE_PREFIXES.keys():
            tables = [t.full_name for t in self.get_all_tables(storage_type)]
            if tables:
                mapping[storage_type] = tables
                
        return mapping
    
    def get_table_statistics(self) -> Dict[str, int]:
        """
        获取表统计信息
        
        Returns:
            统计信息字典
        """
        stats = {
            'total_tables': len(self.registered_tables),
            'mysql_tables': len(self.get_all_tables('mysql')),
            'clickhouse_tables': len(self.get_all_tables('clickhouse')),
            'redis_tables': len(self.get_all_tables('redis')),
            'unique_business_names': len(set(t.business_name for t in self.registered_tables.values()))
        }
        
        return stats

def demonstrate_table_name_manager():
    """演示表名管理器的使用"""
    print("🗄️  表名管理器演示")
    print("=" * 50)
    
    # 初始化管理器
    manager = TableNameManager()
    
    # 显示统计信息
    stats = manager.get_table_statistics()
    print(f"📊 表统计信息:")
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    print("\n📋 现有表列表:")
    for table in manager.get_all_tables():
        print(f"   ✅ {table.full_name} - {table.description}")
    
    # 演示表名解析
    print("\n🔍 表名解析演示:")
    test_tables = [
        "mysql_stock_holder_trade",
        "clickhouse_futures_basic", 
        "redis_realtime_quotes",
        "invalid_table"
    ]
    
    for table_name in test_tables:
        storage_type, business_name = manager.parse_table_name(table_name)
        valid, error = manager.validate_table_name(table_name)
        status = "✅" if valid else "❌"
        print(f"   {status} {table_name} -> {storage_type} / {business_name}")
        if not valid:
            print(f"      错误: {error}")
    
    # 演示配对表查询
    print("\n🔗 配对表查询:")
    business_names = ["stock_holder_trade", "futures_basic", "bonds_yield"]
    for business_name in business_names:
        paired = manager.get_paired_tables(business_name)
        print(f"   📊 {business_name}:")
        for storage_type, table_name in paired.items():
            print(f"      {storage_type}: {table_name}")

if __name__ == "__main__":
    demonstrate_table_name_manager()