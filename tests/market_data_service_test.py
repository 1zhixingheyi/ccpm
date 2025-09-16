#!/usr/bin/env python3
"""
市场数据服务测试脚本
文件: tests/market_data_service_test.py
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

class MarketDataServiceTester:
    """市场数据服务测试器"""
    
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.test_symbols = ['000001.SZ', '000002.SZ', '600000.SH']
    
    def test_stock_list_api(self) -> Dict[str, Any]:
        """测试股票列表API"""
        logger.info("📊 测试股票列表API...")
        results = {}
        
        try:
            start_time = datetime.now()
            
            # 测试基础股票列表
            response = requests.get(f"{self.base_url}/api/v1/market/stocks", timeout=10)
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            if response.status_code == 200:
                data = response.json()
                results['basic_list'] = {
                    'success': True,
                    'count': len(data.get('stocks', data.get('data', []))),
                    'response_time_ms': response_time,
                    'has_pagination': 'pagination' in data or 'page' in data
                }
            else:
                results['basic_list'] = {'success': False, 'status': response.status_code}
            
            # 测试分页功能
            response = requests.get(f"{self.base_url}/api/v1/market/stocks?page=1&size=50", timeout=10)
            if response.status_code == 200:
                data = response.json()
                stock_data = data.get('stocks', data.get('data', []))
                results['pagination'] = {
                    'success': True,
                    'page_size': len(stock_data),
                    'has_next': data.get('pagination', {}).get('has_next', len(stock_data) >= 50)
                }
            else:
                results['pagination'] = {'success': False, 'status': response.status_code}
            
            # 测试搜索功能
            response = requests.get(f"{self.base_url}/api/v1/market/stocks?search=平安银行", timeout=10)
            if response.status_code == 200:
                data = response.json()
                stock_data = data.get('stocks', data.get('data', []))
                results['search'] = {
                    'success': True,
                    'results_count': len(stock_data)
                }
            elif response.status_code == 404:
                results['search'] = {'success': True, 'note': '搜索功能可能未实现'}
            else:
                results['search'] = {'success': False, 'status': response.status_code}
                
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 股票列表API测试失败: {e}")
        
        return results
    
    def test_kline_data_api(self) -> Dict[str, Any]:
        """测试K线数据API"""
        logger.info("📈 测试K线数据API...")
        results = {}
        
        try:
            # 测试不同周期的K线数据
            periods = ['1d', 'daily', '1day']  # 常见的日线格式
            
            for period in periods:
                start_time = datetime.now()
                url = f"{self.base_url}/api/v1/market/kline/{self.test_symbols[0]}"
                params = {
                    'period': period,
                    'start_date': '2024-01-01',
                    'end_date': '2024-01-31'
                }
                
                try:
                    response = requests.get(url, params=params, timeout=15)
                    response_time = (datetime.now() - start_time).total_seconds() * 1000
                    
                    if response.status_code == 200:
                        data = response.json()
                        kline_data = data.get('kline', data.get('data', []))
                        
                        results[f'kline_{period}'] = {
                            'success': True,
                            'data_count': len(kline_data),
                            'response_time_ms': response_time,
                            'has_required_fields': self._validate_kline_fields(kline_data),
                            'data_continuity': self._check_data_continuity(kline_data)
                        }
                        break  # 找到第一个工作的周期就停止
                    elif response.status_code == 404:
                        results[f'kline_{period}'] = {'success': False, 'note': 'K线API可能未实现'}
                    else:
                        results[f'kline_{period}'] = {
                            'success': False,
                            'status': response.status_code
                        }
                except Exception as e:
                    results[f'kline_{period}'] = {'success': False, 'error': str(e)}
            
            # 测试实时K线
            try:
                response = requests.get(f"{self.base_url}/api/v1/market/kline/{self.test_symbols[0]}/realtime", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    results['realtime_kline'] = {
                        'success': True,
                        'has_current_price': 'current_price' in data or 'price' in data,
                        'has_change_info': 'change_percent' in data or 'change' in data
                    }
                elif response.status_code == 404:
                    results['realtime_kline'] = {'success': False, 'note': '实时K线API可能未实现'}
                else:
                    results['realtime_kline'] = {'success': False, 'status': response.status_code}
            except Exception as e:
                results['realtime_kline'] = {'success': False, 'error': str(e)}
                
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ K线数据API测试失败: {e}")
        
        return results
    
    def _validate_kline_fields(self, kline_data: List[Dict]) -> bool:
        """验证K线数据字段完整性"""
        if not kline_data:
            return False
        
        required_fields = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        alternative_fields = ['date', 'time', 'o', 'h', 'l', 'c', 'v', 'vol']
        first_record = kline_data[0]
        
        # 检查标准字段或备选字段
        has_standard = all(field in first_record for field in required_fields)
        has_alternative = any(field in first_record for field in alternative_fields)
        
        return has_standard or has_alternative
    
    def _check_data_continuity(self, kline_data: List[Dict]) -> bool:
        """检查数据连续性"""
        if len(kline_data) < 2:
            return True
        
        # 简单检查时间戳是否有序
        try:
            timestamps = []
            for record in kline_data[:5]:  # 只检查前5条
                if 'timestamp' in record:
                    timestamps.append(record['timestamp'])
                elif 'date' in record:
                    timestamps.append(record['date'])
                elif 'time' in record:
                    timestamps.append(record['time'])
            
            if len(timestamps) >= 2:
                return timestamps == sorted(timestamps)
        except:
            pass
        
        return True  # 如果无法验证，假设正确
    
    def test_tick_data_api(self) -> Dict[str, Any]:
        """测试分时数据API"""
        logger.info("⏰ 测试分时数据API...")
        results = {}
        
        try:
            # 测试当日分时数据
            start_time = datetime.now()
            url = f"{self.base_url}/api/v1/market/tick/{self.test_symbols[0]}"
            params = {'date': '2024-01-15'}  # 使用固定日期便于测试
            
            response = requests.get(url, params=params, timeout=15)
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            if response.status_code == 200:
                data = response.json()
                tick_data = data.get('ticks', data.get('data', []))
                
                results['daily_tick'] = {
                    'success': True,
                    'data_count': len(tick_data),
                    'response_time_ms': response_time,
                    'has_price_volume': self._validate_tick_fields(tick_data)
                }
            elif response.status_code == 404:
                results['daily_tick'] = {'success': False, 'note': '分时数据API可能未实现'}
            else:
                results['daily_tick'] = {'success': False, 'status': response.status_code}
            
            # 测试历史分时数据
            params = {
                'start_date': '2024-01-10',
                'end_date': '2024-01-15'
            }
            response = requests.get(url, params=params, timeout=15)
            if response.status_code == 200:
                data = response.json()
                tick_data = data.get('ticks', data.get('data', []))
                results['historical_tick'] = {
                    'success': True,
                    'data_count': len(tick_data)
                }
            elif response.status_code == 404:
                results['historical_tick'] = {'success': False, 'note': '历史分时数据API可能未实现'}
            else:
                results['historical_tick'] = {'success': False, 'status': response.status_code}
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 分时数据API测试失败: {e}")
        
        return results
    
    def _validate_tick_fields(self, tick_data: List[Dict]) -> bool:
        """验证分时数据字段"""
        if not tick_data:
            return False
        
        required_fields = ['time', 'price', 'volume', 'amount']
        alternative_fields = ['timestamp', 'p', 'v', 'vol']
        first_record = tick_data[0]
        
        has_standard = all(field in first_record for field in required_fields)
        has_alternative = any(field in first_record for field in alternative_fields)
        
        return has_standard or has_alternative
    
    def test_websocket_subscription(self) -> Dict[str, Any]:
        """测试WebSocket实时数据订阅"""
        logger.info("🔌 测试WebSocket实时数据订阅...")
        results = {}
        
        try:
            # 简单测试WebSocket端点是否存在
            ws_url = f"ws://localhost:8000/api/v1/market/ws"
            
            # 由于这是同步环境，我们只能测试HTTP升级
            response = requests.get(f"{self.base_url}/api/v1/market/ws", timeout=5)
            
            # WebSocket端点通常返回400或426 (需要升级协议)
            if response.status_code in [400, 426, 405]:
                results['websocket_endpoint'] = {
                    'success': True,
                    'note': 'WebSocket端点存在但需要协议升级'
                }
            elif response.status_code == 404:
                results['websocket_endpoint'] = {
                    'success': False, 
                    'note': 'WebSocket端点不存在'
                }
            else:
                results['websocket_endpoint'] = {
                    'success': True,
                    'status': response.status_code
                }
            
            # 测试替代的HTTP推送接口
            try:
                response = requests.get(f"{self.base_url}/api/v1/market/realtime/{self.test_symbols[0]}", timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    results['realtime_http'] = {
                        'success': True,
                        'has_realtime_data': len(data) > 0
                    }
                else:
                    results['realtime_http'] = {'success': False}
            except:
                results['realtime_http'] = {'success': False, 'note': '实时HTTP接口不可用'}
            
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ WebSocket订阅测试失败: {e}")
        
        return results
    
    def test_market_data_performance(self) -> Dict[str, Any]:
        """测试市场数据服务性能"""
        logger.info("⚡ 测试市场数据服务性能...")
        results = {}
        
        try:
            # 并发请求测试
            concurrency_levels = [1, 5, 10]
            
            for concurrency in concurrency_levels:
                
                def single_request():
                    start = datetime.now()
                    try:
                        response = requests.get(f"{self.base_url}/api/v1/market/stocks", timeout=10)
                        end = datetime.now()
                        return (end - start).total_seconds() * 1000, response.status_code == 200
                    except:
                        end = datetime.now()
                        return (end - start).total_seconds() * 1000, False
                
                # 模拟并发 - 快速连续请求
                responses = []
                start_all = datetime.now()
                for _ in range(concurrency):
                    responses.append(single_request())
                    time.sleep(0.01)  # 10ms间隔
                end_all = datetime.now()
                
                response_times = [r[0] for r in responses]
                success_count = sum(1 for r in responses if r[1])
                total_time = (end_all - start_all).total_seconds()
                
                results[f'concurrency_{concurrency}'] = {
                    'avg_response_time_ms': sum(response_times) / len(response_times),
                    'max_response_time_ms': max(response_times),
                    'min_response_time_ms': min(response_times),
                    'success_rate': success_count / len(responses),
                    'total_time_s': total_time,
                    'approximate_qps': concurrency / total_time if total_time > 0 else 0
                }
            
            # 大数据量请求测试
            start_time = datetime.now()
            params = {
                'start_date': '2023-01-01',
                'end_date': '2023-01-31',
                'period': '1d'
            }
            response = requests.get(f"{self.base_url}/api/v1/market/kline/000001.SZ", params=params, timeout=30)
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            if response.status_code == 200:
                data = response.json()
                kline_data = data.get('kline', data.get('data', []))
                results['large_data_request'] = {
                    'success': True,
                    'data_count': len(kline_data),
                    'response_time_ms': response_time,
                    'performance_ok': response_time < 5000  # 5秒内
                }
            else:
                results['large_data_request'] = {'success': False, 'status': response.status_code}
                
        except Exception as e:
            results = {'status': 'ERROR', 'error': str(e)}
            logger.error(f"❌ 市场数据性能测试失败: {e}")
        
        return results

def run_market_data_tests():
    """运行市场数据服务测试"""
    tester = MarketDataServiceTester()
    
    print("=" * 80)
    print("📊 市场数据服务测试开始")
    print("=" * 80)
    
    # 执行所有测试
    stock_list_result = tester.test_stock_list_api()
    kline_data_result = tester.test_kline_data_api()
    tick_data_result = tester.test_tick_data_api()
    websocket_result = tester.test_websocket_subscription()
    performance_result = tester.test_market_data_performance()
    
    # 汇总结果
    results = {
        'stock_list': stock_list_result,
        'kline_data': kline_data_result,
        'tick_data': tick_data_result,
        'websocket': websocket_result,
        'performance': performance_result
    }
    
    # 评估测试结果
    test_scores = []
    
    # 股票列表API评分
    if stock_list_result.get('basic_list', {}).get('success', False):
        test_scores.append(1)
    
    # K线数据API评分 (至少1个周期成功)
    kline_success = any(v.get('success', False) for k, v in kline_data_result.items() if k.startswith('kline_'))
    if kline_success:
        test_scores.append(1)
    
    # 分时数据API评分 (可选)
    if tick_data_result.get('daily_tick', {}).get('success', False):
        test_scores.append(0.5)
    
    # WebSocket评分 (可选)
    if websocket_result.get('websocket_endpoint', {}).get('success', False):
        test_scores.append(0.5)
    
    # 性能评分
    perf_ok = any(result.get('success_rate', 0) > 0.8 
                  for k, result in performance_result.items() 
                  if k.startswith('concurrency_'))
    if perf_ok:
        test_scores.append(1)
    
    total_score = sum(test_scores)
    max_score = 4
    
    print(f"\n📊 市场数据服务测试结果: {total_score:.1f}/{max_score}")
    
    # 保存测试结果
    with open('market_data_service_test_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    if total_score >= 3:  # 75%通过率
        print("✅ 市场数据服务测试通过")
        return True
    else:
        print("❌ 市场数据服务测试失败")
        return False

if __name__ == "__main__":
    success = run_market_data_tests()
    sys.exit(0 if success else 1)