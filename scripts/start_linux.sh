#!/bin/bash
# Linux 开启前后端服务（后端 8002，前端 5173）
# 优化：确保退出SSH后服务不中断

# 脚本防重复执行（可选，避免多次启动端口冲突）
check_port() {
    local port=$1
    if lsof -i:$port -t >/dev/null; then
        echo "端口 $port 已被占用，服务可能已启动"
        return 1
    fi
    return 0
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$SCRIPT_DIR")"
cd "$ROOT" || exit 1

# 按日期保存日志
LOG_DIR="$ROOT/logs"
mkdir -p "$LOG_DIR"
DATE_LOG=$(date +%Y-%m-%d)
BACKEND_LOG="$LOG_DIR/backend-$DATE_LOG.log"
FRONTEND_LOG="$LOG_DIR/frontend-$DATE_LOG.log"

# 后端使用虚拟环境 Python（有 venv 时优先用 venv/bin/python）
PYTHON="python"
if [ -x "$ROOT/venv/bin/python" ]; then
    PYTHON="$ROOT/venv/bin/python"
fi

# 后台启动后端（彻底脱离终端，按日期写 log）
if check_port 8002; then
    nohup "$PYTHON" main.py >> "$BACKEND_LOG" 2>&1 &
    disown $!  # 让进程脱离当前会话
    echo "后端已启动 (端口 8002)，日志: $BACKEND_LOG"
fi

# 后台启动前端（彻底脱离终端，按日期写 log）
if check_port 5173; then
    nohup sh -c "cd webui && npm run dev" >> "$FRONTEND_LOG" 2>&1 &
    disown $!  # 让进程脱离当前会话
    echo "前端已启动 (端口 5173)，日志: $FRONTEND_LOG"
fi

echo "前后端服务已开启（退出SSH不中断）"