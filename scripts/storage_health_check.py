#!/usr/bin/env python3
"""
四层存储架构健康检查和服务启动程序

修复问题：
1. 更准确的服务状态检查
2. 更好的连接验证机制
3. 智能端口检测
4. 服务自动修复和启动
"""

import sys
import os
import time
import psutil
import subprocess
from pathlib import Path
from datetime import datetime
import traceback

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("🔍 四层存储架构健康检查与修复程序 v2.0")
print("=" * 60)

class StorageHealthChecker:
    def __init__(self):
        self.services_status = {
            'Redis (HOT层)': {'port': 6379, 'status': 'unknown'},
            'MySQL (COOL层)': {'port': 3306, 'status': 'unknown'},
            'ClickHouse (WARM层)': {'port': 9000, 'status': 'unknown'},
            'MinIO (COLD层)': {'port': 9001, 'status': 'unknown'}
        }
        
    def check_port_in_use(self, port: int) -> bool:
        """检查端口是否有进程在使用"""
        try:
            for conn in psutil.net_connections():
                if conn.laddr and conn.laddr.port == port:
                    if conn.status == psutil.CONN_LISTEN:
                        return True
            return False
        except Exception as e:
            print(f"⚠️ 端口{port}检查异常: {e}")
            return False
    
    def get_process_on_port(self, port: int) -> str:
        """获取占用端口的进程名称"""
        try:
            for proc in psutil.process_iter(['pid', 'name', 'connections']):
                try:
                    for conn in proc.info['connections'] or []:
                        if conn.laddr and conn.laddr.port == port and conn.status == 'LISTEN':
                            return f"{proc.info['name']} (PID: {proc.info['pid']})"
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            return "未知进程"
        except Exception:
            return "检查失败"
    
    def test_redis_connection(self) -> bool:
        """测试Redis连接"""
        try:
            import redis
            client = redis.Redis(host='localhost', port=6379, db=0, 
                               socket_connect_timeout=3, socket_timeout=3)
            result = client.ping()
            client.close()
            return result
        except ImportError:
            print("❌ Redis库未安装: pip install redis")
            return False
        except Exception as e:
            print(f"Redis连接测试失败: {e}")
            return False
    
    def test_mysql_connection(self) -> bool:
        """测试MySQL连接"""
        try:
            import pymysql
            conn = pymysql.connect(
                host='localhost',
                port=3306,
                user='root',
                password='860721',
                charset='utf8mb4',
                connect_timeout=5
            )
            with conn.cursor() as cursor:
                cursor.execute('SELECT 1')
                result = cursor.fetchone()
            conn.close()
            return result and result[0] == 1
        except ImportError:
            print("❌ PyMySQL库未安装: pip install pymysql")
            return False
        except Exception as e:
            print(f"MySQL连接测试失败: {e}")
            return False
    
    def test_clickhouse_connection(self) -> bool:
        """测试ClickHouse连接"""
        try:
            import clickhouse_connect
            client = clickhouse_connect.get_client(
                host='localhost',
                port=9000,
                username='default',
                password='860721'
            )
            result = client.query('SELECT 1 as test')
            client.close()
            return result.result_rows and result.result_rows[0][0] == 1
        except ImportError:
            print("❌ ClickHouse库未安装: pip install clickhouse-connect")
            return False
        except Exception as e:
            print(f"ClickHouse连接测试失败: {e}")
            return False
    
    def test_minio_connection(self) -> bool:
        """测试MinIO连接"""
        try:
            from minio import Minio
            client = Minio(
                'localhost:9001',
                access_key='lianghua_minio',
                secret_key='liuyan860721',
                secure=False
            )
            # 简单的健康检查
            list(client.list_buckets())
            return True
        except ImportError:
            print("❌ MinIO库未安装: pip install minio")
            return False
        except Exception as e:
            print(f"MinIO连接测试失败: {e}")
            return False
    
    def check_service_health(self, service_name: str) -> dict:
        """检查单个服务健康状态"""
        service_info = self.services_status[service_name]
        port = service_info['port']
        
        result = {
            'service': service_name,
            'port': port,
            'port_in_use': False,
            'process_name': '',
            'connection_test': False,
            'overall_healthy': False
        }
        
        # 1. 检查端口占用
        result['port_in_use'] = self.check_port_in_use(port)
        if result['port_in_use']:
            result['process_name'] = self.get_process_on_port(port)
        
        # 2. 连接测试
        if 'Redis' in service_name:
            result['connection_test'] = self.test_redis_connection()
        elif 'MySQL' in service_name:
            result['connection_test'] = self.test_mysql_connection()
        elif 'ClickHouse' in service_name:
            result['connection_test'] = self.test_clickhouse_connection()
        elif 'MinIO' in service_name:
            result['connection_test'] = self.test_minio_connection()
        
        # 3. 综合判断
        result['overall_healthy'] = result['port_in_use'] and result['connection_test']
        
        return result
    
    def start_redis_service(self):
        """启动Redis服务"""
        redis_exe = r'E:\Programs\DatabaseTools\Redis\redis-server.exe'
        
        if not Path(redis_exe).exists():
            print(f"❌ Redis可执行文件不存在: {redis_exe}")
            return False
        
        try:
            print("🔄 正在启动Redis服务...")
            subprocess.Popen([redis_exe], shell=True, cwd=Path(redis_exe).parent)
            
            # 等待启动
            for i in range(10):
                time.sleep(1)
                if self.test_redis_connection():
                    print("✅ Redis服务启动成功!")
                    return True
            
            print("❌ Redis服务启动超时")
            return False
            
        except Exception as e:
            print(f"❌ Redis启动失败: {e}")
            return False
    
    def start_clickhouse_service(self):
        """启动ClickHouse服务 (WSL2)"""
        try:
            print("🔄 正在启动WSL2中的ClickHouse服务...")
            
            # 启动WSL2和ClickHouse
            cmd = [
                "wsl", "--distribution", "Ubuntu-22.04", "--exec",
                "bash", "-c", "sudo service clickhouse-server start"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            print(f"WSL2启动命令输出: {result.stdout}")
            
            if result.stderr:
                print(f"WSL2启动警告: {result.stderr}")
            
            # 等待服务启动
            print("⏳ 等待ClickHouse服务启动...")
            for i in range(30):
                time.sleep(2)
                if self.test_clickhouse_connection():
                    print("✅ ClickHouse服务启动成功!")
                    return True
                if i % 5 == 0:
                    print(f"   等待中... ({i+1}/30)")
            
            print("❌ ClickHouse服务启动超时")
            return False
            
        except subprocess.TimeoutExpired:
            print("❌ WSL2启动命令超时")
            return False
        except Exception as e:
            print(f"❌ ClickHouse启动失败: {e}")
            return False
    
    def start_minio_service(self):
        """启动MinIO服务"""
        minio_exe = r'E:\Programs\DatabaseTools\MinIO\minio.exe'
        minio_data = r'E:\Database\databases\minio'
        
        if not Path(minio_exe).exists():
            print(f"❌ MinIO可执行文件不存在: {minio_exe}")
            return False
        
        try:
            print("🔄 正在启动MinIO服务...")
            
            # 确保数据目录存在
            Path(minio_data).mkdir(parents=True, exist_ok=True)
            
            cmd = [
                minio_exe,
                "server",
                minio_data,
                "--address", ":9001",
                "--console-address", ":9002"
            ]
            
            subprocess.Popen(cmd, shell=True, cwd=Path(minio_exe).parent)
            
            # 等待启动
            for i in range(15):
                time.sleep(2)
                if self.test_minio_connection():
                    print("✅ MinIO服务启动成功!")
                    return True
                if i % 3 == 0:
                    print(f"   等待MinIO启动... ({i+1}/15)")
            
            print("❌ MinIO服务启动超时")
            return False
            
        except Exception as e:
            print(f"❌ MinIO启动失败: {e}")
            return False
    
    def auto_fix_services(self):
        """自动修复服务"""
        print("\n🔧 自动服务修复...")
        
        for service_name in self.services_status.keys():
            result = self.check_service_health(service_name)
            
            if not result['overall_healthy']:
                print(f"\n🔧 修复服务: {service_name}")
                
                if 'Redis' in service_name and not result['port_in_use']:
                    self.start_redis_service()
                elif 'ClickHouse' in service_name and not result['port_in_use']:
                    self.start_clickhouse_service()
                elif 'MinIO' in service_name and not result['port_in_use']:
                    self.start_minio_service()
                elif 'MySQL' in service_name:
                    print("❌ MySQL需要手动启动系统服务")
                    print("   建议: 在服务管理器中启动MySQL80服务")
    
    def run_comprehensive_check(self):
        """运行全面健康检查"""
        print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        print(f"\n{'='*60}")
        print("📊 端口占用情况检查")
        print(f"{'='*60}")
        
        for service_name, info in self.services_status.items():
            port = info['port']
            in_use = self.check_port_in_use(port)
            process = self.get_process_on_port(port) if in_use else "无进程"
            
            status_icon = "✅" if in_use else "❌"
            print(f"{status_icon} 端口{port:4d}: {process:30s} ({service_name})")
        
        print(f"\n{'='*60}")
        print("🔍 连接测试结果")
        print(f"{'='*60}")
        
        healthy_services = 0
        total_services = len(self.services_status)
        
        for service_name in self.services_status.keys():
            result = self.check_service_health(service_name)
            
            port_status = "✅" if result['port_in_use'] else "❌"
            conn_status = "✅" if result['connection_test'] else "❌"
            overall_status = "🟢" if result['overall_healthy'] else "🔴"
            
            print(f"{overall_status} {service_name}")
            print(f"   端口占用: {port_status} 连接测试: {conn_status}")
            if result['port_in_use']:
                print(f"   进程信息: {result['process_name']}")
            
            if result['overall_healthy']:
                healthy_services += 1
        
        health_percentage = (healthy_services / total_services) * 100
        
        print(f"\n{'='*60}")
        print("📈 系统健康状态汇总")
        print(f"{'='*60}")
        print(f"🎯 健康服务: {healthy_services}/{total_services} ({health_percentage:.1f}%)")
        
        if health_percentage >= 75:
            print("🎉 系统状态良好！四层存储架构基本正常")
            conclusion = "系统运行正常"
        elif health_percentage >= 50:
            print("⚠️ 系统部分正常，需要启动缺失服务")
            conclusion = "需要启动部分服务"
        else:
            print("❌ 系统状态异常，需要全面修复")
            conclusion = "需要全面修复"
        
        print(f"💡 评估结论: {conclusion}")
        
        # 提供修复建议
        print(f"\n🔧 修复建议:")
        for service_name in self.services_status.keys():
            result = self.check_service_health(service_name)
            if not result['overall_healthy']:
                if 'Redis' in service_name:
                    print(f"   🔧 启动Redis: 运行redis-server.exe")
                elif 'MySQL' in service_name:
                    print(f"   🔧 启动MySQL: 在服务管理器启动MySQL80服务")
                elif 'ClickHouse' in service_name:
                    print(f"   🔧 启动ClickHouse: wsl --exec sudo service clickhouse-server start")
                elif 'MinIO' in service_name:
                    print(f"   🔧 启动MinIO: 运行minio.exe server命令")
        
        print(f"🏁 完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return health_percentage >= 50

def main():
    try:
        checker = StorageHealthChecker()
        
        # 运行健康检查
        healthy = checker.run_comprehensive_check()
        
        if not healthy:
            print(f"\n{'='*60}")
            print("🛠️ 尝试自动修复服务...")
            checker.auto_fix_services()
            
            # 再次检查
            print(f"\n{'='*60}")
            print("🔄 修复后重新检查...")
            time.sleep(3)
            checker.run_comprehensive_check()
        
        return 0 if healthy else 1
        
    except KeyboardInterrupt:
        print("\n⏹️ 健康检查被用户中断")
        return 130
    except Exception as e:
        print(f"\n💥 健康检查发生严重错误: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())