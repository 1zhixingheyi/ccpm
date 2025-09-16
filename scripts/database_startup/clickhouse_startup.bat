@echo off
chcp 65001 >nul
echo.
echo ========================================
echo    ClickHouse 数据库启动脚本 v1.0
echo ========================================
echo.

echo [1/4] 检查WSL2环境...
wsl --distribution Ubuntu-22.04 --exec echo "WSL2环境正常" 2>nul
if errorlevel 1 (
    echo ❌ WSL2环境异常，请检查Ubuntu-22.04是否安装
    pause
    exit /b 1
)
echo ✅ WSL2环境检查通过

echo.
echo [2/4] 启动ClickHouse服务...
wsl --distribution Ubuntu-22.04 --exec sudo service clickhouse-server start
if errorlevel 1 (
    echo ❌ ClickHouse服务启动失败
    pause
    exit /b 1
)

echo.
echo [3/4] 等待服务完全启动...
timeout /t 8 /nobreak >nul
echo ✅ 服务启动等待完成

echo.
echo [4/4] 验证ClickHouse连接...
wsl --distribution Ubuntu-22.04 --exec clickhouse-client --password 860721 --query "SELECT 'ClickHouse服务正常', version(), now()" 2>nul
if errorlevel 1 (
    echo ❌ ClickHouse连接验证失败，请检查密码配置
    echo 提示: 默认密码为860721，如需修改请更新此脚本
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✅ ClickHouse启动和验证完成！
echo.
echo 📊 服务信息:
echo    - TCP端口: localhost:9000 (高性能连接)
echo    - HTTP端口: localhost:8123 (Web管理)
echo    - 数据库: lianghua_clickhouse
echo    - 用户: default / 密码: 860721
echo.
echo 🔗 快速连接命令:
echo    wsl clickhouse-client --password 860721
echo    curl -u default:860721 "http://localhost:8123/"
echo ========================================
echo.
pause