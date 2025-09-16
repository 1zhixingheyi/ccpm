@echo off
chcp 65001 >nul
echo.
echo ========================================
echo    🎯 Claude对话管理系统控制台
echo ========================================
echo.
echo 📊 对话分析功能:
echo   [1] 解析最新对话记录
echo   [2] 生成项目进展报告  
echo   [3] 可视化对话数据
echo.
echo 🗃️ 项目跟踪功能:
echo   [4] 更新项目状态
echo   [5] 查看开发里程碑
echo   [6] 导出项目总结
echo.
echo 🧠 知识管理功能:
echo   [7] 同步到Neo4j
echo   [8] 查询技术决策
echo   [9] 经验知识检索
echo.
echo 🛠️ 工具功能:
echo   [a] 一键生成分析报告
echo   [b] 清理历史数据
echo   [c] 配置管理
echo.
echo   [0] 退出系统
echo.
set /p choice="请选择功能 (0-9, a-c): "

if "%choice%"=="1" goto parse_conversations
if "%choice%"=="2" goto generate_report  
if "%choice%"=="3" goto visualize_data
if "%choice%"=="4" goto update_project_status
if "%choice%"=="5" goto view_milestones
if "%choice%"=="6" goto export_summary
if "%choice%"=="7" goto sync_neo4j
if "%choice%"=="8" goto query_decisions
if "%choice%"=="9" goto search_knowledge
if "%choice%"=="a" goto generate_full_report
if "%choice%"=="b" goto cleanup_data
if "%choice%"=="c" goto configure_system
if "%choice%"=="0" goto exit
goto menu

:parse_conversations
echo.
echo 📊 正在解析最新对话记录...
python "%~dp0conversation-parser.py" --mode latest
pause
goto menu

:generate_report
echo.
echo 📋 正在生成项目进展报告...
python "%~dp0project-tracker.py" --generate-report
pause
goto menu

:visualize_data
echo.
echo 🎨 启动可视化分析...
echo 正在打开 JSON Crack 工具...
start "" "https://jsoncrack.com"
echo 请手动导入对话数据文件: %USERPROFILE%\.claude.json
pause
goto menu

:update_project_status
echo.
echo 🔄 更新项目状态...
python "%~dp0project-tracker.py" --update-status
pause
goto menu

:view_milestones
echo.
echo 🏆 查看开发里程碑...
python "%~dp0project-tracker.py" --show-milestones
pause
goto menu

:export_summary
echo.
echo 📤 导出项目总结...
python "%~dp0project-tracker.py" --export-summary
pause
goto menu

:sync_neo4j
echo.
echo 🧠 同步数据到Neo4j...
python "%~dp0neo4j-sync.py" --sync-all
pause
goto menu

:query_decisions
echo.
echo 🔍 查询技术决策历史...
python "%~dp0neo4j-query.py" --query-decisions
pause
goto menu

:search_knowledge
echo.
echo 📚 搜索经验知识...
set /p keyword="请输入搜索关键词: "
python "%~dp0neo4j-query.py" --search "%keyword%"
pause
goto menu

:generate_full_report
echo.
echo 🚀 生成完整分析报告...
python "%~dp0full-report-generator.py"
pause
goto menu

:cleanup_data
echo.
echo 🧹 清理历史数据...
echo 警告：此操作将清理30天前的对话数据
set /p confirm="确认清理? (y/N): "
if /i "%confirm%"=="y" python "%~dp0data-cleanup.py"
pause
goto menu

:configure_system
echo.
echo ⚙️ 配置系统设置...
python "%~dp0config-manager.py"
pause
goto menu

:exit
echo.
echo 👋 感谢使用Claude对话管理系统！
echo.
exit /b 0