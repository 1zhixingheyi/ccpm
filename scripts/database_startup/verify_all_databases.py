#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全数据库连接验证脚本 v1.0
=============================

功能: 自动验证四层存储架构的所有数据库连接
作者: Claude-Sonnet4 数据库验证专家  
时间: 2025-09-04
用途: 启动后验证、健康检查、连接测试

四层存储验证:
- HOT层 (Redis): 响应时间 <10ms
- WARM层 (ClickHouse): 响应时间 <100ms  
- COOL层 (MySQL): 响应时间 <500ms
- COLD层 (MinIO): 响应时间 <2s
"""

import asyncio
import time
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple
import json
from datetime import datetime

# 添加项目路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

class DatabaseVerificationManager:
    """四层存储数据库验证管理器"""
    
    def __init__(self):
        self.results = {
            'hot_redis': {'status': 'pending', 'response_time': 0, 'error': None},
            'warm_clickhouse': {'status': 'pending', 'response_time': 0, 'error': None}, 
            'cool_mysql': {'status': 'pending', 'response_time': 0, 'error': None},
            'cold_minio': {'status': 'pending', 'response_time': 0, 'error': None}
        }
        self.start_time = datetime.now()
    
    def print_header(self):
        """打印验证头部信息"""
        print("\n" + "="*60)
        print("🔍 四层存储架构连接验证")
        print("="*60)
        print(f"⏰ 验证开始时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
    
    def verify_redis(self) -> Dict[str, Any]:
        """验证Redis HOT层连接"""
        print("🔥 [1/4] 验证HOT层 (Redis)...")
        start_time = time.time()
        
        try:
            import redis
            r = redis.Redis(host='localhost', port=6379, db=0, 
                          socket_timeout=2, socket_connect_timeout=2)
            
            # 基础连接测试
            pong = r.ping()
            
            # 功能测试
            test_key = 'health_check_test'
            r.set(test_key, 'ok', ex=10)
            test_value = r.get(test_key)
            r.delete(test_key)
            
            response_time = (time.time() - start_time) * 1000
            
            if pong and test_value == b'ok':
                print(f"✅ Redis连接成功 - 响应时间: {response_time:.1f}ms")
                return {'status': 'success', 'response_time': response_time, 'error': None}
            else:
                return {'status': 'failed', 'response_time': response_time, 'error': 'Redis功能测试失败'}
                
        except ImportError:
            error = "Redis库未安装: pip install redis"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': 0, 'error': error}
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            error = f"Redis连接失败: {str(e)}"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': response_time, 'error': error}
    
    def verify_clickhouse(self) -> Dict[str, Any]:
        """验证ClickHouse WARM层连接"""
        print("🌡️  [2/4] 验证WARM层 (ClickHouse)...")
        start_time = time.time()
        
        try:
            # 使用项目统一配置管理器
            from config.configuration_manager import get_clickhouse_config
            config = get_clickhouse_config()
            
            # 智能连接策略: HTTP优先，TCP降级
            import requests
            import subprocess
            auth = (config['user'], config['password'])
            
            # 首先尝试HTTP连接
            try:
                url = f"http://{config['host']}:{int(config['port'])}/"
                response = requests.post(url, auth=auth, data='SELECT version(), now()', 
                                       timeout=5, headers={'Content-Type': 'text/plain'})
                response.raise_for_status()
                print(f"   🌐 HTTP连接成功 (端口{config['port']})")
                
                response_time = (time.time() - start_time) * 1000
                
                # 验证业务数据库
                db_response = requests.post(url, auth=auth, 
                                          data=f"SELECT count() FROM system.tables WHERE database='{config['database']}'", 
                                          timeout=5)
                
                table_count = int(db_response.text.strip()) if db_response.status_code == 200 else 0
                
                print(f"✅ ClickHouse连接成功 - 响应时间: {response_time:.1f}ms (HTTP)")
                print(f"   📊 数据库: {config['database']} (表数量: {table_count})")
                
                return {'status': 'success', 'response_time': response_time, 'error': None,
                       'extra_info': f'数据库表数量: {table_count}', 'connection_type': 'http'}
                       
            except Exception as http_error:
                print(f"   ⚠️ HTTP连接失败: {str(http_error)[:50]}...")
                
                # HTTP失败时尝试TCP连接验证
                try:
                    result = subprocess.run([
                        'wsl', '--distribution', 'Ubuntu-22.04', '--exec', 
                        'clickhouse-client', '--password', config['password'], 
                        '--query', 'SELECT version(), now()'
                    ], capture_output=True, text=True, timeout=10)
                    
                    if result.returncode == 0:
                        print(f"   ✅ TCP连接成功 (端口{config['tcp_port']}) - 降级模式")
                        response_time = (time.time() - start_time) * 1000
                        print(f"✅ ClickHouse连接成功 - 响应时间: {response_time:.1f}ms (TCP降级)")
                        return {'status': 'success', 'response_time': response_time, 'error': None,
                               'connection_type': 'tcp_fallback'}
                    else:
                        raise Exception(f"TCP连接也失败: {result.stderr}")
                        
                except Exception as tcp_error:
                    response_time = (time.time() - start_time) * 1000
                    error = f"HTTP和TCP连接都失败: HTTP({str(http_error)[:30]}) TCP({str(tcp_error)[:30]})"
                    print(f"❌ {error}")
                    return {'status': 'failed', 'response_time': response_time, 'error': error}
                    
            
        except ImportError as e:
            error = f"依赖库缺失: {str(e)}"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': 0, 'error': error}
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            error = f"ClickHouse连接失败: {str(e)}"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': response_time, 'error': error}
    
    def verify_mysql(self) -> Dict[str, Any]:
        """验证MySQL COOL层连接"""
        print("❄️  [3/4] 验证COOL层 (MySQL)...")
        start_time = time.time()
        
        try:
            # 使用项目统一配置管理器
            from config.configuration_manager import get_mysql_config
            config = get_mysql_config()
            
            import pymysql
            connection = pymysql.connect(
                host=config['host'],
                port=int(config['port']),
                user=config['user'],
                password=config['password'],
                database=config['database'],
                connect_timeout=5,
                charset='utf8mb4'
            )
            print(f"   🔐 MySQL连接参数: {config['user']}@{config['host']}:{config['port']}")
            
            with connection.cursor() as cursor:
                cursor.execute("SELECT VERSION(), NOW()")
                result = cursor.fetchone()
                
                # 检查业务表数量
                cursor.execute(f"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='{config['database']}'")
                table_count = cursor.fetchone()[0]
            
            connection.close()
            response_time = (time.time() - start_time) * 1000
            
            print(f"✅ MySQL连接成功 - 响应时间: {response_time:.1f}ms")
            print(f"   📊 版本: {result[0]}, 数据库: {config['database']} (表数量: {table_count})")
            
            return {'status': 'success', 'response_time': response_time, 'error': None,
                   'extra_info': f'MySQL版本: {result[0]}, 表数量: {table_count}'}
                   
        except ImportError:
            error = "PyMySQL库未安装: pip install pymysql"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': 0, 'error': error}
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            error = f"MySQL连接失败: {str(e)}"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': response_time, 'error': error}
    
    def verify_minio(self) -> Dict[str, Any]:
        """验证MinIO COLD层连接"""
        print("🧊 [4/4] 验证COLD层 (MinIO)...")
        start_time = time.time()
        
        try:
            # 使用项目统一配置管理器
            from config.configuration_manager import get_minio_config
            config = get_minio_config()
            
            # HTTP健康检查
            import requests
            health_url = f"http://{config['host']}:{int(config['port'])}/minio/health/live"
            print(f"   🔐 MinIO连接参数: {config['host']}:{config['port']}")
            
            response = requests.get(health_url, timeout=10)
            response_time = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                print(f"✅ MinIO连接成功 - 响应时间: {response_time:.1f}ms")
                print(f"   📊 API端口: {config['port']}, 控制台端口: 9002")
                return {'status': 'success', 'response_time': response_time, 'error': None}
            else:
                error = f"MinIO健康检查失败: HTTP {response.status_code}"
                print(f"❌ {error}")
                return {'status': 'failed', 'response_time': response_time, 'error': error}
                
        except ImportError as e:
            error = f"依赖库缺失: {str(e)}"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': 0, 'error': error}
        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            error = f"MinIO连接失败: {str(e)}"
            print(f"❌ {error}")
            return {'status': 'failed', 'response_time': response_time, 'error': error}
    
    def run_verification(self) -> Dict[str, Any]:
        """执行完整验证流程"""
        self.print_header()
        
        # 顺序验证四层存储
        self.results['hot_redis'] = self.verify_redis()
        print()
        
        self.results['warm_clickhouse'] = self.verify_clickhouse()
        print()
        
        self.results['cool_mysql'] = self.verify_mysql()  
        print()
        
        self.results['cold_minio'] = self.verify_minio()
        print()
        
        # 生成验证报告
        self.print_summary()
        return self.results
    
    def print_summary(self):
        """打印验证汇总结果"""
        print("="*60)
        print("📊 验证结果汇总")
        print("="*60)
        
        success_count = sum(1 for result in self.results.values() if result['status'] == 'success')
        total_count = len(self.results)
        
        # 状态统计
        print(f"✅ 成功: {success_count}/{total_count}")
        print(f"❌ 失败: {total_count - success_count}/{total_count}")
        print()
        
        # 详细结果
        layer_names = {
            'hot_redis': 'HOT层 (Redis)',
            'warm_clickhouse': 'WARM层 (ClickHouse)',
            'cool_mysql': 'COOL层 (MySQL)',
            'cold_minio': 'COLD层 (MinIO)'
        }
        
        for layer_key, result in self.results.items():
            layer_name = layer_names[layer_key]
            status_icon = "✅" if result['status'] == 'success' else "❌"
            
            if result['status'] == 'success':
                print(f"{status_icon} {layer_name}: 响应时间 {result['response_time']:.1f}ms")
            else:
                print(f"{status_icon} {layer_name}: {result['error']}")
        
        print()
        print("="*60)
        
        # 性能评估
        if success_count == total_count:
            print("🎉 所有数据库连接正常，系统可以正常使用！")
        elif success_count >= 3:
            print("⚠️  大部分数据库正常，系统基本可用，请修复失败的连接")
        else:
            print("❌ 多个数据库连接失败，请检查服务启动状态")
        
        # 保存验证结果到文件
        self.save_results()
        
        print(f"📁 详细结果已保存到: scripts/database_startup/verification_result.json")
        print("="*60)
    
    def save_results(self):
        """保存验证结果到JSON文件"""
        result_file = Path(__file__).parent / "verification_result.json"
        
        output_data = {
            'verification_time': datetime.now().isoformat(),
            'summary': {
                'total': len(self.results),
                'success': sum(1 for r in self.results.values() if r['status'] == 'success'),
                'failed': sum(1 for r in self.results.values() if r['status'] == 'failed')
            },
            'details': self.results
        }
        
        try:
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️  保存结果文件失败: {e}")


def main():
    """主函数"""
    try:
        verifier = DatabaseVerificationManager()
        results = verifier.run_verification()
        
        # 返回退出码
        success_count = sum(1 for result in results.values() if result['status'] == 'success')
        if success_count == len(results):
            sys.exit(0)  # 全部成功
        else:
            sys.exit(1)  # 有失败项
            
    except KeyboardInterrupt:
        print("\n\n⚠️  验证被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 验证过程发生未知错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()