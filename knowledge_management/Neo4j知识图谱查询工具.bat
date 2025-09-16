@echo off
chcp 65001 >nul
echo ========================================
echo    Neo4j知识图谱查询工具
echo ========================================
echo.

cd /d "%~dp0\.."

echo [1/2] 检查Neo4j连接...
python -c "from config.neo4j_config import get_neo4j_config; from neo4j import GraphDatabase; config=get_neo4j_config(); driver=GraphDatabase.driver(config.uri, auth=(config.user, config.password)); driver.verify_connectivity(); driver.close(); print('✅ Neo4j连接正常')"
if %errorlevel% neq 0 (
    echo ❌ Neo4j连接失败，请确保Neo4j Desktop正在运行
    echo 📍 连接信息: bolt://localhost:7687 (neo4j/liuyan860721)
    pause
    exit /b 1
)

echo [2/2] 启动查询工具...
echo.
python knowledge_management\scripts\neo4j_query_examples.py

pause