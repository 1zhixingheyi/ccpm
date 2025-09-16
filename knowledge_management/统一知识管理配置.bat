@echo off
echo 🚀 统一知识管理系统配置脚本
echo ====================================

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python未安装或不在PATH中
    pause
    exit /b 1
)

echo ✅ Python环境检查通过

REM 安装Python依赖
echo 📦 安装Python依赖包...
pip install neo4j watchdog pyyaml python-frontmatter

REM 安装官方Neo4j MCP Server
echo 📦 安装官方Neo4j MCP Server...
npm list -g @neo4j/mcp-server >nul 2>&1
if errorlevel 1 (
    npm install -g @neo4j/mcp-server
    if errorlevel 1 (
        echo ⚠️ 官方Neo4j MCP Server安装失败，请手动安装
    ) else (
        echo ✅ 官方Neo4j MCP Server安装成功
    )
) else (
    echo ✅ 官方Neo4j MCP Server已安装
)

REM 创建目录结构
echo 📁 确保目录结构完整...
if not exist "logs" mkdir logs
if not exist "backups" mkdir backups
if not exist "reports" mkdir reports

REM 测试Neo4j连接
echo 🔗 测试Neo4j连接...
python -c "
try:
    from neo4j import GraphDatabase
    driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'liuyan860721'))
    with driver.session() as session:
        result = session.run('RETURN 1 as test')
        if result.single():
            print('✅ Neo4j连接成功')
        else:
            print('❌ Neo4j连接失败')
    driver.close()
except Exception as e:
    print(f'❌ Neo4j连接测试失败: {e}')
    print('💡 请确保Neo4j服务正在运行且密码正确')
"

REM 创建示例知识文档
echo 📝 创建示例知识文档...
if not exist "personal_knowledge\pages\统一知识管理系统.md" (
    echo --- > "personal_knowledge\pages\统一知识管理系统.md"
    echo title: 统一知识管理系统 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo created: %DATE% >> "personal_knowledge\pages\统一知识管理系统.md"
    echo updated: %DATE% >> "personal_knowledge\pages\统一知识管理系统.md"
    echo tags: #知识管理 #系统 #配置 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo type: system >> "personal_knowledge\pages\统一知识管理系统.md"
    echo --- >> "personal_knowledge\pages\统一知识管理系统.md"
    echo. >> "personal_knowledge\pages\统一知识管理系统.md"
    echo # 统一知识管理系统 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo. >> "personal_knowledge\pages\统一知识管理系统.md"
    echo ## 系统特性 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo. >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 🔗 项目知识与个人知识统一管理 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 📊 Neo4j图数据库支持 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 🤖 终端Claude MCP集成 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 📝 Logseq可视化界面 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo. >> "personal_knowledge\pages\统一知识管理系统.md"
    echo ## 配置路径 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo. >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 项目根目录：E:\AI\code_2\lianghua\lianghuakaifa_v2 >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 知识管理目录：knowledge_management\ >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 个人知识库：personal_knowledge\ >> "personal_knowledge\pages\统一知识管理系统.md"
    echo - 配置文件：config\unified_knowledge_config.json >> "personal_knowledge\pages\统一知识管理系统.md"
    
    echo ✅ 示例文档已创建
) else (
    echo ✅ 示例文档已存在
)

REM 执行初始同步
echo 🔄 执行初始同步...
python tools\unified_bridge.py --sync

echo.
echo 🎉 统一知识管理系统配置完成！
echo.
echo 📋 接下来的步骤：
echo 1. 在Logseq中打开路径: E:\AI\code_2\lianghua\lianghuakaifa_v2\knowledge_management\personal_knowledge
echo 2. 在终端Claude中测试MCP连接
echo 3. 使用content_reorganizer.py整理现有内容
echo.
echo 📚 常用命令：
echo - 启动监控: python tools\unified_bridge.py --daemon
echo - 全量同步: python tools\unified_bridge.py --sync  
echo - 内容整理: python tools\content_reorganizer.py --interactive
echo - 统一搜索: python tools\unified_bridge.py --search "关键词"
echo.
pause