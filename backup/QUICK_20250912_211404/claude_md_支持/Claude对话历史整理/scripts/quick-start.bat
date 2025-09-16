@echo off
chcp 65001 >nul
cls
echo.
echo ========================================
echo    🚀 Claude对话管理系统 快速启动
echo ========================================
echo.
echo 🎯 欢迎使用Claude对话管理系统！
echo 📍 位置: Claude对话历史整理目录
echo.
echo 📋 快速操作菜单:
echo.
echo   [1] 🔧 初始化配置
echo   [2] 📊 分析最近对话
echo   [3] 🏆 更新项目进展  
echo   [4] 📄 生成完整报告
echo   [5] 🧠 配置Neo4j
echo   [6] 🧹 数据清理
echo   [7] 🎮 进入管理控制台
echo.
echo   [h] 📚 查看帮助
echo   [0] 👋 退出
echo.
set /p choice="请选择功能 (0-7, h): "

if "%choice%"=="1" goto init_config
if "%choice%"=="2" goto analyze_conversations
if "%choice%"=="3" goto update_projects
if "%choice%"=="4" goto generate_report
if "%choice%"=="5" goto setup_neo4j
if "%choice%"=="6" goto cleanup_data
if "%choice%"=="7" goto management_console
if "%choice%"=="h" goto show_help
if "%choice%"=="0" goto exit
goto menu

:init_config
echo.
echo 🔧 初始化系统配置...
echo.
echo 正在创建默认配置...
python "%~dp0config-manager.py" --show
echo.
echo 是否要进行交互式配置？
set /p config_choice="(Y/n): "
if /i not "%config_choice%"=="n" (
    python "%~dp0config-manager.py" --interactive
)
echo.
echo ✅ 配置初始化完成！
pause
goto menu

:analyze_conversations
echo.
echo 📊 分析最近的对话记录...
echo.
python "%~dp0conversation-parser.py" --mode latest --days 7 --output both
echo.
echo ✅ 对话分析完成！
echo 📁 输出位置: ..\output_directories\analysis_output\
pause
goto menu

:update_projects
echo.
echo 🏆 更新项目开发进展...
echo.
python "%~dp0project-tracker.py" --update-status
echo.
echo 📋 生成项目进展报告...
python "%~dp0project-tracker.py" --generate-report
echo.
echo ✅ 项目进展更新完成！
echo 📁 输出位置: ..\output_directories\project_reports\
pause
goto menu

:generate_report
echo.
echo 📄 生成完整分析报告...
echo ⏳ 这可能需要几分钟时间...
echo.
python "%~dp0full-report-generator.py"
echo.
echo ✅ 完整报告生成完成！
echo 📁 输出位置: ..\output_directories\comprehensive_reports\
pause
goto menu

:setup_neo4j
echo.
echo 🧠 配置Neo4j知识图谱...
echo.
echo ⚠️ 注意: 需要先安装和运行Neo4j服务
echo.
echo 1. 测试Neo4j连接
python "%~dp0neo4j-sync.py" --test-connection
echo.
echo 2. 是否要初始化数据库结构？
set /p neo4j_choice="(y/N): "
if /i "%neo4j_choice%"=="y" (
    python "%~dp0neo4j-sync.py" --init-schema
    echo.
    echo 3. 是否要同步现有数据？
    set /p sync_choice="(y/N): "
    if /i "%sync_choice%"=="y" (
        python "%~dp0neo4j-sync.py" --sync-all
    )
)
echo.
echo ✅ Neo4j配置完成！
pause
goto menu

:cleanup_data
echo.
echo 🧹 数据清理...
echo.
echo 正在扫描可清理的文件...
python "%~dp0data-cleanup.py" --preview
echo.
echo 是否要进行交互式清理？
set /p cleanup_choice="(y/N): "
if /i "%cleanup_choice%"=="y" (
    python "%~dp0data-cleanup.py" --interactive
)
echo.
echo ✅ 数据清理完成！
pause
goto menu

:management_console
echo.
echo 🎮 启动管理控制台...
"%~dp0conversation-manager.bat"
goto menu

:show_help
cls
echo.
echo ========================================
echo    📚 Claude对话管理系统帮助
echo ========================================
echo.
echo 🎯 系统功能介绍:
echo.
echo 📊 对话分析:
echo    - 自动解析Claude对话记录(.claude.json)
echo    - 按项目分类统计活动
echo    - 提取技术决策和问题记录
echo    - 生成可视化分析报告
echo.
echo 🏆 项目跟踪:
echo    - 跟踪项目开发进展
echo    - 记录完成的里程碑
echo    - 分析技术决策历史
echo    - 监控遇到的问题
echo.
echo 🧠 知识图谱 (Neo4j):
echo    - 构建项目知识网络
echo    - 关联技术决策和问题
echo    - 智能知识检索
echo    - 项目关系分析
echo.
echo 📄 报告生成:
echo    - 综合分析报告
echo    - 工作效率评估
echo    - 改进建议
echo    - 可视化图表
echo.
echo 🔧 配置管理:
echo    - 个性化设置
echo    - 自动化规则
echo    - 数据保留策略
echo    - 通知配置
echo.
echo 🧹 数据清理:
echo    - 自动清理历史数据
echo    - 智能备份机制
echo    - 存储空间优化
echo    - 清理历史记录
echo.
echo ========================================
echo.
echo 💡 快速上手建议:
echo    1. 首先运行"初始化配置"
echo    2. 分析最近的对话记录
echo    3. 查看生成的项目进展
echo    4. 根据需要配置Neo4j
echo    5. 定期生成完整报告
echo.
echo 📁 文件位置:
echo    - 系统文件: %~dp0
echo    - 输出文件: %~dp0..\output_directories\
echo    - 配置文件: %~dp0..\conversation_manager_config.json
echo    - 跟踪数据: %~dp0..\project_tracking.json
echo.
echo 🌟 JSON Crack可视化:
echo    1. 访问 https://jsoncrack.com
echo    2. 导入生成的JSON分析文件
echo    3. 交互式探索数据关系
echo.
echo ========================================
pause
goto menu

:exit
echo.
echo 👋 感谢使用Claude对话管理系统！
echo.
echo 💡 提示:
echo    - 建议定期运行完整分析报告
echo    - 可以将此脚本添加到快捷方式
echo    - 查看生成的报告文件获取详细信息
echo.
echo 📁 系统位置: %~dp0
echo.
exit /b 0

:menu
cls
goto :eof