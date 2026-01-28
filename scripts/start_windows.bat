@echo off
REM Windows 开启前后端服务（后端 8002，前端 5173）

cd /d "%~dp0.."

start "IOFeed-Backend" cmd /k "python main.py"
start "IOFeed-Frontend" cmd /k "cd webui && npm run dev"

echo 前后端服务已开启（后端 8002，前端 5173）
