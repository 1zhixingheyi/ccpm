@echo off
chcp 65001 >nul
echo.
echo ========================================
echo     全数据库服务启动脚本 v1.0
echo     四层存储架构统一启动
echo ========================================
echo.

set START_TIME=%time%
echo 开始启动时间: %START_TIME%
echo.

echo +--------------------------------------+
echo ^|          第一层: HOT层 (Redis)        ^|
echo +--------------------------------------+
echo [1/4] 启动Redis服务...

:: 检查Redis是否已运行
netstat -an | findstr ":6379" >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Redis已在运行 ^(localhost:6379^)
) else (
    echo 启动Redis服务...
    start /min "Redis Server" "E:\Programs\DatabaseTools\Redis\redis-server.exe"
    timeout /t 3 /nobreak >nul
    
    :: 验证Redis启动
    netstat -an | findstr ":6379" >nul 2>&1
    if %errorlevel% equ 0 (
        echo [OK] Redis启动成功 ^(localhost:6379^)
    ) else (
        echo [FAIL] Redis启动失败，请检查安装路径
    )
)

echo.
echo +--------------------------------------+
echo ^|        第二层: WARM层 (ClickHouse)    ^|
echo +--------------------------------------+
echo [2/4] 启动ClickHouse服务...

:: 检查ClickHouse是否已运行
wsl --distribution Ubuntu-22.04 --exec sudo service clickhouse-server status 2>nul | findstr "Active: active" >nul
if %errorlevel% equ 0 (
    echo [OK] ClickHouse已在运行 ^(localhost:9000/8123^)
) else (
    echo 启动ClickHouse服务...
    wsl --distribution Ubuntu-22.04 --exec sudo service clickhouse-server start 2>nul
    if %errorlevel% neq 0 (
        echo [FAIL] ClickHouse启动失败，请检查WSL2环境
    ) else (
        echo 等待ClickHouse完全启动...
        timeout /t 8 /nobreak >nul
        
        :: 验证ClickHouse连接
        wsl --distribution Ubuntu-22.04 --exec clickhouse-client --password 860721 --query "SELECT 'OK'" 2>nul
        if %errorlevel% neq 0 (
            echo [FAIL] ClickHouse连接失败，请检查密码配置
        ) else (
            echo [OK] ClickHouse启动成功 ^(localhost:9000/8123^)
        )
    )
)

echo.
echo +--------------------------------------+
echo ^|        第三层: COOL层 (MySQL)        ^|
echo +--------------------------------------+
echo [3/4] 检查MySQL服务...

:: 检查MySQL服务状态
sc query MySQL80 2>nul | findstr "RUNNING" >nul
if %errorlevel% equ 0 (
    echo [OK] MySQL服务已运行 ^(localhost:3306^)
) else (
    sc query MySQL 2>nul | findstr "RUNNING" >nul
    if %errorlevel% equ 0 (
        echo [OK] MySQL服务已运行 ^(localhost:3306^)
    ) else (
        echo 启动MySQL服务...
        net start MySQL80 2>nul
        if %errorlevel% neq 0 (
            net start MySQL 2>nul
            if %errorlevel% neq 0 (
                echo [FAIL] MySQL启动失败，请手动启动服务
            ) else (
                echo [OK] MySQL启动成功
            )
        ) else (
            echo [OK] MySQL启动成功
        )
    )
)

echo.
echo +--------------------------------------+
echo ^|        第四层: COLD层 (MinIO)        ^|
echo +--------------------------------------+
echo [4/4] 启动MinIO服务...

:: 检查MinIO是否已运行
netstat -an | findstr ":9001" >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] MinIO已在运行 ^(localhost:9001^)
) else (
    echo 启动MinIO服务...
    if exist "E:\Programs\DatabaseTools\MinIO\minio.exe" (
        start /min "MinIO Server" cmd /c "cd /d E:\Database\databases\minio && E:\Programs\DatabaseTools\MinIO\minio.exe server . --address :9001 --console-address :9002"
        timeout /t 5 /nobreak >nul
        
        :: 验证MinIO启动
        netstat -an | findstr ":9001" >nul 2>&1
        if %errorlevel% equ 0 (
            echo [OK] MinIO启动成功 ^(localhost:9001^)
        ) else (
            echo [FAIL] MinIO启动失败，请检查安装路径
        )
    ) else (
        echo [FAIL] MinIO可执行文件未找到: E:\Programs\DatabaseTools\MinIO\minio.exe
    )
)

echo.
echo ========================================
echo 四层存储架构启动完成！
echo.
set END_TIME=%time%
echo 启动用时: %START_TIME% ^-^> %END_TIME%
echo.
echo 服务状态汇总:
echo    HOT层   - Redis:      localhost:6379
echo    WARM层  - ClickHouse: localhost:9000/8123  
echo    COOL层  - MySQL:     localhost:3306
echo    COLD层  - MinIO:      localhost:9001/9002
echo.
echo 管理界面:
echo    MinIO控制台: http://localhost:9002
echo    ClickHouse HTTP: http://localhost:8123
echo.
echo 快速验证命令:
echo    python scripts\database_startup\verify_all_databases_tcp.py
echo ========================================
echo.
pause
