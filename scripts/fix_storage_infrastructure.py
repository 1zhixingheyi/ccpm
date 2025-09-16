#!/usr/bin/env python3
"""
四层存储基础设施修复脚本
基于多专家决策系统方案，立即执行P0级紧急任务

执行内容：
1. 修复ClickHouse启动问题
2. 调整MinIO端口配置 
3. 验证四层存储完整连通性
4. 生成存储健康检查报告

作者: 多专家决策系统
时间: 2025-09-02
"""

import asyncio
import time
import json
import subprocess
import sys
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'storage_fix_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class StorageInfrastructureFixer:
    """四层存储基础设施修复器"""
    
    def __init__(self):
        self.storage_config = {
            'redis': {
                'host': 'localhost',
                'port': 6379,
                'password': None,
                'description': 'HOT层 - 实时缓存'
            },
            'clickhouse': {
                'host': 'localhost', 
                'tcp_port': 9000,
                'http_port': 8123,
                'user': 'default',
                'password': '860721',
                'description': 'WARM层 - 分析存储'
            },
            'mysql': {
                'host': 'localhost',
                'port': 3306,
                'user': 'root',
                'password': '860721',
                'database': 'lianghua_mysql',
                'description': 'COOL层 - 结构化存储'
            },
            'minio': {
                'host': 'localhost',
                'api_port': 9100,  # 修改端口避免冲突
                'console_port': 9101,
                'access_key': 'lianghua_minio',
                'secret_key': 'liuyan860721', 
                'bucket': 'lianghua-minio',
                'description': 'COLD层 - 对象存储'
            }
        }
        self.fix_results = {}

    async def main_fix_process(self):
        """主修复流程"""
        logger.info("🚀 启动四层存储基础设施修复...")
        logger.info("📋 基于多专家决策系统方案执行P0级紧急任务")
        
        tasks = [
            ('修复ClickHouse启动问题', self.fix_clickhouse_startup),
            ('调整MinIO端口配置', self.fix_minio_port_config),
            ('验证Redis连通性', self.verify_redis_connection),
            ('验证MySQL连通性', self.verify_mysql_connection),
            ('验证四层存储完整连通性', self.verify_all_storage_connectivity),
            ('生成存储健康报告', self.generate_health_report)
        ]
        
        for task_name, task_func in tasks:
            logger.info(f"\n🔧 执行任务: {task_name}")
            try:
                result = await task_func()
                self.fix_results[task_name] = {
                    'status': 'success' if result else 'failed',
                    'result': result,
                    'timestamp': datetime.now().isoformat()
                }
                logger.info(f"✅ {task_name} - {'成功' if result else '失败'}")
            except Exception as e:
                logger.error(f"❌ {task_name} - 异常: {e}")
                self.fix_results[task_name] = {
                    'status': 'error',
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }

    async def fix_clickhouse_startup(self) -> bool:
        """修复ClickHouse启动问题"""
        logger.info("🔍 诊断ClickHouse启动问题...")
        
        # 1. 检查WSL2状态
        try:
            wsl_result = subprocess.run(['wsl', '--list', '--verbose'], 
                                      capture_output=True, text=True, timeout=30)
            logger.info(f"WSL2状态: {wsl_result.stdout}")
        except Exception as e:
            logger.error(f"WSL2检查失败: {e}")
            return False
        
        # 2. 尝试重启ClickHouse服务
        try:
            logger.info("🔄 重启ClickHouse服务...")
            
            # 停止服务
            stop_cmd = ['wsl', '--exec', 'sudo', 'service', 'clickhouse-server', 'stop']
            subprocess.run(stop_cmd, capture_output=True, timeout=30)
            await asyncio.sleep(5)
            
            # 启动服务
            start_cmd = ['wsl', '--exec', 'sudo', 'service', 'clickhouse-server', 'start']
            start_result = subprocess.run(start_cmd, capture_output=True, text=True, timeout=60)
            
            if start_result.returncode == 0:
                logger.info("✅ ClickHouse服务启动成功")
                await asyncio.sleep(10)  # 等待服务完全启动
                return await self.test_clickhouse_connection()
            else:
                logger.error(f"ClickHouse启动失败: {start_result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("ClickHouse启动超时")
            return False
        except Exception as e:
            logger.error(f"ClickHouse启动异常: {e}")
            return False

    async def test_clickhouse_connection(self) -> bool:
        """测试ClickHouse连接"""
        try:
            # 尝试导入ClickHouse客户端
            try:
                from clickhouse_driver import Client
            except ImportError:
                logger.error("clickhouse-driver未安装，尝试安装...")
                subprocess.run([sys.executable, '-m', 'pip', 'install', 'clickhouse-driver'])
                from clickhouse_driver import Client
            
            # 测试连接
            client = Client(
                host=self.storage_config['clickhouse']['host'],
                port=self.storage_config['clickhouse']['tcp_port'],
                user=self.storage_config['clickhouse']['user'],
                password=self.storage_config['clickhouse']['password']
            )
            
            # 执行测试查询
            result = client.execute('SELECT version()')
            logger.info(f"✅ ClickHouse连接成功，版本: {result[0][0]}")
            return True
            
        except Exception as e:
            logger.error(f"❌ ClickHouse连接失败: {e}")
            return False

    async def fix_minio_port_config(self) -> bool:
        """调整MinIO端口配置"""
        logger.info("🔧 调整MinIO端口配置 (9001->9100)")
        
        minio_config = self.storage_config['minio']
        
        # 检查MinIO是否已在运行
        try:
            import requests
            old_url = f"http://{minio_config['host']}:9001"
            new_url = f"http://{minio_config['host']}:{minio_config['api_port']}"
            
            # 检查旧端口是否占用
            try:
                response = requests.get(old_url, timeout=5)
                logger.info("检测到MinIO在端口9001运行，需要停止并重新启动")
            except:
                logger.info("端口9001未被MinIO占用")
            
            # 这里应该启动MinIO服务，但由于MinIO启动需要具体的可执行文件路径
            # 提供启动命令供用户手动执行
            start_command = f"""
# MinIO启动命令 (请手动执行):
# 1. 导航到MinIO安装目录
cd E:\\Programs\\DatabaseTools\\MinIO\\

# 2. 使用新端口启动MinIO
minio.exe server E:\\Database\\databases\\minio --address :{minio_config['api_port']} --console-address :{minio_config['console_port']}

# 3. 或者后台启动
start minio.exe server E:\\Database\\databases\\minio --address :{minio_config['api_port']} --console-address :{minio_config['console_port']}
"""
            logger.info(f"📋 MinIO启动命令:\n{start_command}")
            
            # 等待用户启动MinIO服务
            await asyncio.sleep(5)
            
            # 测试新端口连接
            return await self.test_minio_connection()
            
        except Exception as e:
            logger.error(f"MinIO端口配置调整失败: {e}")
            return False

    async def test_minio_connection(self) -> bool:
        """测试MinIO连接"""
        try:
            # 尝试导入MinIO客户端
            try:
                from minio import Minio
            except ImportError:
                logger.error("minio客户端未安装，尝试安装...")
                subprocess.run([sys.executable, '-m', 'pip', 'install', 'minio'])
                from minio import Minio
            
            minio_config = self.storage_config['minio']
            
            # 创建MinIO客户端
            client = Minio(
                f"{minio_config['host']}:{minio_config['api_port']}",
                access_key=minio_config['access_key'],
                secret_key=minio_config['secret_key'],
                secure=False
            )
            
            # 测试连接
            buckets = list(client.list_buckets())
            logger.info(f"✅ MinIO连接成功，存储桶数量: {len(buckets)}")
            
            # 确保默认bucket存在
            bucket_name = minio_config['bucket']
            if not client.bucket_exists(bucket_name):
                client.make_bucket(bucket_name)
                logger.info(f"✅ 创建默认存储桶: {bucket_name}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ MinIO连接失败: {e}")
            return False

    async def verify_redis_connection(self) -> bool:
        """验证Redis连接"""
        try:
            import redis
            
            redis_config = self.storage_config['redis']
            r = redis.Redis(
                host=redis_config['host'],
                port=redis_config['port'],
                password=redis_config['password'],
                decode_responses=True
            )
            
            # 测试连接
            r.ping()
            
            # 获取Redis信息
            info = r.info()
            logger.info(f"✅ Redis连接成功，版本: {info.get('redis_version')}")
            logger.info(f"📊 Redis内存使用: {info.get('used_memory_human')}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Redis连接失败: {e}")
            return False

    async def verify_mysql_connection(self) -> bool:
        """验证MySQL连接"""
        try:
            import pymysql
            
            mysql_config = self.storage_config['mysql']
            connection = pymysql.connect(
                host=mysql_config['host'],
                port=mysql_config['port'],
                user=mysql_config['user'],
                password=mysql_config['password'],
                database=mysql_config['database']
            )
            
            with connection.cursor() as cursor:
                cursor.execute("SELECT VERSION()")
                version = cursor.fetchone()[0]
                logger.info(f"✅ MySQL连接成功，版本: {version}")
                
                # 检查表数量
                cursor.execute("SHOW TABLES")
                table_count = len(cursor.fetchall())
                logger.info(f"📊 MySQL表数量: {table_count}")
            
            connection.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ MySQL连接失败: {e}")
            return False

    async def verify_all_storage_connectivity(self) -> Dict:
        """验证四层存储完整连通性"""
        logger.info("🔍 执行四层存储完整连通性测试...")
        
        connectivity_results = {}
        
        # 测试各层存储
        storage_tests = [
            ('HOT层(Redis)', self.verify_redis_connection),
            ('WARM层(ClickHouse)', self.test_clickhouse_connection), 
            ('COOL层(MySQL)', self.verify_mysql_connection),
            ('COLD层(MinIO)', self.test_minio_connection)
        ]
        
        all_connected = True
        for layer_name, test_func in storage_tests:
            try:
                result = await test_func()
                connectivity_results[layer_name] = {
                    'status': 'connected' if result else 'failed',
                    'timestamp': datetime.now().isoformat()
                }
                if not result:
                    all_connected = False
                    logger.warning(f"⚠️ {layer_name} 连接失败")
                else:
                    logger.info(f"✅ {layer_name} 连接成功")
            except Exception as e:
                connectivity_results[layer_name] = {
                    'status': 'error',
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }
                all_connected = False
                logger.error(f"❌ {layer_name} 连接异常: {e}")
        
        connectivity_results['overall_status'] = 'all_connected' if all_connected else 'partial_connected'
        logger.info(f"🎯 四层存储整体状态: {'全部连通' if all_connected else '部分连通'}")
        
        return connectivity_results

    async def generate_health_report(self) -> Dict:
        """生成存储健康检查报告"""
        logger.info("📊 生成四层存储健康检查报告...")
        
        health_report = {
            'report_time': datetime.now().isoformat(),
            'report_version': 'v1.0',
            'based_on': '多专家决策系统方案',
            'storage_layers': {},
            'overall_health': 'unknown',
            'recommendations': [],
            'next_steps': []
        }
        
        # 收集各层存储健康信息
        for layer, config in self.storage_config.items():
            layer_health = {
                'description': config['description'],
                'configuration': config,
                'status': 'unknown',
                'performance_metrics': {},
                'issues': []
            }
            
            # 根据fix_results更新状态
            for task_name, task_result in self.fix_results.items():
                if layer.lower() in task_name.lower():
                    layer_health['status'] = task_result.get('status', 'unknown')
                    if task_result.get('status') == 'error':
                        layer_health['issues'].append(task_result.get('error', 'Unknown error'))
            
            health_report['storage_layers'][layer] = layer_health
        
        # 生成整体健康状态
        connected_layers = sum(1 for layer in health_report['storage_layers'].values() 
                             if layer['status'] == 'success')
        total_layers = len(health_report['storage_layers'])
        
        if connected_layers == total_layers:
            health_report['overall_health'] = 'excellent'
        elif connected_layers >= total_layers * 0.75:
            health_report['overall_health'] = 'good'
        elif connected_layers >= total_layers * 0.5:
            health_report['overall_health'] = 'fair'
        else:
            health_report['overall_health'] = 'poor'
        
        # 生成建议
        if health_report['overall_health'] != 'excellent':
            health_report['recommendations'].extend([
                "检查失败的存储层配置和网络连通性",
                "确保所有依赖服务正常启动",
                "验证端口配置无冲突",
                "检查防火墙和安全组设置"
            ])
        
        # 生成下一步行动
        health_report['next_steps'] = [
            "执行Phase 2: 数据架构设计 (2周)",
            "基于120个接口设计统一表结构", 
            "开发数据生命周期管理系统",
            "建立数据质量监控机制"
        ]
        
        # 保存报告到文件
        report_filename = f"storage_health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_filename, 'w', encoding='utf-8') as f:
            json.dump(health_report, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📋 健康检查报告已保存: {report_filename}")
        logger.info(f"🎯 整体健康状态: {health_report['overall_health']}")
        
        return health_report

async def main():
    """主函数"""
    print("=" * 80)
    print("🚀 四层存储基础设施修复脚本")
    print("📋 基于多专家决策系统P0级紧急任务执行")
    print("⏰ 执行时间:", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print("=" * 80)
    
    fixer = StorageInfrastructureFixer()
    await fixer.main_fix_process()
    
    print("\n" + "=" * 80)
    print("📊 修复任务执行完成")
    print("📋 详细结果请查看生成的日志文件和健康检查报告")
    print("🚀 下一步：执行Phase 2 数据架构设计")
    print("=" * 80)

if __name__ == "__main__":
    asyncio.run(main())