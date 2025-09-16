@echo off
REM WSL免密sudo配置批处理脚本
REM ================================

echo 🚀 配置WSL用户级完全免密sudo
echo =======================================

echo 🔍 检查WSL状态...
wsl whoami

echo.
echo 🔧 配置liuyan用户免密sudo...
wsl bash -c "echo 'liuyan ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/wsl-nopasswd"

echo.
echo 📋 验证配置内容...
wsl sudo cat /etc/sudoers.d/wsl-nopasswd

echo.
echo 🧪 测试免密sudo...
wsl sudo whoami

echo.
echo ⚡ 测试systemctl性能...
wsl sudo systemctl status ssh

echo.
echo ✅ WSL免密sudo配置完成！
echo ✨ 现在ClickHouse可以无延迟自动启动
pause