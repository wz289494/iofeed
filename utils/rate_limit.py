"""
API请求频率限制工具模块
使用Redis实现基于IP的请求频率限制
"""
from typing import Optional, TYPE_CHECKING
from datetime import datetime
import redis

from utils.redis import get_redis_client
from utils.logger import get_logger

if TYPE_CHECKING:
    from fastapi import Request


# 初始化日志记录器
logger = get_logger('rate_limit')

# 默认限流配置：每分钟10次
DEFAULT_MAX_REQUESTS = 10
DEFAULT_WINDOW_SECONDS = 60  # 1分钟


def check_rate_limit(
    identifier: str,
    max_requests: int = DEFAULT_MAX_REQUESTS,
    window_seconds: int = DEFAULT_WINDOW_SECONDS,
    increment: bool = True
) -> tuple[bool, Optional[int]]:
    """
    检查请求是否超过频率限制
    
    Args:
        identifier: 标识符（通常是IP地址）
        max_requests: 时间窗口内允许的最大请求数，默认10次
        window_seconds: 时间窗口大小（秒），默认60秒（1分钟）
        increment: 是否增加计数，默认True（检查时增加，查询剩余时不增加）
        
    Returns:
        tuple[bool, Optional[int]]: 
            - 第一个值：是否允许请求（True=允许，False=拒绝）
            - 第二个值：剩余请求次数（如果允许）或None（如果拒绝）
    """
    try:
        client = get_redis_client()
        
        if client is None:
            # Redis不可用时，允许请求（降级处理）
            logger.warning("Redis不可用，跳过限流检查")
            return True, None
        
        # 构建Redis键：rate_limit:ip:window_timestamp
        # 使用当前分钟的时间戳作为窗口标识
        current_minute = int(datetime.now().timestamp() // window_seconds)
        redis_key = f"rate_limit:{identifier}:{current_minute}"
        
        if increment:
            # 增加计数并检查
            # 获取当前窗口的请求计数
            current_count = client.get(redis_key)
            
            if current_count is None:
                # 当前窗口没有请求，初始化计数为1
                # 设置过期时间为窗口大小+1秒（防止边界情况）
                client.setex(redis_key, window_seconds + 1, 1)
                return True, max_requests - 1
            
            # 转换为整数
            count = int(current_count)
            
            if count >= max_requests:
                # 超过限制
                logger.warning(f"IP {identifier} 请求频率超限：{count}/{max_requests}")
                return False, None
            
            # 增加计数
            new_count = client.incr(redis_key)
            
            # 如果这是第一次设置（incr返回1），需要设置过期时间
            if new_count == 1:
                client.expire(redis_key, window_seconds + 1)
            
            remaining = max_requests - new_count
            return True, remaining
        else:
            # 只查询不增加计数（用于获取剩余次数）
            current_count = client.get(redis_key)
            if current_count is None:
                return True, max_requests
            count = int(current_count)
            remaining = max(0, max_requests - count)
            return True, remaining
        
    except redis.ConnectionError as e:
        logger.error(f"Redis连接失败，跳过限流检查: {str(e)}")
        # Redis连接失败时，允许请求（降级处理）
        return True, None
    except Exception as e:
        logger.error(f"限流检查失败: {str(e)}")
        # 发生异常时，允许请求（降级处理）
        return True, None


def get_client_ip(request: "Request") -> str:
    """
    从FastAPI请求对象中获取客户端IP地址
    
    Args:
        request: FastAPI请求对象
        
    Returns:
        str: 客户端IP地址
    """
    # 优先从X-Forwarded-For头获取（如果使用反向代理）
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # X-Forwarded-For可能包含多个IP，取第一个
        ip = forwarded_for.split(",")[0].strip()
        if ip:
            return ip
    
    # 从X-Real-IP头获取（Nginx等反向代理）
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    
    # 直接从客户端获取
    if request.client:
        return request.client.host
    
    # 默认值
    return "unknown"
