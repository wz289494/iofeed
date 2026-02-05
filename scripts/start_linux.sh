#!/bin/bash
# Linux 开启前后端服务（后端 8002，前端 5173）
# 生产环境：前端先构建，再启动预览服务器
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

# 检查前端是否已构建
check_build() {
    if [ ! -d "$ROOT/webui/dist" ]; then
        echo "前端未构建，需要先运行构建"
        return 1
    fi
    return 0
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$SCRIPT_DIR")"
cd "$ROOT" || exit 1

# 按日期保存日志，并做简单的日志轮转（保留最近 3 天）
LOG_DIR="$ROOT/logs"
mkdir -p "$LOG_DIR"

# 删除 3 天前的历史日志（mtime +2 表示严格大于 2 天，即保留最近 3 天）
find "$LOG_DIR" -type f -name "backend-*.log" -mtime +2 -delete 2>/dev/null
find "$LOG_DIR" -type f -name "frontend-*.log" -mtime +2 -delete 2>/dev/null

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

# 前端构建和启动（生产环境）
if check_port 5173; then
    # 检查是否需要构建（dist目录不存在时构建）
    if [ ! -d "$ROOT/webui/dist" ]; then
        echo "开始构建前端生产版本..."
        cd webui || exit 1
        if npm run build >> "$FRONTEND_LOG" 2>&1; then
            echo "前端构建完成"
            cd "$ROOT" || exit 1
        else
            echo "前端构建失败，请检查日志: $FRONTEND_LOG"
            cd "$ROOT" || exit 1
            exit 1
        fi
    else
        echo "前端已构建，跳过构建步骤"
    fi
    
    # 启动预览服务器（提供构建后的静态文件，指定端口5173）
    nohup sh -c "cd webui && npm run preview -- --host --port 5173" >> "$FRONTEND_LOG" 2>&1 &
    disown $!  # 让进程脱离当前会话
    echo "前端已启动 (端口 5173，生产模式)，日志: $FRONTEND_LOG"
fi

echo "前后端服务已开启（退出SSH不中断）"