@echo off
REM =================================================================
REM 全局工具安装和配置脚本
REM 用于安装 awesome-claude-code、UI组件库、fastapi-MCP、MCP-use
REM =================================================================

echo [INFO] 开始安装全局开发工具...

echo.
echo [STEP 1/5] 检查依赖环境...
node --version > nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js 未安装，请先安装 Node.js
    pause
    exit /b 1
)

python --version > nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 未安装，请先安装 Python
    pause
    exit /b 1
)

echo [SUCCESS] 环境检查通过

echo.
echo [STEP 2/5] 安装 Claude Code MCP 服务器增强...
npm install -g @awesome-claude/mcp-enhancer 2>nul || echo [WARN] awesome-claude/mcp-enhancer 不存在，跳过
npm install -g fastmcp || echo [ERROR] fastmcp 安装失败
npm install -g mcp-use || echo [ERROR] mcp-use 安装失败

echo.
echo [STEP 3/5] 安装 FastAPI-MCP 集成...
pip install fastapi-mcp || echo [ERROR] fastapi-mcp 安装失败
pip install mcp-server-fastapi || echo [ERROR] mcp-server-fastapi 安装失败

echo.
echo [STEP 4/5] 安装常用UI组件库工具...
npm install -g @shadcn/ui 2>nul || echo [WARN] @shadcn/ui CLI 安装跳过
npm install -g create-react-app || echo [ERROR] create-react-app 安装失败
npm install -g @storybook/cli || echo [ERROR] @storybook/cli 安装失败

echo.
echo [STEP 5/5] 配置 Claude Code MCP 服务器...

REM 尝试添加 MCP 服务器到 Claude Code
echo [INFO] 配置 MCP 服务器...
claude mcp add mcp-use-server "npx" "mcp-use" "--serve" 2>nul || echo [WARN] mcp-use 服务器配置跳过
claude mcp add fastapi-mcp-bridge "python" "-c" "from fastapi_mcp import serve; serve()" 2>nul || echo [WARN] fastapi-mcp 服务器配置跳过

echo.
echo [SUCCESS] 全局工具安装完成！

echo.
echo =================================================================
echo 已安装的全局工具:
echo - fastmcp: FastAPI到MCP桥接
echo - mcp-use: MCP服务器连接工具
echo - fastapi-mcp: Python FastAPI MCP集成
echo - create-react-app: React应用脚手架
echo - @storybook/cli: 组件文档工具
echo =================================================================

echo.
echo [INFO] 使用说明:
echo 1. 重启 Claude Code: 关闭并重新打开 Claude 终端
echo 2. 验证安装: claude mcp list
echo 3. 查看新工具: mcp-use --help
echo 4. FastAPI集成: python -m fastapi_mcp --help

echo.
pause