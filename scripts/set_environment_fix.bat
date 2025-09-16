@echo off
echo 🚀 设置Python UTF-8环境变量...
setx PYTHONIOENCODING utf-8
setx PYTHONUTF8 1
setx PYTHONLEGACYWINDOWSUTF8MODE 1
echo ✅ 环境变量设置完成，重启命令行后生效
pause
