#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库连接问题诊断修复工具
==========================
全面诊断四层存储架构中的数据库连接问题并提供修复方案
"""

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

class DatabaseConnectionDiagnostic:
    """数据库连接诊断器"""
    
    def __init__(self):
        self.results = {}
        self.start_time = datetime.now()
        
    def check_port_open(self, host: str, port: int, timeout: int = 3) -> bool:
        """检查端口是否开放"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def check_redis_connection(self):
        """检查Redis连接"""
        print("🔴 检查Redis连接...")
        
        redis_config = {
            'host': 'localhost',
            'port': 6379,
            'service_name': 'Redis',
            'expected_path': 'E:\\Programs\\DatabaseTools\\Redis\\redis-server.exe'
        }
        
        # 检查端口
        port_open = self.check_port_open(redis_config['host'], redis_config['port'])
        
        # 检查服务进程
        try:
            result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq redis-server.exe'], 
                                  capture_output=True, text=True)
            service_running = 'redis-server.exe' in result.stdout
        except:
            service_running = False
        
        # 检查文件存在
        exe_exists = os.path.exists(redis_config['expected_path'])
        
        # 尝试连接测试
        connection_ok = False
        error_msg = ""
        if port_open:
            try:
                import redis
                client = redis.Redis(host=redis_config['host'], port=redis_config['port'], 
                                   decode_responses=True, socket_connect_timeout=5)
                client.ping()
                connection_ok = True
            except Exception as e:
                error_msg = str(e)
        
        self.results['redis'] = {
            'port_open': port_open,
            'service_running': service_running,
            'exe_exists': exe_exists,
            'connection_ok': connection_ok,
            'error': error_msg,
            'config': redis_config,
            'status': 'OK' if connection_ok else 'FAIL'
        }
        
        status = "✅" if connection_ok else "❌"
        print(f"   {status} Redis连接: {'正常' if connection_ok else '失败'}")
        if not connection_ok:
            print(f"      端口开放: {'是' if port_open else '否'}")
            print(f"      服务运行: {'是' if service_running else '否'}")
            print(f"      程序存在: {'是' if exe_exists else '否'}")
            if error_msg:
                print(f"      错误信息: {error_msg}")
    
    def check_mysql_connection(self):
        """检查MySQL连接"""
        print("🔵 检查MySQL连接...")
        
        mysql_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root',
            'password': '860721',
            'database': 'lianghua_mysql',
            'service_names': ['MySQL80', 'MySQL']
        }
        
        # 检查端口
        port_open = self.check_port_open(mysql_config['host'], mysql_config['port'])
        
        # 检查服务状态
        service_running = False
        for service_name in mysql_config['service_names']:
            try:
                result = subprocess.run(['sc', 'query', service_name], 
                                      capture_output=True, text=True)
                if 'RUNNING' in result.stdout:
                    service_running = True
                    break
            except:
                continue
        
        # 尝试连接测试
        connection_ok = False
        error_msg = ""
        if port_open:
            try:
                import aiomysql
                import asyncio
                
                async def test_mysql():
                    try:
                        conn = await aiomysql.connect(
                            host=mysql_config['host'],
                            port=mysql_config['port'],
                            user=mysql_config['user'],
                            password=mysql_config['password'],
                            db=mysql_config['database']
                        )
                        cursor = await conn.cursor()
                        await cursor.execute("SELECT 1")
                        result = await cursor.fetchone()
                        await cursor.close()
                        conn.close()
                        return result and result[0] == 1
                    except Exception as e:
                        nonlocal error_msg
                        error_msg = str(e)
                        return False
                
                connection_ok = asyncio.run(test_mysql())
            except Exception as e:
                error_msg = str(e)
        
        self.results['mysql'] = {
            'port_open': port_open,
            'service_running': service_running,
            'connection_ok': connection_ok,
            'error': error_msg,
            'config': mysql_config,
            'status': 'OK' if connection_ok else 'FAIL'
        }
        
        status = "✅" if connection_ok else "❌"
        print(f"   {status} MySQL连接: {'正常' if connection_ok else '失败'}")
        if not connection_ok:
            print(f"      端口开放: {'是' if port_open else '否'}")
            print(f"      服务运行: {'是' if service_running else '否'}")
            if error_msg:
                print(f"      错误信息: {error_msg}")
    
    def check_clickhouse_connection(self):
        """检查ClickHouse连接"""
        print("🟡 检查ClickHouse连接...")
        
        clickhouse_config = {
            'host': 'localhost',
            'http_port': 8123,
            'tcp_port': 9000,
            'user': 'default',
            'password': '860721'
        }
        
        # 检查端口
        http_port_open = self.check_port_open(clickhouse_config['host'], clickhouse_config['http_port'])
        tcp_port_open = self.check_port_open(clickhouse_config['host'], clickhouse_config['tcp_port'])
        
        # 检查WSL中的服务状态
        wsl_service_running = False
        try:
            result = subprocess.run(['wsl', '--distribution', 'Ubuntu-22.04', '--exec', 
                                   'sudo', 'service', 'clickhouse-server', 'status'], 
                                  capture_output=True, text=True, timeout=10)
            wsl_service_running = 'Active: active' in result.stdout
        except:
            pass
        
        # 尝试连接测试
        connection_ok = False
        error_msg = ""
        if http_port_open or tcp_port_open:
            try:
                import clickhouse_connect
                
                client = clickhouse_connect.get_client(
                    host=clickhouse_config['host'],
                    port=clickhouse_config['tcp_port'],
                    username=clickhouse_config['user'],
                    password=clickhouse_config['password']
                )
                result = client.query("SELECT 1")
                connection_ok = result and len(result.result_rows) > 0
            except Exception as e:
                error_msg = str(e)
        
        self.results['clickhouse'] = {
            'http_port_open': http_port_open,
            'tcp_port_open': tcp_port_open,
            'wsl_service_running': wsl_service_running,
            'connection_ok': connection_ok,
            'error': error_msg,
            'config': clickhouse_config,
            'status': 'OK' if connection_ok else 'FAIL'
        }
        
        status = "✅" if connection_ok else "❌"
        print(f"   {status} ClickHouse连接: {'正常' if connection_ok else '失败'}")
        if not connection_ok:
            print(f"      HTTP端口(8123): {'开放' if http_port_open else '关闭'}")
            print(f"      TCP端口(9000): {'开放' if tcp_port_open else '关闭'}")
            print(f"      WSL服务: {'运行中' if wsl_service_running else '未运行'}")
            if error_msg:
                print(f"      错误信息: {error_msg}")
    
    def check_minio_connection(self):
        """检查MinIO连接"""
        print("⚪ 检查MinIO连接...")
        
        minio_config = {
            'host': 'localhost',
            'port': 9001,  # API端口
            'console_port': 9002,  # 控制台端口
            'access_key': 'lianghua_minio',
            'secret_key': 'liuyan860721',
            'expected_path': 'E:\\Programs\\DatabaseTools\\MinIO\\minio.exe'
        }
        
        # 检查端口
        api_port_open = self.check_port_open(minio_config['host'], minio_config['port'])
        console_port_open = self.check_port_open(minio_config['host'], minio_config['console_port'])
        
        # 检查程序文件
        exe_exists = os.path.exists(minio_config['expected_path'])
        
        # 检查进程
        service_running = False
        try:
            result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq minio.exe'], 
                                  capture_output=True, text=True)
            service_running = 'minio.exe' in result.stdout
        except:
            pass
        
        # 尝试连接测试
        connection_ok = False
        error_msg = ""
        if api_port_open:
            try:
                from minio import Minio
                
                client = Minio(
                    f"{minio_config['host']}:{minio_config['port']}",
                    access_key=minio_config['access_key'],
                    secret_key=minio_config['secret_key'],
                    secure=False
                )
                buckets = client.list_buckets()
                connection_ok = True
            except Exception as e:
                error_msg = str(e)
        
        self.results['minio'] = {
            'api_port_open': api_port_open,
            'console_port_open': console_port_open,
            'exe_exists': exe_exists,
            'service_running': service_running,
            'connection_ok': connection_ok,
            'error': error_msg,
            'config': minio_config,
            'status': 'OK' if connection_ok else 'FAIL'
        }
        
        status = "✅" if connection_ok else "❌"
        print(f"   {status} MinIO连接: {'正常' if connection_ok else '失败'}")
        if not connection_ok:
            print(f"      API端口(9001): {'开放' if api_port_open else '关闭'}")
            print(f"      控制台端口(9002): {'开放' if console_port_open else '关闭'}")
            print(f"      程序存在: {'是' if exe_exists else '否'}")
            print(f"      服务运行: {'是' if service_running else '否'}")
            if error_msg:
                print(f"      错误信息: {error_msg}")
    
    def generate_fix_suggestions(self):
        """生成修复建议"""
        print("\n" + "="*80)
        print("🔧 数据库连接问题修复建议")
        print("="*80)
        
        failed_services = []
        
        for service, result in self.results.items():
            if result['status'] != 'OK':
                failed_services.append(service)
        
        if not failed_services:
            print("✅ 所有数据库服务连接正常！")
            return
        
        print(f"❌ 发现 {len(failed_services)} 个服务连接问题\n")
        
        # Redis修复建议
        if 'redis' in failed_services:
            redis_result = self.results['redis']
            print("🔴 Redis修复建议:")
            
            if not redis_result['exe_exists']:
                print("   1. 下载并安装Redis")
                print("      下载地址: https://github.com/microsoftarchive/redis/releases")
                print(f"      安装路径: {redis_result['config']['expected_path']}")
            
            if not redis_result['service_running']:
                print("   2. 启动Redis服务")
                print("      手动启动: 运行 scripts/database_startup/all_databases_startup.bat")
                print("      或直接运行: redis-server.exe")
            
            if not redis_result['port_open']:
                print("   3. 检查端口占用")
                print("      检查命令: netstat -an | findstr :6379")
                print("      确保端口6379未被其他程序占用")
            
            print()
        
        # MySQL修复建议
        if 'mysql' in failed_services:
            mysql_result = self.results['mysql']
            print("🔵 MySQL修复建议:")
            
            if not mysql_result['service_running']:
                print("   1. 启动MySQL服务")
                print("      命令: net start MySQL80")
                print("      或: net start MySQL")
                print("      或在服务管理器中启动MySQL80/MySQL服务")
            
            if mysql_result['port_open'] and not mysql_result['connection_ok']:
                if 'Access denied' in mysql_result['error']:
                    print("   2. 检查数据库认证")
                    print("      用户名: root")
                    print("      密码: 860721")
                    print("      重置密码命令: mysqladmin -u root password 860721")
                
                if 'Unknown database' in mysql_result['error']:
                    print("   3. 创建数据库")
                    print("      连接MySQL: mysql -u root -p860721")
                    print("      创建数据库: CREATE DATABASE lianghua_mysql;")
            
            print()
        
        # ClickHouse修复建议
        if 'clickhouse' in failed_services:
            clickhouse_result = self.results['clickhouse']
            print("🟡 ClickHouse修复建议:")
            
            if not clickhouse_result['wsl_service_running']:
                print("   1. 启动WSL中的ClickHouse服务")
                print("      命令: wsl --distribution Ubuntu-22.04 --exec sudo service clickhouse-server start")
                print("      设置密码: sudo clickhouse-client --password 860721")
            
            if not (clickhouse_result['http_port_open'] or clickhouse_result['tcp_port_open']):
                print("   2. 检查WSL2网络配置")
                print("      确保WSL2可以访问localhost端口")
                print("      检查防火墙设置")
            
            if not any([clickhouse_result['http_port_open'], clickhouse_result['tcp_port_open']]):
                print("   3. 安装ClickHouse")
                print("      在WSL Ubuntu中运行:")
                print("      curl https://clickhouse.com/ | sh")
                print("      sudo ./clickhouse install")
            
            print()
        
        # MinIO修复建议
        if 'minio' in failed_services:
            minio_result = self.results['minio']
            print("⚪ MinIO修复建议:")
            
            if not minio_result['exe_exists']:
                print("   1. 下载并安装MinIO")
                print("      下载地址: https://min.io/download")
                print(f"      安装路径: {minio_result['config']['expected_path']}")
            
            if not minio_result['service_running']:
                print("   2. 启动MinIO服务")
                print("      手动启动: 运行 scripts/database_startup/all_databases_startup.bat")
                print("      或直接运行:")
                print("      cd E:\\Database\\databases\\minio")
                print("      minio.exe server . --address :9001 --console-address :9002")
            
            if not minio_result['api_port_open']:
                print("   3. 检查端口占用")
                print("      检查命令: netstat -an | findstr :9001")
                print("      确保端口9001和9002未被占用")
            
            print()
        
        # 一键修复脚本
        print("🚀 一键启动所有服务:")
        print("   运行脚本: scripts\\database_startup\\all_databases_startup.bat")
        print("   验证脚本: python scripts\\database_startup\\verify_all_databases.py")
        
    def run_diagnosis(self):
        """运行完整诊断"""
        print("🚀 启动数据库连接诊断")
        print("="*80)
        
        self.check_redis_connection()
        self.check_mysql_connection()  
        self.check_clickhouse_connection()
        self.check_minio_connection()
        
        self.generate_fix_suggestions()
        
        # 生成诊断报告
        report = {
            'timestamp': self.start_time.isoformat(),
            'summary': {
                'total_services': len(self.results),
                'working_services': sum(1 for r in self.results.values() if r['status'] == 'OK'),
                'failed_services': sum(1 for r in self.results.values() if r['status'] == 'FAIL'),
            },
            'details': self.results
        }
        
        report_file = f"数据库连接诊断报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\n📄 详细诊断报告已保存: {report_file}")
        
        return report

def main():
    """主函数"""
    diagnostic = DatabaseConnectionDiagnostic()
    report = diagnostic.run_diagnosis()
    
    # 返回诊断结果
    return report

if __name__ == "__main__":
    main()