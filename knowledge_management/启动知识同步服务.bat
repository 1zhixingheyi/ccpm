@echo off
chcp 65001 >nul
echo ========================================
echo  量化交易知识管理系统 - 自动同步服务
echo ========================================
echo.

cd /d "%~dp0\.."

echo [1/2] 检查Python环境...
python --version
if %errorlevel% neq 0 (
    echo ❌ Python环境异常，请检查Python安装
    pause
    exit /b 1
)

echo [2/2] 启动知识同步服务...
echo.
echo 📅 定时任务设置:
echo   - 每30分钟: 增量知识同步
echo   - 每天09:00: 完整知识同步  
echo   - 每天21:00: 完整知识同步
echo   - 每小时: 系统健康检查
echo.
echo 💡 按Ctrl+C停止服务
echo.

python knowledge_management\scripts\auto_knowledge_sync.py

echo.
echo 👋 知识同步服务已停止
pause