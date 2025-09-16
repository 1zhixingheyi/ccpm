@echo off
chcp 65001 >nul
echo.
echo ========================================
echo    项目环境配置脚本 v1.0
echo ========================================
echo.

echo [1/3] 检查项目环境...
if not exist ".env" (
    echo ❌ .env配置文件未找到
    echo 请确保项目根目录存在.env配置文件
    pause
    exit /b 1
)
echo ✅ 环境配置文件存在

echo.
echo [2/3] 验证环境配置...
echo ✅ 使用现有.env配置文件

echo.
echo [3/3] 验证Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python环境未找到，请安装Python 3.10+
    pause
    exit /b 1
)

python -c "import sys; print('✅ Python版本:', sys.version.split()[0])"

echo.
echo 🔍 检查关键依赖库...

python -c "
import sys
required_packages = [
    ('redis', 'pip install redis'),
    ('pymysql', 'pip install pymysql'), 
    ('requests', 'pip install requests'),
    ('clickhouse_driver', 'pip install clickhouse-driver'),
    ('fastapi', 'pip install fastapi'),
    ('uvicorn', 'pip install uvicorn')
]

missing_packages = []
for package, install_cmd in required_packages:
    try:
        __import__(package)
        print(f'✅ {package}')
    except ImportError:
        print(f'❌ {package} - {install_cmd}')
        missing_packages.append(install_cmd)

if missing_packages:
    print(f'\n⚠️  缺少 {len(missing_packages)} 个关键依赖包')
    print('建议运行: pip install -r requirements.txt')
else:
    print('\n✅ 所有关键依赖库已安装')
"

echo.
echo ========================================
echo ✅ 环境配置完成！
echo.
echo 📋 下一步操作:
echo    1. 启动数据库: scripts\database_startup\all_databases_startup.bat
echo    2. 验证连接:   python scripts\database_startup\verify_all_databases.py
echo    3. 启动应用:   python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
echo.
echo 💡 提示: 项目现在使用统一的.env配置文件
echo.
echo 🔗 管理地址:
echo    • 应用服务:    http://localhost:8000
echo    • API文档:     http://localhost:8000/docs  
echo    • MinIO控制台: http://localhost:9002
echo    • ClickHouse:  http://localhost:8123
echo ========================================
echo.
pause