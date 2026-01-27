#!/bin/bash

# IOFeed 停止服务脚本

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_info "正在停止 IOFeed 服务..."

# 停止后端服务
if [ -f ".backend.pid" ]; then
    BACKEND_PID=$(cat .backend.pid)
    if ps -p $BACKEND_PID > /dev/null 2>&1; then
        kill $BACKEND_PID 2>/dev/null
        print_info "后端服务已停止 (PID: $BACKEND_PID)"
    else
        print_warning "后端服务进程不存在"
    fi
    rm .backend.pid
else
    print_warning "未找到后端服务 PID 文件"
fi

# 停止前端服务
if [ -f ".frontend.pid" ]; then
    FRONTEND_PID=$(cat .frontend.pid)
    if ps -p $FRONTEND_PID > /dev/null 2>&1; then
        kill $FRONTEND_PID 2>/dev/null
        print_info "前端服务已停止 (PID: $FRONTEND_PID)"
    else
        print_warning "前端服务进程不存在"
    fi
    rm .frontend.pid
else
    print_warning "未找到前端服务 PID 文件"
fi

# 尝试通过端口杀死进程（备用方案）
if command -v lsof &> /dev/null; then
    # 杀死占用 8002 端口的进程
    LSOF_PID=$(lsof -ti:8002 2>/dev/null)
    if [ ! -z "$LSOF_PID" ]; then
        kill $LSOF_PID 2>/dev/null
        print_info "已停止占用 8002 端口的进程"
    fi
    
    # 杀死占用 5173 端口的进程
    LSOF_PID=$(lsof -ti:5173 2>/dev/null)
    if [ ! -z "$LSOF_PID" ]; then
        kill $LSOF_PID 2>/dev/null
        print_info "已停止占用 5173 端口的进程"
    fi
fi

print_info "服务已全部停止"
