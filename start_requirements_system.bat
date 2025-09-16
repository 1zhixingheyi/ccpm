@echo off
echo 🚀 启动需求发现和管理系统
echo ====================================

:: 激活虚拟环境（如果存在）
if exist .venv\Scripts\activate.bat (
    echo 📦 激活虚拟环境...
    call .venv\Scripts\activate.bat
) else (
    echo ⚠️ 未找到虚拟环境，使用系统Python
)

:: 检查必要的包
echo 🔍 检查依赖包...
python -c "import fastapi, uvicorn, aiofiles, httpx, pydantic" 2>nul
if errorlevel 1 (
    echo ❌ 缺少必要的依赖包，正在安装...
    pip install fastapi uvicorn aiofiles httpx pydantic
)

:: 启动系统
echo ✅ 启动需求发现和管理系统...
python start_requirements_system.py

pause