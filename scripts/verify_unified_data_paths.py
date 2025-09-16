#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一数据目录验证脚本
==================

文件版本: v1.0
创建时间: 2025-08-30
作者: Claude-Sonnet4
用途: 验证数据库数据目录统一配置
依赖: pathlib, json
状态: Production Ready
"""

import json
from pathlib import Path
import sys

# 项目配置导入
sys.path.append(str(Path(__file__).parent.parent))

try:
    from config.database_configs import ProductionDatabaseConfig
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False


def verify_data_directories():
    """验证统一数据目录配置"""
    
    print("🗄️ 数据库统一目录验证")
    print("=" * 50)
    
    if not CONFIG_AVAILABLE:
        print("❌ 配置文件不可用")
        return False
    
    # 标准目录配置
    standard_paths = {
        'Redis': r'E:\Database\databases\redis',
        'MySQL': r'E:\Database\databases\mysql', 
        'ClickHouse': r'E:\Database\databases\clickhouse',
        'MinIO': r'E:\Database\databases\minio'
    }
    
    all_correct = True
    
    # 验证Redis配置
    redis_config = ProductionDatabaseConfig.get_redis_config()
    redis_path = redis_config.get('data_path', '')
    expected = standard_paths['Redis']
    if redis_path == expected:
        print(f"✅ Redis数据目录: {redis_path}")
    else:
        print(f"❌ Redis数据目录不匹配:")
        print(f"   配置: {redis_path}")
        print(f"   标准: {expected}")
        all_correct = False
    
    # 验证MySQL配置
    mysql_config = ProductionDatabaseConfig.get_mysql_config()
    mysql_path = mysql_config.get('data_path', '')
    expected = standard_paths['MySQL']
    if mysql_path == expected:
        print(f"✅ MySQL数据目录: {mysql_path}")
    else:
        print(f"❌ MySQL数据目录不匹配:")
        print(f"   配置: {mysql_path}")
        print(f"   标准: {expected}")
        all_correct = False
    
    # 验证ClickHouse配置
    clickhouse_config = ProductionDatabaseConfig.get_clickhouse_config()
    clickhouse_path = clickhouse_config.get('data_path', '')
    wsl_path = clickhouse_config.get('wsl_path', '')
    expected = standard_paths['ClickHouse']
    if clickhouse_path == expected:
        print(f"✅ ClickHouse数据目录: {clickhouse_path}")
        print(f"   WSL映射路径: {wsl_path}")
    else:
        print(f"❌ ClickHouse数据目录不匹配:")
        print(f"   配置: {clickhouse_path}")
        print(f"   标准: {expected}")
        all_correct = False
    
    # 验证MinIO配置
    minio_config = ProductionDatabaseConfig.get_minio_config()
    minio_path = minio_config.get('data_path', '')
    expected = standard_paths['MinIO']
    if minio_path == expected:
        print(f"✅ MinIO数据目录: {minio_path}")
    else:
        print(f"❌ MinIO数据目录不匹配:")
        print(f"   配置: {minio_path}")
        print(f"   标准: {expected}")
        all_correct = False
    
    print("\n📁 目录存在性检查:")
    for db_name, path in standard_paths.items():
        path_obj = Path(path)
        if path_obj.exists():
            print(f"✅ {db_name}目录存在: {path}")
        else:
            print(f"⚠️ {db_name}目录不存在: {path} (将自动创建)")
            try:
                path_obj.mkdir(parents=True, exist_ok=True)
                print(f"   ✅ 已创建目录: {path}")
            except Exception as e:
                print(f"   ❌ 创建失败: {e}")
                all_correct = False
    
    print(f"\n📋 统一配置验证结果:")
    if all_correct:
        print("🎉 所有数据库目录配置符合统一标准！")
        print("📦 四层存储架构目录结构:")
        print("   🔥 HOT层 (Redis): E:\\Database\\databases\\redis")
        print("   🌡️ WARM层 (ClickHouse): E:\\Database\\databases\\clickhouse") 
        print("   ❄️ COOL层 (MySQL): E:\\Database\\databases\\mysql")
        print("   🧊 COLD层 (MinIO): E:\\Database\\databases\\minio")
    else:
        print("⚠️ 发现配置不一致问题，请检查上述错误")
    
    return all_correct


if __name__ == "__main__":
    verify_data_directories()