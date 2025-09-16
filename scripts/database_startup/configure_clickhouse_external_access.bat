@echo off
chcp 65001 >nul
echo.
echo ========================================
echo   ClickHouse外部访问配置脚本 v1.0
echo   配置WSL ClickHouse允许Windows访问
echo ========================================
echo.

echo [1/3] 配置ClickHouse监听所有IP地址...
wsl --distribution Ubuntu-22.04 --exec sudo cp /etc/clickhouse-server/config.xml /etc/clickhouse-server/config.xml.backup
wsl --distribution Ubuntu-22.04 --exec sudo sed -i 's|<listen_host>127.0.0.1</listen_host>|<listen_host>0.0.0.0</listen_host>|g' /etc/clickhouse-server/config.xml

echo [2/3] 添加IPv4监听配置...
wsl --distribution Ubuntu-22.04 --exec bash -c "sudo tee /etc/clickhouse-server/config.d/listen-host.xml > /dev/null << 'EOF'
<yandex>
    <listen_host>0.0.0.0</listen_host>
    <http_port>8123</http_port>
    <tcp_port>9000</tcp_port>
</yandex>
EOF"

echo [3/3] 重启ClickHouse服务...
wsl --distribution Ubuntu-22.04 --exec sudo service clickhouse-server restart

echo.
echo 等待服务启动...
timeout /t 5 /nobreak >nul

echo.
echo 验证配置...
wsl --distribution Ubuntu-22.04 --exec bash -c "sudo netstat -tlnp | grep -E '(8123|9000)'"

echo.
echo ========================================
echo ClickHouse外部访问配置完成！
echo.
echo 现在可以从Windows访问:
echo   HTTP: http://172.24.250.43:8123
echo   TCP:  172.24.250.43:9000
echo.
echo DataGrip连接配置:
echo   主机: 172.24.250.43
echo   端口: 8123 (HTTP) 或 9000 (TCP)
echo   用户: default
echo   密码: 860721
echo   数据库: lianghua_clickhouse
echo ========================================
echo.
pause