#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: validate_storage_architecture.py
Author: lianghuakaifa_v2 开发团队
Created: 2025-08-31
Version: v1.0

Description:
    四层存储架构配置验证和修复工具
    
    核心功能:
    - HOT层(Redis)配置验证和连接测试
    - WARM层(ClickHouse)配置验证和连接测试
    - COOL层(MySQL)配置验证和连接测试  
    - COLD层(MinIO)配置验证和连接测试
    - 配置一致性检查和自动修复
    - 存储架构健康度评估
"""

import asyncio
import logging
import sys
import json
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import traceback

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent))

try:
    import redis
    import mysql.connector
    import clickhouse_driver
    from minio import Minio
    from minio.error import S3Error
except ImportError as e:
    print(f"缺少必需的依赖: {e}")
    print("请安装: pip install redis mysql-connector-python clickhouse-driver minio")
    sys.exit(1)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class StorageConnectionResult:
    """存储连接结果"""
    def __init__(self, storage_type: str, success: bool, message: str, 
                 connection_time: Optional[float] = None, details: Optional[Dict] = None):
        self.storage_type = storage_type
        self.success = success
        self.message = message
        self.connection_time = connection_time
        self.details = details or {}
        self.timestamp = datetime.now()

class StorageArchitectureValidator:
    """四层存储架构验证器"""
    
    def __init__(self):
        self.config = {
            # HOT层 - Redis缓存
            "redis": {
                "host": "localhost",
                "port": 6379,
                "password": None,
                "db": 0,
                "description": "HOT层 - 高速缓存存储",
                "expected_latency": 10  # ms
            },
            # WARM层 - ClickHouse分析
            "clickhouse": {
                "host": "localhost",
                "port": 9000,  # TCP端口
                "user": "default",
                "password": "860721",
                "database": "lianghua_clickhouse",
                "description": "WARM层 - 分析型数据存储",
                "expected_latency": 100  # ms
            },
            # COOL层 - MySQL结构化
            "mysql": {
                "host": "localhost", 
                "port": 3306,
                "user": "root",
                "password": "860721",
                "database": "lianghua_mysql",
                "description": "COOL层 - 结构化数据存储",
                "expected_latency": 500  # ms
            },
            # COLD层 - MinIO对象存储
            "minio": {
                "host": "localhost",
                "port": 9001,
                "access_key": "lianghua_minio",
                "secret_key": "liuyan860721",
                "bucket": "lianghua-minio",
                "description": "COLD层 - 对象存储",
                "expected_latency": 2000  # ms
            }
        }
        
        self.validation_results: List[StorageConnectionResult] = []
        
    async def validate_all_storages(self) -> Dict[str, Any]:
        """验证所有存储层"""
        logger.info("🔍 开始四层存储架构验证")
        
        validation_summary = {
            "timestamp": datetime.now().isoformat(),
            "overall_success": True,
            "layer_results": {},
            "performance_metrics": {},
            "recommendations": []
        }
        
        # 按存储层级顺序验证
        storage_order = ["redis", "clickhouse", "mysql", "minio"]
        
        for storage_type in storage_order:
            logger.info(f"验证 {storage_type.upper()} 存储层...")
            result = await self._validate_storage_layer(storage_type)
            
            self.validation_results.append(result)
            validation_summary["layer_results"][storage_type] = {
                "success": result.success,
                "message": result.message,
                "connection_time": result.connection_time,
                "details": result.details
            }
            
            if not result.success:
                validation_summary["overall_success"] = False
                
        # 生成性能指标
        validation_summary["performance_metrics"] = self._generate_performance_metrics()
        
        # 生成建议
        validation_summary["recommendations"] = self._generate_recommendations()
        
        return validation_summary
        
    async def _validate_storage_layer(self, storage_type: str) -> StorageConnectionResult:
        """验证单个存储层"""
        config = self.config[storage_type]
        start_time = asyncio.get_event_loop().time()
        
        try:
            if storage_type == "redis":
                result = await self._validate_redis(config)
            elif storage_type == "clickhouse":
                result = await self._validate_clickhouse(config)
            elif storage_type == "mysql":
                result = await self._validate_mysql(config)
            elif storage_type == "minio":
                result = await self._validate_minio(config)
            else:
                result = StorageConnectionResult(
                    storage_type, False, f"未知存储类型: {storage_type}"
                )
                
            connection_time = (asyncio.get_event_loop().time() - start_time) * 1000
            result.connection_time = connection_time
            
            # 检查性能是否符合预期
            expected_latency = config.get("expected_latency", 1000)
            if connection_time > expected_latency:
                result.details["performance_warning"] = f"连接时间({connection_time:.1f}ms)超过预期({expected_latency}ms)"
                
            return result
            
        except Exception as e:
            connection_time = (asyncio.get_event_loop().time() - start_time) * 1000
            logger.error(f"{storage_type}验证异常: {e}")
            
            return StorageConnectionResult(
                storage_type, False, f"验证异常: {str(e)}", 
                connection_time, {"exception": str(e), "traceback": traceback.format_exc()}
            )
    
    async def _validate_redis(self, config: Dict) -> StorageConnectionResult:
        """验证Redis连接"""
        try:
            redis_client = redis.Redis(
                host=config["host"],
                port=config["port"],
                password=config["password"],
                db=config["db"],
                decode_responses=True
            )
            
            # 测试连接
            redis_client.ping()
            
            # 获取Redis信息
            info = redis_client.info()
            
            details = {
                "version": info.get("redis_version"),
                "memory_used": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
                "uptime": info.get("uptime_in_seconds")
            }
            
            # 测试读写
            test_key = "lianghua:test:validation"
            redis_client.set(test_key, "test_value", ex=60)
            test_value = redis_client.get(test_key)
            redis_client.delete(test_key)
            
            if test_value != "test_value":
                return StorageConnectionResult(
                    "redis", False, "Redis读写测试失败", details=details
                )
                
            return StorageConnectionResult(
                "redis", True, "Redis连接成功", details=details
            )
            
        except Exception as e:
            return StorageConnectionResult(
                "redis", False, f"Redis连接失败: {str(e)}"
            )
    
    async def _validate_clickhouse(self, config: Dict) -> StorageConnectionResult:
        """验证ClickHouse连接"""
        try:
            # 使用TCP客户端
            client = clickhouse_driver.Client(
                host=config["host"],
                port=config["port"],
                user=config["user"],
                password=config["password"],
                database=config["database"]
            )
            
            # 测试连接
            result = client.execute("SELECT version()")
            version = result[0][0] if result else "未知"
            
            # 获取数据库信息
            databases = client.execute("SHOW DATABASES")
            
            # 检查项目数据库是否存在
            db_exists = any(db[0] == config["database"] for db in databases)
            
            details = {
                "version": version,
                "database_exists": db_exists,
                "available_databases": [db[0] for db in databases]
            }
            
            if not db_exists:
                return StorageConnectionResult(
                    "clickhouse", False, 
                    f"数据库 {config['database']} 不存在", 
                    details=details
                )
            
            # 测试查询
            tables = client.execute(f"SHOW TABLES FROM {config['database']}")
            details["table_count"] = len(tables)
            details["tables"] = [table[0] for table in tables]
            
            return StorageConnectionResult(
                "clickhouse", True, "ClickHouse连接成功", details=details
            )
            
        except Exception as e:
            return StorageConnectionResult(
                "clickhouse", False, f"ClickHouse连接失败: {str(e)}"
            )
    
    async def _validate_mysql(self, config: Dict) -> StorageConnectionResult:
        """验证MySQL连接"""
        try:
            connection = mysql.connector.connect(
                host=config["host"],
                port=config["port"],
                user=config["user"],
                password=config["password"],
                database=config["database"]
            )
            
            cursor = connection.cursor()
            
            # 获取MySQL版本
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()[0]
            
            # 获取数据库信息
            cursor.execute("SHOW DATABASES")
            databases = [db[0] for db in cursor.fetchall()]
            
            # 检查项目数据库是否存在
            db_exists = config["database"] in databases
            
            details = {
                "version": version,
                "database_exists": db_exists,
                "available_databases": databases
            }
            
            if db_exists:
                # 获取表信息
                cursor.execute(f"USE {config['database']}")
                cursor.execute("SHOW TABLES")
                tables = [table[0] for table in cursor.fetchall()]
                details["table_count"] = len(tables)
                details["tables"] = tables
            
            cursor.close()
            connection.close()
            
            return StorageConnectionResult(
                "mysql", True, "MySQL连接成功", details=details
            )
            
        except Exception as e:
            return StorageConnectionResult(
                "mysql", False, f"MySQL连接失败: {str(e)}"
            )
    
    async def _validate_minio(self, config: Dict) -> StorageConnectionResult:
        """验证MinIO连接"""
        try:
            client = Minio(
                f"{config['host']}:{config['port']}",
                access_key=config["access_key"],
                secret_key=config["secret_key"],
                secure=False
            )
            
            # 测试连接和权限
            bucket_name = config["bucket"]
            
            # 检查bucket是否存在
            bucket_exists = client.bucket_exists(bucket_name)
            
            details = {
                "bucket_exists": bucket_exists,
                "bucket_name": bucket_name
            }
            
            if bucket_exists:
                # 获取bucket信息
                objects = list(client.list_objects(bucket_name, max_keys=10))
                details["object_count"] = len(objects)
                details["sample_objects"] = [obj.object_name for obj in objects[:5]]
                
                # 测试上传下载
                test_object = "lianghua/test/validation.txt"
                test_content = b"Storage validation test"
                
                try:
                    # 上传测试
                    from io import BytesIO
                    client.put_object(
                        bucket_name, test_object, 
                        BytesIO(test_content), len(test_content)
                    )
                    
                    # 下载测试
                    response = client.get_object(bucket_name, test_object)
                    downloaded_content = response.read()
                    response.close()
                    
                    # 清理测试文件
                    client.remove_object(bucket_name, test_object)
                    
                    if downloaded_content != test_content:
                        details["test_error"] = "上传下载内容不匹配"
                        return StorageConnectionResult(
                            "minio", False, "MinIO读写测试失败", details=details
                        )
                        
                except S3Error as e:
                    details["test_error"] = str(e)
                    return StorageConnectionResult(
                        "minio", False, f"MinIO读写测试失败: {e}", details=details
                    )
            else:
                return StorageConnectionResult(
                    "minio", False, f"Bucket {bucket_name} 不存在", details=details
                )
            
            return StorageConnectionResult(
                "minio", True, "MinIO连接成功", details=details
            )
            
        except Exception as e:
            return StorageConnectionResult(
                "minio", False, f"MinIO连接失败: {str(e)}"
            )
    
    def _generate_performance_metrics(self) -> Dict[str, Any]:
        """生成性能指标"""
        metrics = {}
        
        for result in self.validation_results:
            if result.connection_time:
                expected = self.config[result.storage_type].get("expected_latency", 1000)
                metrics[result.storage_type] = {
                    "actual_latency": result.connection_time,
                    "expected_latency": expected,
                    "performance_ratio": result.connection_time / expected,
                    "status": "good" if result.connection_time <= expected else "warning"
                }
        
        return metrics
    
    def _generate_recommendations(self) -> List[str]:
        """生成优化建议"""
        recommendations = []
        
        for result in self.validation_results:
            if not result.success:
                if result.storage_type == "redis":
                    recommendations.append("启动Redis服务: redis-server")
                elif result.storage_type == "clickhouse":
                    recommendations.append("启动ClickHouse服务: wsl --exec sudo service clickhouse-server start")
                elif result.storage_type == "mysql":
                    recommendations.append("启动MySQL服务或检查连接配置")
                elif result.storage_type == "minio":
                    recommendations.append("启动MinIO服务或创建存储桶")
            else:
                # 性能优化建议
                if result.connection_time:
                    expected = self.config[result.storage_type].get("expected_latency", 1000)
                    if result.connection_time > expected * 1.5:
                        recommendations.append(f"优化{result.storage_type}性能，当前延迟{result.connection_time:.1f}ms")
        
        return recommendations
    
    def print_validation_report(self, validation_summary: Dict[str, Any]) -> None:
        """打印验证报告"""
        print("\n" + "="*80)
        print("🏗️  四层存储架构验证报告")
        print("="*80)
        print(f"验证时间: {validation_summary['timestamp']}")
        print(f"总体状态: {'✅ 通过' if validation_summary['overall_success'] else '❌ 失败'}")
        print()
        
        # 存储层结果
        print("📊 存储层验证结果:")
        for storage_type, result in validation_summary['layer_results'].items():
            config = self.config[storage_type]
            status = "✅" if result['success'] else "❌"
            latency = f" ({result['connection_time']:.1f}ms)" if result['connection_time'] else ""
            
            print(f"  {status} {storage_type.upper():<12} - {config['description']}{latency}")
            print(f"     {result['message']}")
            
            if result['details']:
                for key, value in result['details'].items():
                    if key not in ['exception', 'traceback']:
                        print(f"     {key}: {value}")
            print()
        
        # 性能指标
        if validation_summary['performance_metrics']:
            print("⚡ 性能指标:")
            for storage, metrics in validation_summary['performance_metrics'].items():
                ratio = metrics['performance_ratio']
                status_icon = "🟢" if ratio <= 1 else "🟡" if ratio <= 2 else "🔴"
                print(f"  {status_icon} {storage.upper()}: {metrics['actual_latency']:.1f}ms "
                      f"(预期: {metrics['expected_latency']}ms, 比率: {ratio:.1f}x)")
            print()
        
        # 建议
        if validation_summary['recommendations']:
            print("💡 优化建议:")
            for i, recommendation in enumerate(validation_summary['recommendations'], 1):
                print(f"  {i}. {recommendation}")
            print()
        
        print("="*80)

async def main():
    """主函数"""
    print("🚀 启动四层存储架构验证器")
    
    validator = StorageArchitectureValidator()
    
    try:
        # 执行验证
        validation_summary = await validator.validate_all_storages()
        
        # 打印报告
        validator.print_validation_report(validation_summary)
        
        # 保存报告
        report_file = Path(__file__).parent / "storage_validation_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(validation_summary, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"📋 详细报告已保存至: {report_file}")
        
        # 返回适当的退出码
        exit_code = 0 if validation_summary['overall_success'] else 1
        sys.exit(exit_code)
        
    except Exception as e:
        logger.error(f"验证过程异常: {e}")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())