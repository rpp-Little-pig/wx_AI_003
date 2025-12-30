@echo off
chcp 65001 >nul
setlocal

python -m pip install -r requirements.txt -f ./libs
if %errorlevel% neq 0 (
    echo 依赖安装失败，请检查 Python 和网络连接。
    pause
    exit /b 1
)

python desktop_app.py
