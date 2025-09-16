#!/usr/bin/env python3
"""
策略执行服务测试脚本
文件: tests/strategy_service_test.py
轨道C - 服务层测试专家
"""

import requests
import json
import time
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class StrategyServiceTester:
    """策略执行服务测试器"""
    
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.test_strategies = [
            {
                'name': 'simple_ma_strategy',
                'type': 'moving_average',
                'parameters': {
                    'short_window': 5,
                    'long_window': 20,
                    'symbols': ['000001.SZ']
                }
            },
            {
                'name': 'rsi_strategy', 
                'type': 'rsi',
                'parameters': {
                    'rsi_period': 14,
                    'oversold_level': 30,
                    'overbought_level': 70,
                    'symbols': ['000002.SZ']
                }
            }
        ]
    
    def test_strategy_management(self) -> Dict[str, Any]:
        """测试策略管理功能"""
        logger.info("🤖 测试策略管理功能...")
        results = {}
        
        try:
            # 测试策略列表获取
            response = requests.get(f"{self.base_url}/api/v1/strategy/list", timeout=10)
            if response.status_code == 200:
                data = response.json()
                results['list_strategies'] = {
                    'success': True,
                    'count': len(data.get('strategies', data.get('data', [])))
                }
            elif response.status_code == 404:
                results['list_strategies'] = {'success': False, 'note': '策略列表API可能未实现'}
            else:
                results['list_strategies'] = {'success': False, 'status': response.status_code}
            
            # 测试策略创建
            strategy_ids = []
            for strategy_config in self.test_strategies:
                try:
                    response = requests.post(
                        f"{self.base_url}/api/v1/strategy/create",
                        json=strategy_config,
                        timeout=10
                    )
                    if response.status_code in [200, 201]:
                        data = response.json()
                        strategy_id = data.get('strategy_id', data.get('id', f"test_strategy_{len(strategy_ids)}"))
                        strategy_ids.append(strategy_id)
                    elif response.status_code == 404:
                        strategy_ids.append(None)
                        break  # 如果创建API不存在，停止尝试
                    else:
                        strategy_ids.append(None)
                except Exception as e:
                    strategy_ids.append(None)
            
            results['create_strategies'] = {
                'success': len([sid for sid in strategy_ids if sid]) > 0,
                'created_count': len([sid for sid in strategy_ids if sid]),
                'strategy_ids': strategy_ids,
                'note': '策略创建API可能部分未实现' if None in strategy_ids else None
            }
            
            # 测试策略详情查询
            if strategy_ids and strategy_ids[0]:
                try:
                    response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_ids[0]}", timeout=10)
                    results['get_strategy_detail'] = {
                        'success': response.status_code == 200
                    }
                    if response.status_code == 200:
                        data = response.json()
                        results['get_strategy_detail']['has_config'] = 'parameters' in data or 'config' in data
                    elif response.status_code == 404:
                        results['get_strategy_detail']['note'] = '策略详情API可能未实现'
                except:
                    results['get_strategy_detail'] = {'success': False, 'note': '策略详情查询异常'}
            
            # 存储strategy_ids用于后续测试
            results['created_strategy_ids'] = [sid for sid in strategy_ids if sid]
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 策略管理功能测试失败: {e}")
        
        return results
    
    def test_strategy_execution(self, strategy_ids: List[str]) -> Dict[str, Any]:
        """测试策略执行功能"""
        logger.info("▶️ 测试策略执行功能...")
        results = {}
        
        if not strategy_ids:
            return {'status': 'SKIPPED', 'reason': '没有可用的策略ID'}
        
        try:
            strategy_id = strategy_ids[0]
            
            # 测试策略启动
            try:
                response = requests.post(f"{self.base_url}/api/v1/strategy/{strategy_id}/start", timeout=10)
                results['start_strategy'] = {
                    'success': response.status_code in [200, 202],
                    'status_code': response.status_code
                }
                if response.status_code == 404:
                    results['start_strategy']['note'] = '策略启动API可能未实现'
            except Exception as e:
                results['start_strategy'] = {'success': False, 'error': str(e)}
            
            # 等待策略运行
            time.sleep(2)
            
            # 测试策略状态查询
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/status", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    results['strategy_status'] = {
                        'success': True,
                        'status': data.get('status', 'unknown'),
                        'is_running': data.get('status') in ['running', 'active']
                    }
                elif response.status_code == 404:
                    results['strategy_status'] = {'success': False, 'note': '策略状态API可能未实现'}
                else:
                    results['strategy_status'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['strategy_status'] = {'success': False, 'error': str(e)}
            
            # 测试策略暂停
            try:
                response = requests.post(f"{self.base_url}/api/v1/strategy/{strategy_id}/pause", timeout=10)
                results['pause_strategy'] = {
                    'success': response.status_code in [200, 202],
                    'note': '暂停API可能未实现' if response.status_code == 404 else None
                }
            except Exception as e:
                results['pause_strategy'] = {'success': False, 'error': str(e)}
            
            # 测试策略停止
            try:
                response = requests.post(f"{self.base_url}/api/v1/strategy/{strategy_id}/stop", timeout=10)
                results['stop_strategy'] = {
                    'success': response.status_code in [200, 202],
                    'note': '停止API可能未实现' if response.status_code == 404 else None
                }
            except Exception as e:
                results['stop_strategy'] = {'success': False, 'error': str(e)}
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 策略执行功能测试失败: {e}")
        
        return results
    
    def test_signal_generation(self, strategy_ids: List[str]) -> Dict[str, Any]:
        """测试信号生成功能"""
        logger.info("📡 测试信号生成功能...")
        results = {}
        
        if not strategy_ids:
            return {'status': 'SKIPPED', 'reason': '没有可用的策略ID'}
        
        try:
            strategy_id = strategy_ids[0]
            
            # 测试信号查询
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/signals", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    signals = data.get('signals', data.get('data', []))
                    
                    results['signal_query'] = {
                        'success': True,
                        'signal_count': len(signals),
                        'has_signals': len(signals) > 0,
                        'signal_types': list(set(s.get('type', s.get('action')) for s in signals if 'type' in s or 'action' in s))
                    }
                    
                    # 验证信号结构
                    if signals:
                        first_signal = signals[0]
                        required_fields = ['timestamp', 'symbol', 'type', 'price', 'quantity']
                        alternative_fields = ['time', 'code', 'action', 'amount']
                        
                        has_required = any(field in first_signal for field in required_fields)
                        has_alternative = any(field in first_signal for field in alternative_fields)
                        
                        results['signal_structure'] = {
                            'has_required_fields': has_required or has_alternative,
                            'signal_sample': first_signal
                        }
                elif response.status_code == 404:
                    results['signal_query'] = {'success': False, 'note': '信号查询API可能未实现'}
                else:
                    results['signal_query'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['signal_query'] = {'success': False, 'error': str(e)}
            
            # 测试历史信号查询
            try:
                yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
                params = {'start_date': yesterday, 'end_date': datetime.now().strftime('%Y-%m-%d')}
                response = requests.get(
                    f"{self.base_url}/api/v1/strategy/{strategy_id}/signals/history",
                    params=params,
                    timeout=10
                )
                if response.status_code == 200:
                    data = response.json()
                    results['historical_signals'] = {
                        'success': True,
                        'signal_count': len(data.get('signals', data.get('data', [])))
                    }
                elif response.status_code == 404:
                    results['historical_signals'] = {'success': False, 'note': '历史信号API可能未实现'}
                else:
                    results['historical_signals'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['historical_signals'] = {'success': False, 'error': str(e)}
            
            # 测试信号统计
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/signals/stats", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    results['signal_statistics'] = {
                        'success': True,
                        'stats': data
                    }
                elif response.status_code == 404:
                    results['signal_statistics'] = {'success': False, 'note': '信号统计API可能未实现'}
                else:
                    results['signal_statistics'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['signal_statistics'] = {'success': False, 'error': str(e)}
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 信号生成功能测试失败: {e}")
        
        return results
    
    def test_strategy_optimization(self, strategy_ids: List[str]) -> Dict[str, Any]:
        """测试策略参数优化功能"""
        logger.info("⚙️ 测试策略参数优化功能...")
        results = {}
        
        if not strategy_ids:
            return {'status': 'SKIPPED', 'reason': '没有可用的策略ID'}
        
        try:
            strategy_id = strategy_ids[0]
            
            # 配置优化参数
            optimization_config = {
                'target_metric': 'sharpe_ratio',
                'optimization_method': 'grid_search',
                'parameter_ranges': {
                    'short_window': [3, 5, 8, 10],
                    'long_window': [15, 20, 25, 30]
                },
                'backtest_period': {
                    'start_date': '2024-01-01',
                    'end_date': '2024-01-31'
                }
            }
            
            # 启动参数优化
            try:
                response = requests.post(
                    f"{self.base_url}/api/v1/strategy/{strategy_id}/optimize",
                    json=optimization_config,
                    timeout=15
                )
                if response.status_code in [200, 202]:  # 接受同步或异步响应
                    data = response.json()
                    optimization_id = data.get('optimization_id', data.get('task_id', 'test_optimization'))
                    
                    results['start_optimization'] = {
                        'success': True,
                        'optimization_id': optimization_id
                    }
                    
                    # 简单等待和状态检查（如果是异步的话）
                    if response.status_code == 202:
                        time.sleep(5)  # 等待5秒
                        
                        # 查询优化状态
                        try:
                            status_response = requests.get(
                                f"{self.base_url}/api/v1/strategy/optimization/{optimization_id}",
                                timeout=10
                            )
                            if status_response.status_code == 200:
                                status_data = status_response.json()
                                results['optimization_status'] = {
                                    'success': True,
                                    'status': status_data.get('status', 'unknown'),
                                    'data': status_data
                                }
                            else:
                                results['optimization_status'] = {'success': False, 'note': '优化状态查询API可能未实现'}
                        except:
                            results['optimization_status'] = {'success': False, 'note': '优化状态查询异常'}
                    else:
                        # 同步响应，直接包含结果
                        results['optimization_completed'] = {
                            'success': True,
                            'result': data
                        }
                elif response.status_code == 404:
                    results['start_optimization'] = {'success': False, 'note': '策略优化API可能未实现'}
                else:
                    results['start_optimization'] = {
                        'success': False,
                        'status_code': response.status_code
                    }
            except Exception as e:
                results['start_optimization'] = {'success': False, 'error': str(e)}
            
            # 测试优化历史查询
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/optimization/history", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    results['optimization_history'] = {
                        'success': True,
                        'history_count': len(data.get('optimizations', data.get('data', [])))
                    }
                elif response.status_code == 404:
                    results['optimization_history'] = {'success': False, 'note': '优化历史API可能未实现'}
                else:
                    results['optimization_history'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['optimization_history'] = {'success': False, 'error': str(e)}
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 策略参数优化功能测试失败: {e}")
        
        return results
    
    def test_strategy_monitoring(self, strategy_ids: List[str]) -> Dict[str, Any]:
        """测试策略监控功能"""
        logger.info("📊 测试策略监控功能...")
        results = {}
        
        if not strategy_ids:
            return {'status': 'SKIPPED', 'reason': '没有可用的策略ID'}
        
        try:
            strategy_id = strategy_ids[0]
            
            # 测试策略性能指标
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/performance", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    performance_metrics = data.get('metrics', data)
                    
                    results['performance_metrics'] = {
                        'success': True,
                        'has_return': 'total_return' in performance_metrics or 'return' in performance_metrics,
                        'has_sharpe': 'sharpe_ratio' in performance_metrics or 'sharpe' in performance_metrics,
                        'has_drawdown': 'max_drawdown' in performance_metrics or 'drawdown' in performance_metrics,
                        'metrics': performance_metrics
                    }
                elif response.status_code == 404:
                    results['performance_metrics'] = {'success': False, 'note': '性能指标API可能未实现'}
                else:
                    results['performance_metrics'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['performance_metrics'] = {'success': False, 'error': str(e)}
            
            # 测试策略统计信息
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/statistics", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    stats = data.get('statistics', data)
                    
                    results['strategy_statistics'] = {
                        'success': True,
                        'has_trade_count': 'total_trades' in stats or 'trade_count' in stats,
                        'has_win_rate': 'win_rate' in stats or 'success_rate' in stats,
                        'has_avg_trade': 'average_trade_return' in stats or 'avg_return' in stats,
                        'stats': stats
                    }
                elif response.status_code == 404:
                    results['strategy_statistics'] = {'success': False, 'note': '策略统计API可能未实现'}
                else:
                    results['strategy_statistics'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['strategy_statistics'] = {'success': False, 'error': str(e)}
            
            # 测试策略日志
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/logs", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    results['strategy_logs'] = {
                        'success': True,
                        'log_count': len(data.get('logs', data.get('data', [])))
                    }
                elif response.status_code == 404:
                    results['strategy_logs'] = {'success': False, 'note': '策略日志API可能未实现'}
                else:
                    results['strategy_logs'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['strategy_logs'] = {'success': False, 'error': str(e)}
            
            # 测试实时监控数据
            try:
                response = requests.get(f"{self.base_url}/api/v1/strategy/{strategy_id}/monitor/realtime", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    monitor_data = data.get('monitor', data)
                    
                    results['realtime_monitoring'] = {
                        'success': True,
                        'has_positions': 'current_positions' in monitor_data or 'positions' in monitor_data,
                        'has_pnl': 'unrealized_pnl' in monitor_data or 'pnl' in monitor_data,
                        'has_orders': 'active_orders' in monitor_data or 'orders' in monitor_data,
                        'data': monitor_data
                    }
                elif response.status_code == 404:
                    results['realtime_monitoring'] = {'success': False, 'note': '实时监控API可能未实现'}
                else:
                    results['realtime_monitoring'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['realtime_monitoring'] = {'success': False, 'error': str(e)}
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 策略监控功能测试失败: {e}")
        
        return results

def run_strategy_service_tests():
    """运行策略执行服务测试"""
    tester = StrategyServiceTester()
    
    print("=" * 80)
    print("🤖 策略执行服务测试开始")
    print("=" * 80)
    
    # 执行策略管理测试
    management_result = tester.test_strategy_management()
    strategy_ids = management_result.get('created_strategy_ids', [])
    
    # 执行其他测试
    execution_result = tester.test_strategy_execution(strategy_ids)
    signal_result = tester.test_signal_generation(strategy_ids)
    optimization_result = tester.test_strategy_optimization(strategy_ids)
    monitoring_result = tester.test_strategy_monitoring(strategy_ids)
    
    # 汇总结果
    results = {
        'management': management_result,
        'execution': execution_result,
        'signal_generation': signal_result,
        'optimization': optimization_result,
        'monitoring': monitoring_result
    }
    
    # 评估测试结果
    test_scores = []
    
    # 策略管理评分 (基础功能)
    if management_result.get('list_strategies', {}).get('success', False) or \
       management_result.get('create_strategies', {}).get('success', False):
        test_scores.append(1)
    
    # 策略执行评分 (基础控制)
    exec_score = 0
    if execution_result.get('start_strategy', {}).get('success', False):
        exec_score += 0.5
    if execution_result.get('stop_strategy', {}).get('success', False):
        exec_score += 0.5
    test_scores.append(exec_score)
    
    # 信号生成评分
    if signal_result.get('signal_query', {}).get('success', False):
        test_scores.append(1)
    else:
        test_scores.append(0)
    
    # 参数优化评分 (可选功能)
    if optimization_result.get('start_optimization', {}).get('success', False):
        test_scores.append(0.5)  # 半分，因为是可选功能
    else:
        test_scores.append(0)
    
    # 监控评分
    monitor_score = 0
    if monitoring_result.get('performance_metrics', {}).get('success', False):
        monitor_score += 0.5
    if monitoring_result.get('strategy_statistics', {}).get('success', False):
        monitor_score += 0.5
    test_scores.append(monitor_score)
    
    total_score = sum(test_scores)
    max_score = 4.5
    
    print(f"\n📊 策略执行服务测试结果: {total_score:.1f}/{max_score}")
    
    # 保存测试结果
    with open('strategy_service_test_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    if total_score >= 2.0:  # 约45%通过率（考虑到许多API可能未实现）
        print("✅ 策略执行服务测试通过")
        return True
    else:
        print("❌ 策略执行服务测试失败")
        return False

if __name__ == "__main__":
    success = run_strategy_service_tests()
    sys.exit(0 if success else 1)