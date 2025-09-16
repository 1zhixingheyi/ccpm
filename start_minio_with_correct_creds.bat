@echo off
set MINIO_ROOT_USER=lianghua_minio
set MINIO_ROOT_PASSWORD=liuyan860721
echo Starting MinIO with credentials: %MINIO_ROOT_USER%
"E:\Programs\DatabaseTools\MinIO\minio.exe" server "E:\Database\databases\minio" --console-address ":9002"