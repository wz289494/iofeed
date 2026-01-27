@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM IOFeed Windows 停止服务脚本

echo.
echo ==========================================
echo    IOFeed Windows 停止服务脚本
echo ==========================================
echo.

echo [INFO] 正在停止 IOFeed 服务...

REM 停止后端服务（通过窗口标题）
echo [INFO] 停止后端服务...
taskkill /F /FI "WINDOWTITLE eq IOFeed Backend*" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] 未找到后端服务窗口
) else (
    echo [SUCCESS] 后端服务已停止
)

REM 停止前端服务（通过窗口标题）
echo [INFO] 停止前端服务...
taskkill /F /FI "WINDOWTITLE eq IOFeed Frontend*" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] 未找到前端服务窗口
) else (
    echo [SUCCESS] 前端服务已停止
)

REM 通过端口停止进程（备用方案）
echo [INFO] 检查并停止占用端口的进程...

REM 停止占用 8002 端口的进程
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8002" ^| findstr "LISTENING"') do (
    echo [INFO] 停止占用 8002 端口的进程 (PID: %%a)
    taskkill /F /PID %%a >nul 2>&1
)

REM 停止占用 5173 端口的进程
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173" ^| findstr "LISTENING"') do (
    echo [INFO] 停止占用 5173 端口的进程 (PID: %%a)
    taskkill /F /PID %%a >nul 2>&1
)

REM 清理 PID 文件（如果存在）
if exist ".backend.pid" del /F /Q ".backend.pid" >nul 2>&1
if exist ".frontend.pid" del /F /Q ".frontend.pid" >nul 2>&1

echo.
echo [SUCCESS] 服务已全部停止
echo.

pause
