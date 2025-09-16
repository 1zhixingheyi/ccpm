#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
环境变量配置验证脚本
================

验证四层存储架构的环境变量配置是否正常工作

核心功能:
- 验证Redis配置加载 (HOT层)
- 验证ClickHouse配置加载 (WARM层) - HTTP优先
- 验证MySQL配置加载 (COOL层)  
- 验证MinIO配置加载 (COLD层)
- 验证统一配置管理器环境变量读取
- 验证配置源追踪和日志记录

Author: 量化交易系统开发团队
Created: 2025-09-02
"""

import asyncio
import os
import sys
import logging
from pathlib import Path
from typing import Dict, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_environment_variables_setup():
    """测试环境变量设置"""
    logger.info("🔧 验证环境变量配置...")
    
    # 预期的环境变量列表
    expected_vars = {
        'REDIS_HOST': 'localhost',
        'REDIS_PORT': '6379',
        'REDIS_PASSWORD': '',  # 可选
        
        'CLICKHOUSE_HOST': '127.0.0.1', 
        'CLICKHOUSE_PORT': '8123',  # HTTP端口默认
        'CLICKHOUSE_TCP_PORT': '9000',  # TCP端口备用
        'CLICKHOUSE_USER': 'default',
        'CLICKHOUSE_PASSWORD': '860721',
        'CLICKHOUSE_DATABASE': 'lianghua_clickhouse',
        
        'MYSQL_HOST': 'localhost',
        'MYSQL_PORT': '3306',
        'MYSQL_USER': 'root',
        'MYSQL_PASSWORD': '860721',
        'MYSQL_DATABASE': 'lianghua_mysql',
        
        'MINIO_HOST': 'localhost',
        'MINIO_PORT': '9000',  # MinIO实际API端口
        'MINIO_ACCESS_KEY': 'lianghua_minio',
        'MINIO_SECRET_KEY': 'liuyan860721',
        'MINIO_BUCKET': 'lianghua-minio'
    }
    
    results = {}
    for var, default_val in expected_vars.items():
        env_val = os.getenv(var)
        if env_val:
            results[var] = f"✅ 环境变量设置: {env_val}"
        else:
            results[var] = f"⚠️  使用默认值: {default_val}"
    
    # 输出结果
    logger.info("\n📊 环境变量配置状态:")
    for var, status in results.items():
        logger.info(f"  {var}: {status}")
    
    return results

def test_unified_storage_config():
    """测试统一存储管理器配置加载"""
    try:
        from L_STORAGE.managers.unified_storage_manager import StorageConfig
        
        logger.info("🔧 测试统一存储管理器配置加载...")
        
        # 创建配置实例
        config = StorageConfig()
        
        logger.info("✅ 统一存储管理器配置加载成功")
        
        # 验证配置值
        config_values = {
            'Redis': f"{config.redis_host}:{config.redis_port}",
            'ClickHouse': f"{config.clickhouse_host}:{config.clickhouse_port}",
            'MySQL': f"{config.mysql_host}:{config.mysql_port}/{config.mysql_database}",
            'MinIO': f"{config.minio_host}:{config.minio_port}"
        }
        
        logger.info("\n📊 统一存储管理器配置值:")
        for service, config_str in config_values.items():
            logger.info(f"  {service}: {config_str}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 统一存储管理器配置加载失败: {e}")
        return False

def test_configuration_manager():
    """测试统一配置管理器"""
    try:
        from config.configuration_manager import UnifiedConfigAdapter
        
        logger.info("🔧 测试统一配置管理器...")
        
        adapter = UnifiedConfigAdapter()
        
        # 测试各存储层配置
        redis_config = adapter._get_storage_env_fallback_config("redis")
        clickhouse_config = adapter._get_storage_env_fallback_config("clickhouse")
        mysql_config = adapter._get_storage_env_fallback_config("mysql")
        minio_config = adapter._get_storage_env_fallback_config("minio")
        
        logger.info("✅ 统一配置管理器测试成功")
        
        # 验证ClickHouse HTTP端口优先
        if clickhouse_config.get('port') == 8123:
            logger.info("✅ ClickHouse HTTP端口8123优先配置正确")
        else:
            logger.warning(f"⚠️  ClickHouse端口配置: {clickhouse_config.get('port')}")
        
        # 验证MinIO端口避免冲突
        if minio_config.get('port') == 9001:
            logger.info("✅ MinIO端口9001避免冲突配置正确")
        else:
            logger.warning(f"⚠️  MinIO端口配置: {minio_config.get('port')}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 统一配置管理器测试失败: {e}")
        return False

async def test_storage_manager_connections():
    """测试存储管理器连接 (使用环境变量)"""
    try:
        from L_STORAGE.managers.unified_storage_manager import UnifiedStorageManager
        
        logger.info("🔧 测试存储管理器连接 (环境变量配置)...")
        
        # 创建存储管理器
        manager = UnifiedStorageManager()
        
        # 尝试连接
        connected = await manager.connect_all()
        
        if connected:
            logger.info("✅ 存储管理器连接成功 (使用环境变量配置)")
            
            # 获取连接状态
            stats = manager.get_storage_stats()
            connectivity = stats.get('layer_connectivity', {})
            
            logger.info("\n📊 存储层连接状态:")
            for layer, status in connectivity.items():
                status_icon = "✅" if status else "❌"
                logger.info(f"  {layer}层: {status_icon}")
            
        else:
            logger.warning("⚠️  存储管理器部分连接失败")
        
        # 清理连接
        await manager.disconnect_all()
        
        return connected
        
    except Exception as e:
        logger.error(f"❌ 存储管理器连接测试失败: {e}")
        return False

def test_clickhouse_priority():
    """验证ClickHouse HTTP优先配置"""
    try:
        from L_STORAGE.managers.unified_storage_manager import CLICKHOUSE_CONNECT_AVAILABLE
        
        logger.info("🔧 验证ClickHouse驱动优先级...")
        
        if CLICKHOUSE_CONNECT_AVAILABLE:
            logger.info("✅ clickhouse-connect (HTTP) 优先 - 兼容性更好")
        else:
            logger.info("⚠️  回退到clickhouse-driver (TCP) - 性能优先")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ ClickHouse驱动检查失败: {e}")
        return False

def generate_environment_template():
    """生成环境变量模板文件"""
    template_content = """# 量化交易系统四层存储环境变量配置
# ================================================

# Redis配置 (HOT层 - 高速缓存)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
# REDIS_PASSWORD=  # 可选，无密码时留空

# ClickHouse配置 (WARM层 - 分析数据)
# HTTP端口8123优先 (兼容性更好)
CLICKHOUSE_HOST=127.0.0.1
CLICKHOUSE_PORT=8123
CLICKHOUSE_TCP_PORT=9000
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721
CLICKHOUSE_DATABASE=lianghua_clickhouse

# MySQL配置 (COOL层 - 结构化数据)
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=860721
MYSQL_DATABASE=lianghua_mysql

# MinIO配置 (COLD层 - 对象存储)
# 使用9001端口避免与ClickHouse TCP冲突
MINIO_HOST=localhost
MINIO_PORT=9001
MINIO_ACCESS_KEY=lianghua_minio
MINIO_SECRET_KEY=liuyan860721
MINIO_BUCKET=lianghua-minio

# 使用说明:
# 1. 复制此文件为 .env 
# 2. 根据实际环境修改配置
# 3. 敏感信息请使用环境变量设置
"""
    
    template_path = project_root / ".env.template"
    with open(template_path, 'w', encoding='utf-8') as f:
        f.write(template_content)
    
    logger.info(f"📝 环境变量模板已生成: {template_path}")
    return str(template_path)

async def main():
    """主验证函数"""
    logger.info("开始环境变量配置验证...")
    logger.info("=" * 60)
    
    results = []
    
    # 1. 环境变量设置验证
    env_results = test_environment_variables_setup()
    results.append(("环境变量设置", bool(env_results)))
    
    # 2. 统一存储管理器配置验证
    storage_config_ok = test_unified_storage_config()
    results.append(("统一存储管理器配置", storage_config_ok))
    
    # 3. 统一配置管理器验证
    config_manager_ok = test_configuration_manager()
    results.append(("统一配置管理器", config_manager_ok))
    
    # 4. ClickHouse驱动优先级验证
    clickhouse_priority_ok = test_clickhouse_priority()
    results.append(("ClickHouse驱动优先级", clickhouse_priority_ok))
    
    # 5. 存储管理器连接验证
    connection_ok = await test_storage_manager_connections()
    results.append(("存储管理器连接", connection_ok))
    
    # 6. 生成环境变量模板
    template_path = generate_environment_template()
    results.append(("环境变量模板生成", bool(template_path)))
    
    # 输出总结
    logger.info("\n" + "=" * 60)
    logger.info("📋 环境变量配置验证总结:")
    
    all_passed = True
    for test_name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        logger.info(f"  {test_name}: {status}")
        if not passed:
            all_passed = False
    
    if all_passed:
        logger.info("\n🎉 所有环境变量配置验证通过!")
        logger.info("📋 建议:")
        logger.info("  1. 使用 .env.template 创建你的 .env 文件")
        logger.info("  2. 在生产环境中设置对应的环境变量")
        logger.info("  3. 优先使用ClickHouse HTTP端口8123 (兼容性更好)")
        logger.info("  4. MinIO使用端口9001避免与ClickHouse冲突")
    else:
        logger.error("\n❌ 部分环境变量配置验证失败!")
        logger.error("请检查配置并修复问题后重新验证")
    
    logger.info("=" * 60)
    
    return all_passed

if __name__ == "__main__":
    asyncio.run(main())
