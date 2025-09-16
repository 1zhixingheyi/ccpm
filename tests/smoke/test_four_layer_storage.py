#!/usr/bin/env python3
"""四层存储架构连接测试"""

import asyncio
import json
import time
from datetime import datetime
from typing import Dict, Any

# 存储层导入
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

try:
    import mysql.connector
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False

try:
    from minio import Minio
    MINIO_AVAILABLE = True
except ImportError:
    MINIO_AVAILABLE = False

CLICKHOUSE_TCP_AVAILABLE = False
CLICKHOUSE_HTTP_AVAILABLE = False
try:
    from clickhouse_driver import Client as ClickHouseClient  # TCP 客户端
    CLICKHOUSE_TCP_AVAILABLE = True
except ImportError:
    CLICKHOUSE_TCP_AVAILABLE = False
try:
    import clickhouse_connect  # HTTP 客户端
    CLICKHOUSE_HTTP_AVAILABLE = True
except ImportError:
    CLICKHOUSE_HTTP_AVAILABLE = False

# 项目配置
try:
    from config.configuration_manager import (
        get_redis_config, get_mysql_config, 
        get_clickhouse_config, get_minio_config
    )
    CONFIG_AVAILABLE = True
except ImportError:
    CONFIG_AVAILABLE = False

class FourLayerStorageTest:
    """四层存储架构测试"""
    
    def __init__(self):
        self.results = {
            "hot": {"name": "Redis HOT层", "status": "未测试", "latency": None, "details": ""},
            "warm": {"name": "ClickHouse WARM层", "status": "未测试", "latency": None, "details": ""},
            "cool": {"name": "MySQL COOL层", "status": "未测试", "latency": None, "details": ""},
            "cold": {"name": "MinIO COLD层", "status": "未测试", "latency": None, "details": ""}
        }
    
    def test_redis_connection(self):
        """测试Redis HOT层连接"""
        print("🔥 测试Redis HOT层连接...")
        
        if not REDIS_AVAILABLE:
            self.results["hot"]["status"] = "依赖缺失"
            self.results["hot"]["details"] = "redis库未安装"
            print("❌ Redis库未安装")
            return False
        
        try:
            if CONFIG_AVAILABLE:
                config = get_redis_config()
            else:
                config = {
                    "host": "localhost",
                    "port": 6379,
                    "db": 0,
                    "decode_responses": True
                }
            
            # 创建Redis客户端
            client = redis.Redis(
                host=config.get("host", "localhost"),
                port=config.get("port", 6379),
                db=config.get("db", 0),
                decode_responses=config.get("decode_responses", True),
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # 测试连接和延迟
            start_time = time.time()
            result = client.ping()
            latency = (time.time() - start_time) * 1000
            
            if result:
                # 功能测试
                test_key = "test:four_layer_storage"
                client.set(test_key, "test_value", ex=60)
                value = client.get(test_key)
                client.delete(test_key)
                
                self.results["hot"]["status"] = "连接成功"
                self.results["hot"]["latency"] = round(latency, 2)
                self.results["hot"]["details"] = f"PING成功，功能正常，配置: {config['host']}:{config['port']}"
                
                print(f"✅ Redis连接成功，延迟: {latency:.2f}ms")
                return True
            
        except Exception as e:
            self.results["hot"]["status"] = "连接失败"
            self.results["hot"]["details"] = str(e)
            print(f"❌ Redis连接失败: {e}")
            return False
    
    def test_clickhouse_connection(self):
        """测试ClickHouse WARM层连接"""
        print("🌡️ 测试ClickHouse WARM层连接...")
        
        if not (CLICKHOUSE_TCP_AVAILABLE or CLICKHOUSE_HTTP_AVAILABLE):
            self.results["warm"]["status"] = "依赖缺失"
            self.results["warm"]["details"] = "缺少clickhouse驱动(clickhouse-driver/clickhouse-connect)"
            print("❌ ClickHouse相关库未安装")
            return False
        
        try:
            if CONFIG_AVAILABLE:
                config = get_clickhouse_config()
            else:
                config = {
                    "host": "127.0.0.1",
                    "port": 8123,      # HTTP 端口
                    "tcp_port": 9000,  # TCP 端口
                    "user": "default",
                    "password": "860721",
                    "database": "lianghua_clickhouse"
                }

            host = config.get("host", "127.0.0.1")
            http_port = config.get("port", 8123)
            tcp_port = config.get("tcp_port", 9000)

            # 优先使用 HTTP 驱动（更符合当前项目配置与文档）
            last_error = None
            if CLICKHOUSE_HTTP_AVAILABLE:
                try:
                    client = clickhouse_connect.get_client(
                        host=host,
                        port=http_port,
                        username=config.get("user", "default"),
                        password=config.get("password", "860721"),
                        database=config.get("database", "lianghua_clickhouse"),
                        connect_timeout=10,
                    )
                    start_time = time.time()
                    result = client.query("SELECT 1 as test")
                    latency = (time.time() - start_time) * 1000
                    if result.result_rows:
                        databases = client.query("SHOW DATABASES")
                        tables = client.query("SHOW TABLES")
                        self.results["warm"]["status"] = "连接成功"
                        self.results["warm"]["latency"] = round(latency, 2)
                        self.results["warm"]["details"] = (
                            f"HTTP查询成功，数据库数: {len(databases.result_rows)}, 表数: {len(tables.result_rows)}, 配置: {host}:{http_port}"
                        )
                        print(f"✅ ClickHouse(HTTP)连接成功，延迟: {latency:.2f}ms")
                        return True
                except Exception as e:
                    last_error = e

            # 回退到 TCP 驱动
            if CLICKHOUSE_TCP_AVAILABLE:
                try:
                    client = ClickHouseClient(
                        host=host,
                        port=tcp_port,
                        user=config.get("user", "default"),
                        password=config.get("password", "860721"),
                        database=config.get("database", "lianghua_clickhouse"),
                        connect_timeout=10,
                        send_receive_timeout=10,
                    )
                    start_time = time.time()
                    result = client.execute("SELECT 1 as test")
                    latency = (time.time() - start_time) * 1000
                    if result:
                        databases = client.execute("SHOW DATABASES")
                        tables = client.execute("SHOW TABLES")
                        self.results["warm"]["status"] = "连接成功"
                        self.results["warm"]["latency"] = round(latency, 2)
                        self.results["warm"]["details"] = (
                            f"TCP查询成功，数据库数: {len(databases)}, 表数: {len(tables)}, 配置: {host}:{tcp_port}"
                        )
                        print(f"✅ ClickHouse(TCP)连接成功，延迟: {latency:.2f}ms")
                        try:
                            client.disconnect()
                        except Exception:
                            pass
                        return True
                except Exception as e:
                    last_error = e

            raise last_error if last_error else RuntimeError("ClickHouse连接失败")
            
        except Exception as e:
            self.results["warm"]["status"] = "连接失败"
            self.results["warm"]["details"] = str(e)
            print(f"❌ ClickHouse连接失败: {e}")
            return False
    
    def test_mysql_connection(self):
        """测试MySQL COOL层连接"""
        print("❄️ 测试MySQL COOL层连接...")
        
        if not MYSQL_AVAILABLE:
            self.results["cool"]["status"] = "依赖缺失"
            self.results["cool"]["details"] = "mysql-connector-python库未安装"
            print("❌ MySQL连接器库未安装")
            return False
        
        try:
            if CONFIG_AVAILABLE:
                config = get_mysql_config()
            else:
                config = {
                    "host": "localhost",
                    "port": 3306,
                    "user": "root",
                    "password": "860721",
                    "database": "lianghua_mysql"
                }
            
            # 创建MySQL客户端
            start_time = time.time()
            connection = mysql.connector.connect(
                host=config.get("host", "localhost"),
                port=config.get("port", 3306),
                user=config.get("user", "root"),
                password=config.get("password", "860721"),
                database=config.get("database", "lianghua_mysql"),
                connection_timeout=10,
                autocommit=True
            )
            latency = (time.time() - start_time) * 1000
            
            if connection.is_connected():
                # 功能测试
                cursor = connection.cursor()
                cursor.execute("SELECT 1 as test")
                result = cursor.fetchone()
                
                cursor.execute("SHOW DATABASES")
                databases = cursor.fetchall()
                
                cursor.execute("SHOW TABLES")
                tables = cursor.fetchall()
                
                cursor.close()
                connection.close()
                
                self.results["cool"]["status"] = "连接成功"
                self.results["cool"]["latency"] = round(latency, 2)
                self.results["cool"]["details"] = f"查询成功，数据库数: {len(databases)}, 表数: {len(tables)}, 配置: {config['host']}:{config['port']}"
                
                print(f"✅ MySQL连接成功，延迟: {latency:.2f}ms")
                return True
            
        except Exception as e:
            self.results["cool"]["status"] = "连接失败"
            self.results["cool"]["details"] = str(e)
            print(f"❌ MySQL连接失败: {e}")
            return False
    
    def test_minio_connection(self):
        """测试MinIO COLD层连接"""
        print("🧊 测试MinIO COLD层连接...")
        
        if not MINIO_AVAILABLE:
            self.results["cold"]["status"] = "依赖缺失"
            self.results["cold"]["details"] = "minio库未安装"
            print("❌ MinIO库未安装")
            return False
        
        try:
            if CONFIG_AVAILABLE:
                config = get_minio_config()
            else:
                config = {
                    "host": "localhost",
                    "port": 9002,
                    "access_key": "lianghua_minio",
                    "secret_key": "liuyan860721",
                    "secure": False
                }
            
            # 创建MinIO客户端
            endpoint = f"{config.get('host', 'localhost')}:{config.get('port', 9002)}"
            client = Minio(
                endpoint=endpoint,
                access_key=config.get("access_key", "lianghua_minio"),
                secret_key=config.get("secret_key", "liuyan860721"),
                secure=config.get("secure", False)
            )
            
            # 测试连接和延迟
            start_time = time.time()
            buckets = list(client.list_buckets())
            latency = (time.time() - start_time) * 1000
            
            # 功能测试
            test_bucket = "test-four-layer-storage"
            try:
                if not client.bucket_exists(test_bucket):
                    client.make_bucket(test_bucket)
                
                # 测试对象操作
                test_data = b"test data from four layer storage"
                client.put_object(test_bucket, "test-object", 
                                  data=BytesIO(test_data), length=len(test_data))
                
                # 读取测试
                response = client.get_object(test_bucket, "test-object")
                data = response.read()
                response.close()
                response.release_conn()
                
                # 清理测试对象
                client.remove_object(test_bucket, "test-object")
                
                self.results["cold"]["status"] = "连接成功"
                self.results["cold"]["latency"] = round(latency, 2)
                self.results["cold"]["details"] = f"存储桶数: {len(buckets)}, 读写测试成功, 配置: {endpoint}"
                
                print(f"✅ MinIO连接成功，延迟: {latency:.2f}ms")
                return True
                
            except Exception as bucket_error:
                # 连接成功但功能测试失败
                self.results["cold"]["status"] = "功能异常"
                self.results["cold"]["latency"] = round(latency, 2)
                self.results["cold"]["details"] = f"连接成功但功能测试失败: {bucket_error}"
                print(f"⚠️ MinIO连接成功但功能异常: {bucket_error}")
                return True
            
        except Exception as e:
            self.results["cold"]["status"] = "连接失败"
            self.results["cold"]["details"] = str(e)
            print(f"❌ MinIO连接失败: {e}")
            return False
    
    def generate_report(self):
        """生成四层存储状态报告"""
        print("\n" + "="*60)
        print("📊 四层存储架构连接状态报告")
        print("="*60)
        
        total_layers = 4
        successful_layers = 0
        
        for layer, info in self.results.items():
            status_icon = "✅" if info["status"] == "连接成功" else "⚠️" if info["status"] == "功能异常" else "❌"
            latency_text = f"{info['latency']}ms" if info['latency'] else "N/A"
            
            print(f"{status_icon} {info['name']:<20} | 状态: {info['status']:<10} | 延迟: {latency_text:<8} | {info['details']}")
            
            if info["status"] in ["连接成功", "功能异常"]:
                successful_layers += 1
        
        print("-" * 60)
        print(f"📈 总体状态: {successful_layers}/{total_layers} 层可用 ({successful_layers/total_layers*100:.1f}%)")
        
        # 性能等级评估
        if successful_layers == 4:
            grade = "🏆 优秀"
        elif successful_layers == 3:
            grade = "🥉 良好"
        elif successful_layers == 2:
            grade = "⚠️ 一般"
        else:
            grade = "❌ 需要修复"
        
        print(f"🎯 性能等级: {grade}")
        
        # 延迟要求检查
        print("\n📋 延迟要求检查:")
        latency_requirements = {
            "hot": 10,    # Redis <10ms
            "warm": 100,  # ClickHouse <100ms  
            "cool": 500,  # MySQL <500ms
            "cold": 2000  # MinIO <2s
        }
        
        for layer, req_latency in latency_requirements.items():
            info = self.results[layer]
            if info["latency"]:
                if info["latency"] <= req_latency:
                    print(f"  ✅ {info['name']}: {info['latency']}ms ≤ {req_latency}ms")
                else:
                    print(f"  ⚠️ {info['name']}: {info['latency']}ms > {req_latency}ms (超出预期)")
            else:
                print(f"  ❌ {info['name']}: 无法测量延迟")
        
        # 建议
        print("\n💡 优化建议:")
        for layer, info in self.results.items():
            if info["status"] == "连接失败":
                print(f"  • 修复 {info['name']} 连接问题")
            elif info["status"] == "依赖缺失":
                print(f"  • 安装 {info['name']} 所需依赖")
            elif info["status"] == "功能异常":
                print(f"  • 检查 {info['name']} 权限和配置")
        
        return self.results

def main():
    """主测试函数"""
    print("🚀 开始四层存储架构连接测试...")
    print(f"⏰ 测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    tester = FourLayerStorageTest()
    
    # 按照存储层级顺序测试
    tester.test_redis_connection()
    print()
    
    tester.test_clickhouse_connection()
    print()
    
    tester.test_mysql_connection() 
    print()
    
    tester.test_minio_connection()
    print()
    
    # 生成报告
    results = tester.generate_report()
    
    # 保存结果到文件
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"four_layer_storage_test_{timestamp}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "results": results
        }, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 详细结果已保存到: {filename}")

if __name__ == "__main__":
    # 导入BytesIO for MinIO测试
    from io import BytesIO
    main()
