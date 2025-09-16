# MinIO启动脚本 - 使用项目标准凭据
$env:MINIO_ROOT_USER = "lianghua_minio"
$env:MINIO_ROOT_PASSWORD = "liuyan860721"

Write-Host "设置MinIO环境变量:"
Write-Host "  MINIO_ROOT_USER: $env:MINIO_ROOT_USER"
Write-Host "  MINIO_ROOT_PASSWORD: $env:MINIO_ROOT_PASSWORD"

# 停止现有的MinIO进程
Get-Process -Name "minio" -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2

Write-Host "启动MinIO服务..."
Start-Process -FilePath "E:\Programs\DatabaseTools\MinIO\minio.exe" -ArgumentList "server", "E:\Database\databases\minio", "--console-address", ":9002" -WindowStyle Hidden

Start-Sleep -Seconds 5
Write-Host "MinIO已启动，控制台地址: http://localhost:9002"
Write-Host "登录凭据: lianghua_minio / liuyan860721"