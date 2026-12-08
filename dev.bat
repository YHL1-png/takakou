@echo off
chcp 65001 >nul
title Takakou 开发模式

echo ════════════════════════════════════════════════════
echo   Takakou 开发模式 (Development Mode)
echo   使用 Python 直接运行源码
echo ════════════════════════════════════════════════════
echo.

REM 进入后端目录
cd /d "%~dp0project\backend"

REM 检查 Python 是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

REM 检查依赖是否安装
python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装依赖...
    pip install -r requirements.txt
)

echo [启动] 开发服务器 http://127.0.0.1:8000/
echo.

REM 延迟3秒后打开浏览器
start /b cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8000/"

REM 启动开发服务器
python main.py

pause