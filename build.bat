@echo off
chcp 65001 >nul
title Takakou 打包构建
echo ════════════════════════════════════════════════════
echo   Takakou PyInstaller 打包构建
echo ════════════════════════════════════════════════════
echo.
REM 进入后端目录
cd /d "%~dp0project\backend"
REM 检查 PyInstaller 是否安装
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [提示] 正在安装 PyInstaller...
    pip install pyinstaller
)
echo [步骤1/3] 清理旧打包产物...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
echo [步骤2/3] 执行 PyInstaller 打包...
python -m PyInstaller Takakou.spec --noconfirm
if errorlevel 1 (
    echo.
    echo [错误] 打包失败！请检查错误信息。
    pause
    exit /b 1
)
echo [步骤3/3] 整理打包产物...
REM 将前端资源复制到打包产物目录
if not exist dist\Takakou\frontend mkdir dist\Takakou\frontend
xcopy ..\frontend dist\Takakou\frontend /E /I /Y >nul
REM 将 start.bat 复制到打包产物目录
copy ..\..\start.bat dist\Takakou\ >nul
echo.
echo ════════════════════════════════════════════════════
echo   打包完成！
echo   产物目录: project\backend\dist\Takakou\
echo   使用方法: 将 dist\Takakou\ 文件夹复制到任意位置，
echo             双击 start.bat 即可运行
echo ════════════════════════════════════════════════════
echo.
pause
