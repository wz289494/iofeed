@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM IOFeed Windows 一键启动脚本
REM 功能：检查环境、安装依赖、启动前端和后端服务

echo.
echo ==========================================
echo    IOFeed Windows 一键启动脚本
echo ==========================================
echo.

REM 设置颜色（Windows 10+）
set "GREEN=[92m"
set "YELLOW=[93m"
set "RED=[91m"
set "BLUE=[94m"
set "NC=[0m"

REM 检查 Python
echo [INFO] 检查 Python 环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 未安装，请先安装 Python 3.8+
    pause
    exit /b 1
)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [INFO] 检测到 Python 版本: %PYTHON_VERSION%

REM 检查 Node.js
echo [INFO] 检查 Node.js 环境...
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js 未安装，请先安装 Node.js 18+
    pause
    exit /b 1
)
for /f %%i in ('node --version') do set NODE_VERSION=%%i
echo [INFO] 检测到 Node.js 版本: %NODE_VERSION%

REM 创建日志目录
if not exist "logs" mkdir logs

REM 检查虚拟环境
echo [INFO] 检查 Python 虚拟环境...
if not exist "venv" (
    echo [INFO] 创建 Python 虚拟环境...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] 虚拟环境创建失败
        pause
        exit /b 1
    )
    echo [SUCCESS] 虚拟环境创建成功
) else (
    echo [INFO] 虚拟环境已存在
)

REM 激活虚拟环境并安装后端依赖
echo [INFO] 安装后端依赖...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] 虚拟环境激活失败
    pause
    exit /b 1
)

REM 检查是否需要安装依赖
python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo [INFO] 正在安装后端依赖，请稍候...
    python -m pip install --upgrade pip >nul 2>&1
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] 后端依赖安装失败
        pause
        exit /b 1
    )
    echo [SUCCESS] 后端依赖安装完成
) else (
    echo [INFO] 后端依赖已安装
)

REM 检查前端依赖
echo [INFO] 检查前端依赖...
cd webui
if not exist "node_modules" (
    echo [INFO] 正在安装前端依赖，请稍候...
    call npm install
    if errorlevel 1 (
        echo [ERROR] 前端依赖安装失败
        cd ..
        pause
        exit /b 1
    )
    echo [SUCCESS] 前端依赖安装完成
) else (
    echo [INFO] 前端依赖已存在
)
cd ..

REM 检查 .env 文件
if not exist ".env" (
    echo [WARNING] .env 文件不存在，正在创建模板...
    (
        echo # MySQL 数据库密码
        echo DB_PASSWORD_WINDOWS=your_mysql_password
        echo DB_PASSWORD_LINUX=your_mysql_password
        echo.
        echo # 通义千问 API Key
        echo QWEN_API_KEY=your_qwen_api_key
        echo.
        echo # RSSHub 服务地址（可选）
        echo RSSHUB_IP_TWITTER=http://localhost:1200
        echo RSSHUB_IP_YOUTUBE=http://localhost:1200
    ) > .env
    echo [WARNING] 请编辑 .env 文件，填入正确的配置信息
    echo 按任意键继续（确保已配置 .env 文件）...
    pause >nul
) else (
    echo [INFO] .env 文件已存在
)

REM 停止可能正在运行的服务
echo [INFO] 检查并停止可能正在运行的服务...
taskkill /F /IM python.exe /FI "WINDOWTITLE eq IOFeed Backend*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq IOFeed Frontend*" >nul 2>&1

REM 查找并停止占用端口的进程
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8002" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)

REM 启动后端服务（在新窗口）
echo [INFO] 启动后端服务...
start "IOFeed Backend - http://localhost:8002" /D "%CD%" cmd /k "venv\Scripts\activate.bat && python main.py"
timeout /t 3 /nobreak >nul

REM 启动前端服务（在新窗口）
echo [INFO] 启动前端服务...
start "IOFeed Frontend - http://localhost:5173" /D "%CD%\webui" cmd /k "npm run dev"
timeout /t 5 /nobreak >nul

REM 打开浏览器
echo [INFO] 正在打开浏览器...
timeout /t 2 /nobreak >nul
start http://localhost:5173

echo.
echo ==========================================
echo [SUCCESS] 启动完成！
echo ==========================================
echo.
echo 📌 服务地址：
echo    前端: http://localhost:5173
echo    后端: http://localhost:8002
echo    API文档: http://localhost:8002/docs
echo.
echo 📝 日志文件：
echo    后端: logs/ 目录
echo    前端: 查看前端窗口输出
echo.
echo 🛑 停止服务：
echo    运行 stop.bat 或关闭对应的命令行窗口
echo.
echo 服务正在运行中，关闭此窗口不会停止服务...
echo.

pause
