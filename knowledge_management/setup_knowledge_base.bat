@echo off
echo 🚀 个人知识管理系统配置脚本
echo ================================

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python未安装或不在PATH中
    pause
    exit /b 1
)

REM 检查Node.js环境  
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js未安装或不在PATH中
    pause
    exit /b 1
)

echo ✅ 环境检查通过

REM 安装Python依赖
echo 📦 安装Python依赖包...
pip install neo4j watchdog pyyaml

REM 安装Neo4j MCP Server
echo 📦 安装Neo4j MCP Server...
npm list -g @alanse/mcp-neo4j-server >nul 2>&1
if errorlevel 1 (
    npm install -g @alanse/mcp-neo4j-server
    if errorlevel 1 (
        echo ⚠️ Neo4j MCP Server安装失败，请手动安装
    ) else (
        echo ✅ Neo4j MCP Server安装成功
    )
) else (
    echo ✅ Neo4j MCP Server已安装
)

REM 创建目录结构
echo 📁 创建目录结构...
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
if not exist "pages\示例知识文档.md" (
    echo --- > "pages\示例知识文档.md"
    echo title: 示例知识文档 >> "pages\示例知识文档.md"
    echo created: %DATE% >> "pages\示例知识文档.md"
    echo updated: %DATE% >> "pages\示例知识文档.md"
    echo tags: #示例 #知识管理 #技术 >> "pages\示例知识文档.md"
    echo type: knowledge >> "pages\示例知识文档.md"
    echo --- >> "pages\示例知识文档.md"
    echo. >> "pages\示例知识文档.md"
    echo # 示例知识文档 >> "pages\示例知识文档.md"
    echo. >> "pages\示例知识文档.md"
    echo ## 核心内容 >> "pages\示例知识文档.md"
    echo. >> "pages\示例知识文档.md"
    echo 这是一个示例知识文档，展示了标准的知识管理格式。 >> "pages\示例知识文档.md"
    echo. >> "pages\示例知识文档.md"
    echo ## 相关链接 >> "pages\示例知识文档.md"
    echo. >> "pages\示例知识文档.md"
    echo - [[相关文档1]] >> "pages\示例知识文档.md"
    echo - [[相关文档2]] >> "pages\示例知识文档.md"
    echo. >> "pages\示例知识文档.md"
    echo ## 标签说明 >> "pages\示例知识文档.md"
    echo. >> "pages\示例知识文档.md"
    echo - #示例: 示例文档标记 >> "pages\示例知识文档.md"
    echo - #知识管理: 知识管理相关 >> "pages\示例知识文档.md"
    echo - #技术: 技术类别 >> "pages\示例知识文档.md"
    
    echo ✅ 示例文档已创建
) else (
    echo ✅ 示例文档已存在
)

REM 执行初始同步
echo 🔄 执行初始同步...
python bridge\logseq_neo4j_bridge.py --full-sync

echo.
echo 🎉 知识管理系统配置完成！
echo.
echo 📋 接下来的步骤：
echo 1. 在Logseq中打开路径: E:\AI\code_2\lianghua\lianghuakaifa_v2\knowledge_management\personal_knowledge
echo 2. 在终端Claude中测试MCP连接
echo 3. 使用content_reorganizer.py整理现有内容
echo.
echo 📚 常用命令：
echo - 启动监控: python bridge\logseq_neo4j_bridge.py --daemon
echo - 全量同步: python bridge\logseq_neo4j_bridge.py --full-sync  
echo - 内容整理: python tools\content_reorganizer.py --interactive
echo.
pause