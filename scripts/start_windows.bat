@echo off
REM Windows 开启前后端服务（后端 8002，前端 5173）
REM 生产环境：前端先构建，再启动预览服务器

cd /d "%~dp0.."

REM 后端优先使用虚拟环境 Python（有 venv 时用 venv\Scripts\python.exe）
if exist "venv\Scripts\python.exe" (
    start "IOFeed-Backend" cmd /k "venv\Scripts\python.exe main.py"
) else (
    start "IOFeed-Backend" cmd /k "python main.py"
)

REM 前端构建和启动（生产环境）
if not exist "webui\dist" (
    echo 开始构建前端生产版本...
    cd webui
    call npm run build
    if errorlevel 1 (
        echo 前端构建失败
        cd ..
        exit /b 1
    )
    echo 前端构建完成
    cd ..
) else (
    echo 前端已构建，跳过构建步骤
)

REM 启动预览服务器（提供构建后的静态文件）
start "IOFeed-Frontend" cmd /k "cd webui && npm run preview -- --host --port 5173"

echo 前后端服务已开启（后端 8002，前端 5173，生产模式）
