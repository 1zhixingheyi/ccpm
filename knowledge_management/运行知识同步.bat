@echo off
chcp 65001 >nul
echo ========================================
echo    量化交易知识管理系统 - 同步工具
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] 检查Python环境...
python --version
if %errorlevel% neq 0 (
    echo ❌ Python环境异常，请检查Python安装
    pause
    exit /b 1
)

echo [2/3] 检查Neo4j连接...
python -c "from config.neo4j_config import get_neo4j_config; from neo4j import GraphDatabase; config=get_neo4j_config(); driver=GraphDatabase.driver(config.uri, auth=(config.user, config.password)); driver.verify_connectivity(); driver.close(); print('✅ Neo4j连接正常')"
if %errorlevel% neq 0 (
    echo ❌ Neo4j连接失败，请确保Neo4j Desktop正在运行
    echo 📍 连接信息: bolt://localhost:7687 (neo4j/liuyan860721)
    pause
    exit /b 1
)

echo [3/3] 开始知识同步...
python scripts\knowledge_sync.py

if %errorlevel% equ 0 (
    echo.
    echo ✅ 知识同步完成！
    echo.
    echo 📊 查看结果：
    echo   - Neo4j Browser: http://localhost:7474
    echo   - 知识库报告: E:\AI\知识库\量化交易\reports\
    echo   - Obsidian库: E:\AI\知识库\量化交易\
    echo.
) else (
    echo ❌ 知识同步失败，请查看上方错误信息
)

pause