@echo off
REM MinIO服务重配置脚本
REM 目标: 将MinIO配置为使用项目标准凭据 lianghua_minio/liuyan860721
REM 创建时间: 2025-09-10

echo ====================================
echo MinIO服务重配置脚本
echo ====================================
echo.

echo 当前配置目标:
echo   访问密钥: lianghua_minio
echo   秘密密钥: liuyan860721
echo   端口: 9001 (API) / 9002 (控制台)
echo.

echo 步骤1: 停止现有MinIO服务...
echo 请手动停止MinIO服务 (按Ctrl+C或关闭MinIO窗口)
pause

echo.
echo 步骤2: 设置环境变量...
set MINIO_ROOT_USER=lianghua_minio
set MINIO_ROOT_PASSWORD=liuyan860721

echo 环境变量已设置:
echo   MINIO_ROOT_USER=%MINIO_ROOT_USER%
echo   MINIO_ROOT_PASSWORD=%MINIO_ROOT_PASSWORD%
echo.

echo 步骤3: 启动MinIO服务...
echo 正在启动MinIO服务，请稍候...
echo.

REM 启动MinIO服务
E:\Programs\DatabaseTools\MinIO\minio.exe server E:\Database\databases\minio --console-address ":9002"

REM 如果脚本执行到这里，说明MinIO已停止
echo.
echo MinIO服务已停止
echo.
echo 重配置完成后，请运行以下验证:
echo   1. 访问控制台: http://localhost:9002
echo   2. 使用新凭据登录: lianghua_minio / liuyan860721
echo   3. 运行Python验证脚本确认配置一致性
echo.
pause