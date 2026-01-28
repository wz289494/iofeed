#!/bin/bash
# Linux 关闭前后端服务（按端口 8002、5173 结束进程）
# 优化：提升健壮性，避免权限/命令缺失导致的报错

# 检查 lsof 命令是否存在（避免命令缺失报错）
if ! command -v lsof &> /dev/null; then
    echo "错误：未找到 lsof 命令，请先安装：sudo apt install lsof 或 sudo yum install lsof"
    exit 1
fi

# 要关闭的端口列表
PORTS=(8002 5173)

for port in "${PORTS[@]}"; do
  # 查找端口对应的PID（静默执行，屏蔽无关报错）
  pid=$(lsof -ti :"$port" 2>/dev/null)
  
  if [ -n "$pid" ]; then
    # 先尝试优雅终止（SIGTERM），失败再强制终止（SIGKILL）
    if kill "$pid" 2>/dev/null; then
      echo "已优雅关闭端口 $port 对应进程（PID: $pid）"
    else
      kill -9 "$pid" 2>/dev/null
      echo "已强制关闭端口 $port 对应进程（PID: $pid）"
    fi
  else
    echo "端口 $port 无运行进程"
  fi
done

echo "关闭完成"