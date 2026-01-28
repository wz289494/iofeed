@echo off
REM Windows 关闭前后端服务（按端口 8002、5173 结束进程）

for %%p in (8002 5173) do (
  for /f "tokens=5" %%a in ('netstat -ano ^| findstr :%%p ^| findstr LISTENING') do (
    taskkill /PID %%a /F >nul 2>&1
    echo 已关闭端口 %%p 对应进程
  )
)
echo 关闭完成
