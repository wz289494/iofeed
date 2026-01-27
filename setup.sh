#!/bin/bash

# IOFeed 自动化部署脚本
# 适用于 Linux 系统
# 功能：创建虚拟环境、安装依赖、启动服务

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查命令是否存在
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "$1 未安装，请先安装 $1"
        exit 1
    fi
}

# 检查 Python 版本
check_python_version() {
    if command -v python3 &> /dev/null; then
        PYTHON_CMD=python3
    elif command -v python &> /dev/null; then
        PYTHON_CMD=python
    else
        print_error "Python 未安装，请先安装 Python 3.8+"
        exit 1
    fi
    
    PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
    print_info "检测到 Python 版本: $PYTHON_VERSION"
    
    # 检查版本是否 >= 3.8
    if ! $PYTHON_CMD -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)" 2>/dev/null; then
        print_error "Python 版本过低，需要 Python 3.8+"
        exit 1
    fi
}

# 检查 Node.js 版本
check_node_version() {
    if ! command -v node &> /dev/null; then
        print_error "Node.js 未安装，请先安装 Node.js 18+"
        exit 1
    fi
    
    NODE_VERSION=$(node --version)
    print_info "检测到 Node.js 版本: $NODE_VERSION"
}

# 检查 MySQL 连接
check_mysql() {
    print_info "检查 MySQL 连接..."
    if command -v mysql &> /dev/null; then
        if mysql -u root -e "SELECT 1" &> /dev/null; then
            print_success "MySQL 连接正常"
        else
            print_warning "MySQL 连接失败，请确保 MySQL 服务已启动并配置正确"
        fi
    else
        print_warning "未检测到 mysql 客户端，跳过 MySQL 连接检查"
    fi
}

# 检查 Redis 连接
check_redis() {
    print_info "检查 Redis 连接..."
    if command -v redis-cli &> /dev/null; then
        if redis-cli ping &> /dev/null; then
            print_success "Redis 连接正常"
        else
            print_warning "Redis 连接失败，请确保 Redis 服务已启动"
        fi
    else
        print_warning "未检测到 redis-cli，跳过 Redis 连接检查"
    fi
}

# 创建虚拟环境
create_venv() {
    if [ -d "venv" ]; then
        print_warning "虚拟环境已存在，跳过创建"
    else
        print_info "创建 Python 虚拟环境..."
        $PYTHON_CMD -m venv venv
        print_success "虚拟环境创建成功"
    fi
}

# 激活虚拟环境并安装依赖
install_backend_deps() {
    print_info "安装后端依赖..."
    source venv/bin/activate
    pip install --upgrade pip > /dev/null 2>&1
    pip install -r requirements.txt
    print_success "后端依赖安装完成"
}

# 安装前端依赖
install_frontend_deps() {
    print_info "安装前端依赖..."
    cd webui
    
    if [ -d "node_modules" ]; then
        print_warning "前端依赖已存在，跳过安装"
    else
        npm install
        print_success "前端依赖安装完成"
    fi
    
    cd ..
}

# 构建前端
build_frontend() {
    print_info "构建前端项目..."
    cd webui
    npm run build
    print_success "前端构建完成"
    cd ..
}

# 检查环境变量文件
check_env_file() {
    if [ ! -f ".env" ]; then
        print_warning ".env 文件不存在，正在创建模板..."
        cat > .env << EOF
# MySQL 数据库密码
DB_PASSWORD_WINDOWS=your_mysql_password
DB_PASSWORD_LINUX=your_mysql_password

# 通义千问 API Key
QWEN_API_KEY=your_qwen_api_key

# RSSHub 服务地址（可选）
RSSHUB_IP_TWITTER=http://localhost:1200
RSSHUB_IP_YOUTUBE=http://localhost:1200
EOF
        print_warning "请编辑 .env 文件，填入正确的配置信息"
        read -p "按 Enter 键继续（确保已配置 .env 文件）..."
    else
        print_success ".env 文件已存在"
    fi
}

# 启动后端服务
start_backend() {
    print_info "启动后端服务..."
    source venv/bin/activate
    
    # 在后台启动后端服务
    nohup $PYTHON_CMD main.py > logs/backend.log 2>&1 &
    BACKEND_PID=$!
    echo $BACKEND_PID > .backend.pid
    
    print_success "后端服务已启动（PID: $BACKEND_PID）"
    print_info "后端日志: logs/backend.log"
    
    # 等待后端启动
    sleep 3
    
    # 检查后端是否启动成功
    if curl -s http://localhost:8002/docs > /dev/null 2>&1; then
        print_success "后端服务运行正常"
    else
        print_warning "后端服务可能还在启动中，请稍后访问 http://localhost:8002"
    fi
}

# 启动前端服务
start_frontend() {
    print_info "启动前端服务..."
    cd webui
    
    # 在后台启动前端服务
    nohup npm run dev > ../logs/frontend.log 2>&1 &
    FRONTEND_PID=$!
    echo $FRONTEND_PID > ../.frontend.pid
    
    cd ..
    
    print_success "前端服务已启动（PID: $FRONTEND_PID）"
    print_info "前端日志: logs/frontend.log"
    
    # 等待前端启动
    sleep 5
    
    # 检查前端是否启动成功
    if curl -s http://localhost:5173 > /dev/null 2>&1; then
        print_success "前端服务运行正常"
    else
        print_warning "前端服务可能还在启动中，请稍后访问 http://localhost:5173"
    fi
}

# 打开浏览器
open_browser() {
    sleep 2
    print_info "正在打开浏览器..."
    
    if command -v xdg-open &> /dev/null; then
        xdg-open http://localhost:5173 &
    elif command -v gnome-open &> /dev/null; then
        gnome-open http://localhost:5173 &
    elif command -v open &> /dev/null; then
        open http://localhost:5173 &
    else
        print_warning "无法自动打开浏览器，请手动访问: http://localhost:5173"
    fi
}

# 清理函数
cleanup() {
    print_info "正在停止服务..."
    
    if [ -f ".backend.pid" ]; then
        BACKEND_PID=$(cat .backend.pid)
        if ps -p $BACKEND_PID > /dev/null 2>&1; then
            kill $BACKEND_PID 2>/dev/null || true
        fi
        rm .backend.pid
    fi
    
    if [ -f ".frontend.pid" ]; then
        FRONTEND_PID=$(cat .frontend.pid)
        if ps -p $FRONTEND_PID > /dev/null 2>&1; then
            kill $FRONTEND_PID 2>/dev/null || true
        fi
        rm .frontend.pid
    fi
    
    print_success "服务已停止"
}

# 主函数
main() {
    echo ""
    echo "=========================================="
    echo "    IOFeed 自动化部署脚本"
    echo "=========================================="
    echo ""
    
    # 检查必要的命令
    check_python_version
    check_node_version
    
    # 检查服务
    check_mysql
    check_redis
    
    # 检查环境变量
    check_env_file
    
    # 创建日志目录
    mkdir -p logs
    
    # 创建虚拟环境
    create_venv
    
    # 安装依赖
    install_backend_deps
    install_frontend_deps
    
    # 构建前端
    build_frontend
    
    # 启动服务
    start_backend
    start_frontend
    
    # 打开浏览器
    open_browser
    
    echo ""
    echo "=========================================="
    print_success "部署完成！"
    echo "=========================================="
    echo ""
    echo "📌 服务地址："
    echo "   前端: http://localhost:5173"
    echo "   后端: http://localhost:8002"
    echo "   API文档: http://localhost:8002/docs"
    echo ""
    echo "📝 日志文件："
    echo "   后端: logs/backend.log"
    echo "   前端: logs/frontend.log"
    echo ""
    echo "🛑 停止服务："
    echo "   ./stop.sh 或按 Ctrl+C"
    echo ""
    
    # 等待用户中断
    trap cleanup EXIT INT TERM
    
    print_info "服务正在运行中，按 Ctrl+C 停止..."
    wait
}

# 运行主函数
main
