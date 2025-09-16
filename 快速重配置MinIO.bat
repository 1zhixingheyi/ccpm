@echo off
chcp 65001 >nul
REM MinIO快速重配置脚本 - 使用项目标准凭据
REM 目标凭据: lianghua_minio / liuyan860721

echo.
echo ========================================
echo MinIO快速重配置脚本
echo ========================================
echo 目标: 使用 lianghua_minio / liuyan860721
echo.

echo 1. 设置环境变量...
set MINIO_ROOT_USER=lianghua_minio
set MINIO_ROOT_PASSWORD=liuyan860721

echo    MINIO_ROOT_USER=%MINIO_ROOT_USER%
echo    MINIO_ROOT_PASSWORD=%MINIO_ROOT_PASSWORD%
echo    ✅ 环境变量设置完成
echo.

echo 2. 停止现有MinIO进程...
taskkill /F /IM minio.exe 2>nul
if %errorlevel% == 0 (
    echo    ✅ 已停止现有MinIO进程
) else (
    echo    ℹ️  没有发现运行中的MinIO进程
)
timeout /t 2 /nobreak >nul
echo.

echo 3. 启动MinIO服务...
echo    启动目录: E:\Database\databases\minio
echo    控制台端口: 9002
echo    API端口: 9001
echo.
echo    ⚠️  MinIO启动后，请在新命令行窗口运行验证:
echo       cd E:\AI\code_2\lianghua\lianghuakaifa_v2
echo       python scripts/verify_minio_config.py
echo.

REM 启动MinIO - 使用完整路径和明确的参数
"E:\Programs\DatabaseTools\MinIO\minio.exe" server "E:\Database\databases\minio" --console-address ":9002"

echo.
echo ========================================
echo MinIO服务已退出
echo ========================================
echo 如需重新启动，请重新运行此脚本
pause