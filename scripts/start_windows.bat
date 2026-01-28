@echo off
REM Windows 开启前后端服务（后端 8002，前端 5173）

cd /d "%~dp0.."

REM 后端优先使用虚拟环境 Python（有 venv 时用 venv\Scripts\python.exe）
if exist "venv\Scripts\python.exe" (
    start "IOFeed-Backend" cmd /k "venv\Scripts\python.exe main.py"
) else (
    start "IOFeed-Backend" cmd /k "python main.py"
)
start "IOFeed-Frontend" cmd /k "cd webui && npm run dev"

echo 前后端服务已开启（后端 8002，前端 5173）
