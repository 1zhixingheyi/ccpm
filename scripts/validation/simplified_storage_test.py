"""
简化版存储系统测试
专门针对L_前缀架构的基础存储功能测试
无需复杂的接口管理器，直接测试统一存储管理器

Author: 量化交易系统开发团队  
Created: 2025-09-02
Version: v1.0
Status: 测试版本
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path
import pandas as pd
import traceback
import sys

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

try:
    # 仅导入统一存储管理器
    from L_STORAGE.managers.unified_storage_manager import (
        UnifiedStorageManager, 
        StorageConfig,
        DataType,
        StorageLayer
    )
    storage_manager_available = True
except ImportError as e:
    logging.error(f"导入统一存储管理器失败: {e}")
    storage_manager_available = False
    sys.exit(1)

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/simplified_storage_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SimplifiedStorageTester:
    """简化版存储测试器"""
    
    def __init__(self):
        """初始化测试器"""
        self.storage_manager = None
        self.test_results = []
        
    async def initialize(self):
        """初始化存储管理器"""
        try:
            logger.info("正在初始化统一存储管理器...")
            
            # 创建存储配置
            config = StorageConfig(
                redis_host="localhost",
                redis_port=6379,
                redis_password=None,
                clickhouse_host="localhost", 
                clickhouse_port=8123,  # 使用HTTP端口
                clickhouse_password="860721",
                mysql_host="localhost",
                mysql_port=3306,
                mysql_password="860721",
                mysql_database="lianghua_mysql",
                minio_host="localhost",
                minio_port=9000,  # 使用API端口
                minio_access_key="lianghua_minio",
                minio_secret_key="liuyan860721"
            )
            
            # 初始化存储管理器
            self.storage_manager = UnifiedStorageManager(config)
            connected = await self.storage_manager.connect_all()
            
            if connected:
                logger.info("统一存储管理器初始化成功")
                return True
            else:
                logger.error("统一存储管理器初始化失败")
                return False
                
        except Exception as e:
            logger.error(f"初始化失败: {e}")
            logger.error(traceback.format_exc())
            return False
    
    async def test_basic_storage_operations(self) -> Dict[str, Any]:
        """测试基础存储操作"""
        test_start_time = datetime.now()
        
        test_result = {
            'test_name': 'basic_storage_operations',
            'test_time': test_start_time.isoformat(),
            'success': False,
            'tests_performed': [],
            'storage_stats': {},
            'response_time_ms': 0,
            'error_message': None
        }
        
        try:
            logger.info("开始基础存储操作测试...")
            
            # 测试数据集
            test_data_sets = {
                'cache_test': {
                    'data_type': DataType.CACHE_DATA,
                    'data': {'test': True, 'timestamp': datetime.now().isoformat()},
                    'ttl': 60
                },
                'market_data_test': {
                    'data_type': DataType.MARKET_DATA,
                    'data': {
                        'symbol': '000001.SZ',
                        'price': 10.5,
                        'volume': 1000000,
                        'timestamp': datetime.now().isoformat()
                    },
                    'ttl': 3600
                },
                'strategy_result_test': {
                    'data_type': DataType.STRATEGY_RESULT,
                    'data': {
                        'strategy_name': 'test_strategy',
                        'signal': 'buy',
                        'confidence': 0.85,
                        'timestamp': datetime.now().isoformat()
                    },
                    'ttl': 1800
                },
                'user_data_test': {
                    'data_type': DataType.USER_DATA,
                    'data': {
                        'user_id': 'test_user',
                        'preferences': {'theme': 'dark', 'language': 'zh'},
                        'last_login': datetime.now().isoformat()
                    },
                    'ttl': None
                },
                'dataframe_test': {
                    'data_type': DataType.MARKET_DATA,
                    'data': pd.DataFrame({
                        'symbol': ['000001.SZ', '000002.SZ', '000003.SZ'],
                        'price': [10.5, 11.2, 9.8],
                        'volume': [1000, 1500, 800]
                    }),
                    'ttl': 1800
                }
            }
            
            # 1. 存储测试
            logger.info("  第1步: 存储测试...")
            store_results = []
            for key, config in test_data_sets.items():
                try:
                    result = await self.storage_manager.store(
                        key=f"test_{key}",
                        data=config['data'],
                        data_type=config['data_type'],
                        ttl=config['ttl']
                    )
                    
                    store_results.append({
                        'key': key,
                        'success': result.success,
                        'message': result.message,
                        'data_type': config['data_type'].value
                    })
                    
                    if result.success:
                        logger.info(f"    ✓ 存储成功: {key}")
                    else:
                        logger.warning(f"    ✗ 存储失败: {key} - {result.message}")
                        
                except Exception as e:
                    logger.error(f"    ✗ 存储异常: {key} - {e}")
                    store_results.append({
                        'key': key,
                        'success': False,
                        'message': str(e),
                        'data_type': config['data_type'].value
                    })
            
            test_result['tests_performed'].append({
                'operation': 'store',
                'results': store_results,
                'success_count': sum(1 for r in store_results if r['success'])
            })
            
            # 2. 检索测试
            logger.info("  第2步: 检索测试...")
            retrieve_results = []
            for key, config in test_data_sets.items():
                try:
                    result = await self.storage_manager.retrieve(
                        key=f"test_{key}",
                        data_type=config['data_type']
                    )
                    
                    retrieve_results.append({
                        'key': key,
                        'success': result.success,
                        'message': result.message,
                        'has_data': result.data is not None,
                        'data_type': config['data_type'].value
                    })
                    
                    if result.success and result.data is not None:
                        logger.info(f"    ✓ 检索成功: {key}")
                    else:
                        logger.warning(f"    ✗ 检索失败: {key} - {result.message}")
                        
                except Exception as e:
                    logger.error(f"    ✗ 检索异常: {key} - {e}")
                    retrieve_results.append({
                        'key': key,
                        'success': False,
                        'message': str(e),
                        'has_data': False,
                        'data_type': config['data_type'].value
                    })
            
            test_result['tests_performed'].append({
                'operation': 'retrieve',
                'results': retrieve_results,
                'success_count': sum(1 for r in retrieve_results if r['success'])
            })
            
            # 3. 存在性检查测试
            logger.info("  第3步: 存在性检查测试...")
            exists_results = []
            for key, config in test_data_sets.items():
                try:
                    result = await self.storage_manager.exists(f"test_{key}")
                    
                    exists_results.append({
                        'key': key,
                        'success': result.success,
                        'exists': result.data if result.success else False,
                        'message': result.message
                    })
                    
                    if result.success:
                        logger.info(f"    ✓ 存在性检查: {key} - {result.data}")
                    else:
                        logger.warning(f"    ✗ 存在性检查失败: {key}")
                        
                except Exception as e:
                    logger.error(f"    ✗ 存在性检查异常: {key} - {e}")
                    exists_results.append({
                        'key': key,
                        'success': False,
                        'exists': False,
                        'message': str(e)
                    })
            
            test_result['tests_performed'].append({
                'operation': 'exists',
                'results': exists_results,
                'success_count': sum(1 for r in exists_results if r['success'])
            })
            
            # 4. 层级命中率测试
            logger.info("  第4步: 层级命中率测试...")
            hit_test_results = []
            
            # 测试不同层级的查询
            for layer in [StorageLayer.HOT, StorageLayer.WARM, StorageLayer.COOL, StorageLayer.COLD]:
                try:
                    # 尝试从指定层级检索
                    result = await self.storage_manager.retrieve(
                        key="test_cache_test",
                        data_type=DataType.CACHE_DATA,
                        preferred_layer=layer
                    )
                    
                    hit_test_results.append({
                        'layer': layer.value,
                        'success': result.success,
                        'message': result.message
                    })
                    
                    if result.success:
                        logger.info(f"    ✓ {layer.value}层查询成功")
                    else:
                        logger.info(f"    - {layer.value}层查询无数据")
                        
                except Exception as e:
                    logger.error(f"    ✗ {layer.value}层查询异常: {e}")
                    hit_test_results.append({
                        'layer': layer.value,
                        'success': False,
                        'message': str(e)
                    })
            
            test_result['tests_performed'].append({
                'operation': 'layer_hit_test',
                'results': hit_test_results,
                'success_count': sum(1 for r in hit_test_results if r['success'])
            })
            
            # 5. 删除测试
            logger.info("  第5步: 删除测试...")
            delete_results = []
            for key, config in test_data_sets.items():
                try:
                    result = await self.storage_manager.delete(f"test_{key}")
                    
                    delete_results.append({
                        'key': key,
                        'success': result.success,
                        'message': result.message
                    })
                    
                    if result.success:
                        logger.info(f"    ✓ 删除成功: {key}")
                    else:
                        logger.warning(f"    ✗ 删除失败: {key}")
                        
                except Exception as e:
                    logger.error(f"    ✗ 删除异常: {key} - {e}")
                    delete_results.append({
                        'key': key,
                        'success': False,
                        'message': str(e)
                    })
            
            test_result['tests_performed'].append({
                'operation': 'delete',
                'results': delete_results,
                'success_count': sum(1 for r in delete_results if r['success'])
            })
            
            # 获取存储统计
            test_result['storage_stats'] = self.storage_manager.get_storage_stats()
            
            # 计算总体成功率
            total_operations = sum(len(t['results']) for t in test_result['tests_performed'])
            total_successes = sum(t['success_count'] for t in test_result['tests_performed'])
            
            success_rate = (total_successes / total_operations * 100) if total_operations > 0 else 0
            test_result['success'] = success_rate >= 80.0  # 80%以上算成功
            test_result['success_rate'] = f"{success_rate:.1f}%"
            test_result['response_time_ms'] = int((datetime.now() - test_start_time).total_seconds() * 1000)
            
            if test_result['success']:
                logger.info(f"  ✅ 基础存储操作测试通过 - 成功率: {success_rate:.1f}%")
            else:
                logger.warning(f"  ⚠️  基础存储操作测试部分失败 - 成功率: {success_rate:.1f}%")
                
        except Exception as e:
            test_result['error_message'] = f"测试异常: {str(e)}"
            test_result['response_time_ms'] = int((datetime.now() - test_start_time).total_seconds() * 1000)
            logger.error(f"基础存储操作测试异常: {e}")
            logger.error(traceback.format_exc())
        
        return test_result
    
    async def test_storage_layer_connectivity(self) -> Dict[str, Any]:
        """测试各存储层连接状态"""
        test_start_time = datetime.now()
        
        test_result = {
            'test_name': 'storage_layer_connectivity',
            'test_time': test_start_time.isoformat(),
            'success': False,
            'connectivity_results': {},
            'connected_layers': 0,
            'total_layers': 4,
            'response_time_ms': 0
        }
        
        try:
            logger.info("开始存储层连接测试...")
            
            # 检查各层连接状态
            connectivity_results = {}
            connected_count = 0
            
            for layer, manager in self.storage_manager.managers.items():
                try:
                    is_connected = manager.connected
                    connectivity_results[layer.value] = {
                        'connected': is_connected,
                        'manager_type': type(manager).__name__
                    }
                    
                    if is_connected:
                        connected_count += 1
                        logger.info(f"    ✓ {layer.value}层已连接 ({type(manager).__name__})")
                    else:
                        logger.warning(f"    ✗ {layer.value}层未连接 ({type(manager).__name__})")
                        
                except Exception as e:
                    logger.error(f"    ✗ {layer.value}层检查异常: {e}")
                    connectivity_results[layer.value] = {
                        'connected': False,
                        'error': str(e)
                    }
            
            test_result['connectivity_results'] = connectivity_results
            test_result['connected_layers'] = connected_count
            test_result['success'] = connected_count >= 2  # 至少2层连接算成功
            test_result['connection_rate'] = f"{(connected_count / 4 * 100):.1f}%"
            test_result['response_time_ms'] = int((datetime.now() - test_start_time).total_seconds() * 1000)
            
            if test_result['success']:
                logger.info(f"  ✅ 存储层连接测试通过 - {connected_count}/4层已连接")
            else:
                logger.warning(f"  ⚠️  存储层连接不足 - 仅{connected_count}/4层已连接")
                
        except Exception as e:
            test_result['error_message'] = f"连接测试异常: {str(e)}"
            test_result['response_time_ms'] = int((datetime.now() - test_start_time).total_seconds() * 1000)
            logger.error(f"存储层连接测试异常: {e}")
            logger.error(traceback.format_exc())
        
        return test_result
    
    async def run_comprehensive_test(self) -> Dict[str, Any]:
        """运行综合测试"""
        logger.info("开始统一存储管理器综合测试...")
        batch_start_time = datetime.now()
        
        # 1. 连接测试
        logger.info("第1阶段: 存储层连接测试")
        connectivity_result = await self.test_storage_layer_connectivity()
        
        # 2. 基础操作测试
        logger.info("第2阶段: 基础存储操作测试") 
        operations_result = await self.test_basic_storage_operations()
        
        batch_end_time = datetime.now()
        total_time_seconds = (batch_end_time - batch_start_time).total_seconds()
        
        # 综合评估
        connectivity_success = connectivity_result['success']
        operations_success = operations_result['success']
        overall_success = connectivity_success and operations_success
        
        # 生成综合报告
        comprehensive_report = {
            'test_summary': {
                'overall_success': overall_success,
                'connectivity_success': connectivity_success,
                'operations_success': operations_success,
                'connected_layers': connectivity_result['connected_layers'],
                'total_layers': connectivity_result['total_layers'],
                'operations_success_rate': operations_result.get('success_rate', '0.0%'),
                'total_time_seconds': total_time_seconds
            },
            'test_start_time': batch_start_time.isoformat(),
            'test_end_time': batch_end_time.isoformat(),
            'connectivity_test': connectivity_result,
            'operations_test': operations_result,
            'storage_stats': operations_result.get('storage_stats', {}),
            'recommendations': []
        }
        
        # 生成建议
        if not connectivity_success:
            comprehensive_report['recommendations'].append("检查数据库服务是否正常启动")
        if not operations_success:
            comprehensive_report['recommendations'].append("检查存储层配置和权限设置")
        if overall_success:
            comprehensive_report['recommendations'].append("系统运行正常，可以开始接口测试")
        
        # 保存结果
        await self._save_test_results(comprehensive_report)
        
        # 输出总结
        logger.info("\n" + "="*80)
        logger.info("统一存储管理器综合测试完成!")
        logger.info(f"连接测试: {'✓ 通过' if connectivity_success else '✗ 失败'}")
        logger.info(f"操作测试: {'✓ 通过' if operations_success else '✗ 失败'}")
        logger.info(f"已连接存储层: {connectivity_result['connected_layers']}/4")
        logger.info(f"操作成功率: {operations_result.get('success_rate', '0.0%')}")
        logger.info(f"总耗时: {total_time_seconds:.1f}秒")
        logger.info(f"整体评估: {'✅ 系统就绪' if overall_success else '⚠️  需要检查'}")
        logger.info("="*80)
        
        return comprehensive_report
    
    async def _save_test_results(self, test_report: Dict[str, Any]):
        """保存测试结果"""
        try:
            results_dir = Path("test_results")
            results_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 保存详细结果
            detailed_file = results_dir / f"storage_test_detailed_{timestamp}.json"
            with open(detailed_file, 'w', encoding='utf-8') as f:
                json.dump(test_report, f, indent=2, ensure_ascii=False)
            
            # 保存简化报告
            summary_report = {
                'test_summary': test_report['test_summary'],
                'test_time': test_report['test_start_time'],
                'recommendations': test_report.get('recommendations', []),
                'storage_stats': test_report.get('storage_stats', {})
            }
            
            summary_file = results_dir / f"storage_test_summary_{timestamp}.json"
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary_report, f, indent=2, ensure_ascii=False)
            
            logger.info(f"测试结果已保存到:")
            logger.info(f"  - 详细结果: {detailed_file}")
            logger.info(f"  - 摘要报告: {summary_file}")
            
        except Exception as e:
            logger.error(f"保存测试结果失败: {e}")
    
    async def cleanup(self):
        """清理资源"""
        try:
            if self.storage_manager:
                await self.storage_manager.disconnect_all()
            logger.info("资源清理完成")
        except Exception as e:
            logger.error(f"资源清理失败: {e}")


async def main():
    """主测试函数"""
    tester = SimplifiedStorageTester()
    
    try:
        # 初始化测试器
        if not await tester.initialize():
            logger.error("测试器初始化失败，退出测试")
            return 1
        
        # 运行综合测试
        report = await tester.run_comprehensive_test()
        
        # 返回结果
        if report['test_summary']['overall_success']:
            logger.info("✅ 所有测试通过，存储系统已就绪")
            return 0
        else:
            logger.warning("⚠️  部分测试失败，需要检查配置")
            return 1
    
    except KeyboardInterrupt:
        logger.info("用户中断测试")
        return 1
    except Exception as e:
        logger.error(f"测试过程异常: {e}")
        logger.error(traceback.format_exc())
        return 1
    finally:
        await tester.cleanup()


if __name__ == "__main__":
    # 确保必要目录存在
    Path("logs").mkdir(exist_ok=True)
    Path("test_results").mkdir(exist_ok=True)
    
    # 运行测试
    exit_code = asyncio.run(main())
    sys.exit(exit_code)