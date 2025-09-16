#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据接口测试验证脚本
===================================

文件用途：
    快速验证数据接口修复是否成功

主要功能：
    1. 测试AKShare基本功能
    2. 测试Tushare基本功能  
    3. 测试环境编码配置
    4. 生成测试结果报告

使用方法：
    python scripts/test_data_interfaces.py

作者: 量化交易系统开发团队
版本: v1.0
日期: 2025-09-01
"""

import os
import sys
from pathlib import Path
import logging

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def test_environment():
    """测试环境配置"""
    print("🔍 测试环境配置...")
    
    results = {}
    
    # Python版本
    results['python_version'] = sys.version
    print(f"  Python版本: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    
    # 编码设置
    results['default_encoding'] = sys.getdefaultencoding()
    results['filesystem_encoding'] = sys.getfilesystemencoding()
    print(f"  默认编码: {results['default_encoding']}")
    print(f"  文件系统编码: {results['filesystem_encoding']}")
    
    # 环境变量检查
    env_vars = {
        'PYTHONIOENCODING': os.environ.get('PYTHONIOENCODING'),
        'PYTHONUTF8': os.environ.get('PYTHONUTF8'),
        'PYTHONLEGACYWINDOWSUTF8MODE': os.environ.get('PYTHONLEGACYWINDOWSUTF8MODE'),
        'LANG': os.environ.get('LANG'),
        'LC_ALL': os.environ.get('LC_ALL')
    }
    
    results['environment_variables'] = env_vars
    
    print("  关键环境变量:")
    for var, value in env_vars.items():
        status = "✅" if value else "❌"
        print(f"    {var}: {value or 'NOT SET'} {status}")
    
    return results

def test_akshare():
    """测试AKShare功能"""
    print("\n🔍 测试AKShare...")
    
    result = {
        'installed': False,
        'import_success': False,
        'basic_function_success': False,
        'version': None,
        'error': None
    }
    
    try:
        # 尝试导入
        import akshare as ak
        result['installed'] = True
        result['import_success'] = True
        result['version'] = getattr(ak, '__version__', 'unknown')
        
        print(f"  ✅ AKShare导入成功，版本: {result['version']}")
        
        # 测试基本功能
        try:
            # 获取交易日历 - 一个简单且稳定的函数
            trade_dates = ak.tool_trade_date_hist_sina()
            
            if not trade_dates.empty and len(trade_dates) > 0:
                result['basic_function_success'] = True
                print(f"  ✅ AKShare基本功能测试成功 (获取到{len(trade_dates)}个交易日)")
            else:
                result['error'] = "返回空数据"
                print(f"  ❌ AKShare功能测试失败: {result['error']}")
                
        except Exception as e:
            result['error'] = str(e)
            print(f"  ❌ AKShare功能测试失败: {e}")
    
    except ImportError as e:
        result['error'] = f"导入失败: {e}"
        print(f"  ❌ AKShare导入失败: {e}")
    except Exception as e:
        result['error'] = f"未知错误: {e}"
        print(f"  ❌ AKShare未知错误: {e}")
    
    return result

def test_tushare():
    """测试Tushare功能"""
    print("\n🔍 测试Tushare...")
    
    result = {
        'installed': False,
        'import_success': False,
        'token_configured': False,
        'api_success': False,
        'version': None,
        'error': None
    }
    
    try:
        # 尝试导入
        import tushare as ts
        result['installed'] = True
        result['import_success'] = True
        result['version'] = getattr(ts, '__version__', 'unknown')
        
        print(f"  ✅ Tushare导入成功，版本: {result['version']}")
        
        # 检查token配置
        try:
            from config import get_data_source_config
            tushare_config = get_data_source_config('tushare')
            token = tushare_config.get('token', '')
            
            if token and token.strip() and token != 'your_tushare_token_here':
                result['token_configured'] = True
                print("  ✅ Tushare Token已配置")
                
                # 测试API调用
                try:
                    ts.set_token(token)
                    pro = ts.pro_api()
                    
                    # 测试获取交易日历
                    cal_data = pro.trade_cal(exchange='SSE', start_date='20240101', end_date='20240102')
                    
                    if not cal_data.empty:
                        result['api_success'] = True
                        print(f"  ✅ Tushare API测试成功 (获取到{len(cal_data)}条数据)")
                    else:
                        result['error'] = "API返回空数据"
                        print(f"  ❌ Tushare API测试失败: {result['error']}")
                        
                except UnicodeDecodeError as e:
                    result['error'] = f"编码错误: {e}"
                    print(f"  ❌ Tushare编码错误: {e}")
                    print("    建议：运行环境变量修复脚本 set_environment_fix.bat")
                except Exception as e:
                    result['error'] = f"API调用失败: {e}"
                    print(f"  ❌ Tushare API调用失败: {e}")
            else:
                result['error'] = "Token未配置或无效"
                print("  ⚠️ Tushare Token未配置")
                print("    需要设置环境变量 TUSHARE_TOKEN")
        
        except Exception as e:
            result['error'] = f"配置加载失败: {e}"
            print(f"  ❌ Tushare配置加载失败: {e}")
    
    except ImportError as e:
        result['error'] = f"导入失败: {e}"
        print(f"  ❌ Tushare导入失败: {e}")
    except Exception as e:
        result['error'] = f"未知错误: {e}"
        print(f"  ❌ Tushare未知错误: {e}")
    
    return result

def test_json_libraries():
    """测试JSON库可用性"""
    print("\n🔍 测试JSON库...")
    
    results = {}
    
    # 测试标准库json
    try:
        import json
        test_data = {"test": "数据", "number": 123}
        json_str = json.dumps(test_data, ensure_ascii=False)
        parsed = json.loads(json_str)
        results['json'] = {'available': True, 'test_success': True}
        print("  ✅ 标准库json - 可用")
    except Exception as e:
        results['json'] = {'available': False, 'error': str(e)}
        print(f"  ❌ 标准库json - 错误: {e}")
    
    # 测试orjson (推荐替代demjson)
    try:
        import orjson
        test_data = {"test": "数据", "number": 123}
        json_bytes = orjson.dumps(test_data)
        parsed = orjson.loads(json_bytes)
        results['orjson'] = {'available': True, 'test_success': True}
        print("  ✅ orjson - 可用 (推荐)")
    except ImportError:
        results['orjson'] = {'available': False, 'error': 'not installed'}
        print("  ⚠️ orjson - 未安装 (建议安装: pip install orjson)")
    except Exception as e:
        results['orjson'] = {'available': False, 'error': str(e)}
        print(f"  ❌ orjson - 错误: {e}")
    
    # 测试demjson (已知问题库)
    try:
        import demjson
        results['demjson'] = {'available': True, 'warning': 'Python 3.12+ compatibility issue'}
        print("  ⚠️ demjson - 已安装但可能存在兼容性问题")
    except ImportError:
        results['demjson'] = {'available': False, 'status': 'not installed (good)'}
        print("  ✅ demjson - 未安装 (推荐状态)")
    except SyntaxError as e:
        results['demjson'] = {'available': False, 'error': f'syntax error: {e}'}
        print(f"  ❌ demjson - 语法错误: {e}")
        print("    建议：卸载demjson并安装orjson")
    
    return results

def generate_summary(env_results, akshare_results, tushare_results, json_results):
    """生成测试摘要"""
    print("\n" + "="*60)
    print("📊 测试结果摘要")
    print("="*60)
    
    # 总体状态评估
    total_tests = 0
    passed_tests = 0
    
    # AKShare状态
    print(f"\n🔹 AKShare:")
    if akshare_results['basic_function_success']:
        print("  ✅ 完全可用")
        passed_tests += 1
    elif akshare_results['import_success']:
        print("  ⚠️ 导入成功但功能测试失败")
    else:
        print("  ❌ 不可用")
    total_tests += 1
    
    # Tushare状态
    print(f"\n🔹 Tushare:")
    if tushare_results['api_success']:
        print("  ✅ 完全可用")
        passed_tests += 1
    elif tushare_results['import_success'] and tushare_results['token_configured']:
        print("  ⚠️ 配置正确但API测试失败")
    elif tushare_results['import_success']:
        print("  ⚠️ 导入成功但需要配置Token")
    else:
        print("  ❌ 不可用")
    total_tests += 1
    
    # 环境状态
    print(f"\n🔹 环境配置:")
    env_score = 0
    if env_results['default_encoding'] == 'utf-8':
        env_score += 1
    if env_results['environment_variables'].get('PYTHONIOENCODING') == 'utf-8':
        env_score += 1
    if env_results['environment_variables'].get('PYTHONUTF8') == '1':
        env_score += 1
    
    if env_score >= 2:
        print("  ✅ 编码配置良好")
        passed_tests += 1
    else:
        print("  ⚠️ 编码配置需要改善")
    total_tests += 1
    
    # JSON库状态
    print(f"\n🔹 JSON库:")
    if json_results.get('orjson', {}).get('available', False):
        print("  ✅ 推荐配置 (orjson可用)")
        passed_tests += 1
    elif json_results.get('json', {}).get('available', False):
        print("  ⚠️ 基本可用 (仅标准库json)")
    else:
        print("  ❌ JSON库不可用")
    total_tests += 1
    
    # 总体评估
    success_rate = (passed_tests / total_tests) * 100
    print(f"\n🎯 整体健康度: {success_rate:.1f}% ({passed_tests}/{total_tests})")
    
    if success_rate >= 75:
        print("✅ 数据接口状态良好！")
        status_code = 0
    elif success_rate >= 50:
        print("⚠️ 数据接口部分可用，建议优化")  
        status_code = 1
    else:
        print("❌ 数据接口问题较多，需要修复")
        status_code = 2
    
    # 修复建议
    print(f"\n💡 修复建议:")
    suggestions = []
    
    if not akshare_results['basic_function_success']:
        suggestions.append("运行修复脚本: python scripts/fix_data_interface_issues.py --mode=fix-akshare")
    
    if not tushare_results['api_success'] and tushare_results['import_success']:
        if not tushare_results['token_configured']:
            suggestions.append("配置Tushare Token: 设置环境变量TUSHARE_TOKEN")
        else:
            suggestions.append("修复Tushare编码: scripts\\set_environment_fix.bat")
    
    if env_score < 2:
        suggestions.append("设置环境变量: scripts\\set_environment_fix.bat")
    
    if not json_results.get('orjson', {}).get('available', False):
        suggestions.append("安装推荐JSON库: pip install orjson")
    
    if suggestions:
        for i, suggestion in enumerate(suggestions, 1):
            print(f"  {i}. {suggestion}")
    else:
        print("  暂无需要修复的问题")
    
    return status_code

def main():
    print("🚀 数据接口测试验证")
    print("="*60)
    
    # 执行测试
    env_results = test_environment()
    akshare_results = test_akshare()
    tushare_results = test_tushare()
    json_results = test_json_libraries()
    
    # 生成摘要
    status_code = generate_summary(env_results, akshare_results, tushare_results, json_results)
    
    print("\n" + "="*60)
    return status_code

if __name__ == "__main__":
    exit(main())