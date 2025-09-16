
import asyncio
import subprocess
import sys
from pathlib import Path

def test_risk_config_standalone():
    """独立测试风险配置"""
    print("🛡️ 独立测试风险配置系统")
    print("-" * 40)
    
    config_path = "L_SERVICE/risk_service/config"
    
    try:
        result = subprocess.run([
            sys.executable, 
            f"{config_path}/risk_config.py"
        ], capture_output=True, text=True, cwd="E:/AI/code_2/lianghua/lianghuakaifa_v2")
        
        if result.returncode == 0:
            print("✅ 风险配置系统运行成功")
            print("输出预览:")
            print(result.stdout[:200] + "..." if len(result.stdout) > 200 else result.stdout)
            return True
        else:
            print(f"❌ 风险配置系统失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 测试执行错误: {e}")
        return False

def test_monitor_standalone():
    """独立测试监控系统"""
    print("\n📊 独立测试监控系统")
    print("-" * 40)
    
    config_path = "L_SERVICE/risk_service/config"
    
    try:
        result = subprocess.run([
            sys.executable,
            f"{config_path}/live_trading_monitor.py"
        ], capture_output=True, text=True, cwd="E:/AI/code_2/lianghua/lianghuakaifa_v2")
        
        if result.returncode == 0:
            print("✅ 监控系统运行成功")
            print("输出预览:")
            print(result.stdout[:200] + "..." if len(result.stdout) > 200 else result.stdout)
            return True
        else:
            print(f"❌ 监控系统失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 测试执行错误: {e}")
        return False

def test_storage_monitoring():
    """独立测试存储监控配置"""
    print("\n💾 独立测试存储监控配置")
    print("-" * 40)
    
    config_path = "L_STORAGE/config"
    
    try:
        result = subprocess.run([
            sys.executable,
            f"{config_path}/monitoring_config.py"
        ], capture_output=True, text=True, cwd="E:/AI/code_2/lianghua/lianghuakaifa_v2")
        
        if result.returncode == 0:
            print("✅ 存储监控配置运行成功")
            print("输出预览:")
            print(result.stdout[:200] + "..." if len(result.stdout) > 200 else result.stdout)
            return True
        else:
            print(f"❌ 存储监控配置失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 测试执行错误: {e}")
        return False

def test_database_connections():
    """测试数据库连接"""
    print("\n🔌 测试数据库连接")
    print("-" * 40)
    
    # 测试Redis连接
    try:
        result = subprocess.run([
            sys.executable, "-c",
            "import redis; r = redis.Redis(host='localhost', port=6379, decode_responses=True); r.ping(); print('✅ Redis连接成功')"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print(result.stdout.strip())
        else:
            print("❌ Redis连接失败")
    except Exception:
        print("❌ Redis连接测试出错")
    
    # 测试MySQL连接
    try:
        result = subprocess.run([
            sys.executable, "-c",
            "import pymysql; conn = pymysql.connect(host='localhost', user='root', password='860721', database='lianghua_mysql'); conn.close(); print('✅ MySQL连接成功')"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print(result.stdout.strip())
        else:
            print("❌ MySQL连接失败")
    except Exception:
        print("❌ MySQL连接测试出错")
    
    # 测试ClickHouse连接
    try:
        result = subprocess.run([
            sys.executable, "-c",
            "from clickhouse_driver import Client; client = Client(host='localhost', port=9000, user='default', password='860721'); client.execute('SELECT 1'); print('✅ ClickHouse连接成功')"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print(result.stdout.strip())
        else:
            print("❌ ClickHouse连接失败")
    except Exception:
        print("❌ ClickHouse连接测试出错")

def check_key_dependencies():
    """检查关键依赖"""
    print("\n📦 检查关键依赖")
    print("-" * 40)
    
    dependencies = [
        ("pydantic", "2.5.0"),
        ("fastapi", "0.104.1"),
        ("redis", "5.0.1"),
        ("pymysql", "1.1.0"),
        ("clickhouse-driver", "0.2.6"),
        ("prometheus-client", "0.19.0")
    ]
    
    missing_deps = []
    
    for dep, version in dependencies:
        try:
            __import__(dep.replace('-', '_'))
            print(f"✅ {dep} 可用")
        except ImportError:
            print(f"❌ {dep} 缺失")
            missing_deps.append(dep)
    
    if missing_deps:
        print(f"\n⚠️ 缺失依赖: {', '.join(missing_deps)}")
        print("建议运行: pip install -r requirements.txt")
        return False
    else:
        print("\n✅ 所有关键依赖已安装")
        return True

def main():
    """主测试函数"""
    print("🚀 实盘交易系统独立模块测试")
    print("=" * 50)
    
    test_results = {}
    
    # 1. 检查依赖
    test_results['dependencies'] = check_key_dependencies()
    
    # 2. 测试数据库连接
    test_database_connections()
    
    # 3. 独立模块测试
    test_results['risk_config'] = test_risk_config_standalone()
    test_results['monitor'] = test_monitor_standalone()
    test_results['storage_monitoring'] = test_storage_monitoring()
    
    # 汇总结果
    print("\n📊 测试结果汇总")
    print("=" * 50)
    
    passed = sum(1 for result in test_results.values() if result)
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name.ljust(20)}: {status}")
    
    print(f"\n总体通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    
    if passed >= total * 0.75:  # 75%通过率视为成功
        print("🎉 实盘交易系统基本功能正常！")
        
        if passed < total:
            print("\n🔧 优化建议:")
            if not test_results.get('dependencies', True):
                print("   - 安装缺失的Python依赖包")
            print("   - 考虑安装QMT客户端以支持实盘交易接口")
        
        return True
    else:
        print("⚠️ 系统存在重要问题，需要修复")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)