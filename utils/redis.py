"""
Redis基本操作模块
提供Redis的连接和基本操作功能
"""
from typing import Optional, Any
import json
import redis

from config.database import redis_config
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('redis_utils')

# Redis客户端实例（单例模式）
_redis_client: Optional[redis.Redis] = None


def get_redis_client() -> Optional[redis.Redis]:
    """
    获取Redis客户端连接（单例模式）
    
    Returns:
        redis.Redis: Redis客户端实例，如果连接失败则返回None
    """
    global _redis_client
    
    if _redis_client is None:
        try:
            _redis_client = redis.Redis(**redis_config)
            # 测试连接
            _redis_client.ping()
            logger.info("Redis连接成功")
        except redis.ConnectionError as e:
            logger.error(f"Redis连接失败: {str(e)}")
            _redis_client = None
            return None
        except Exception as e:
            logger.error(f"Redis初始化失败: {str(e)}")
            _redis_client = None
            return None
    
    return _redis_client


def redis_set(key: str, value: Any, json_encode: bool = True) -> bool:
    """
    设置Redis键值对
    
    Args:
        key: Redis键
        value: 值（如果是字典或列表，会自动转换为JSON）
        json_encode: 是否自动JSON编码，默认为True
        
    Returns:
        bool: 操作是否成功
    """
    try:
        client = get_redis_client()
        
        if client is None:
            logger.warning("Redis客户端不可用，跳过设置操作")
            return False
        
        if json_encode and isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        
        client.set(key, value)
        return True
        
    except redis.ConnectionError as e:
        logger.error(f"Redis连接失败: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"设置Redis键值失败: {str(e)}")
        return False


def redis_get(key: str, json_decode: bool = True) -> Optional[Any]:
    """
    获取Redis键值
    
    Args:
        key: Redis键
        json_decode: 是否自动JSON解码，默认为True
        
    Returns:
        Any: 键对应的值，如果不存在或失败则返回None
    """
    try:
        client = get_redis_client()
        
        if client is None:
            logger.warning("Redis客户端不可用，返回None")
            return None
        
        value = client.get(key)
        
        if value is None:
            return None
        
        if json_decode:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                # 如果不是JSON格式，返回原始字符串
                return value
        
        return value
        
    except redis.ConnectionError as e:
        logger.error(f"Redis连接失败: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"获取Redis键值失败: {str(e)}")
        return None


def redis_exists(key: str) -> bool:
    """
    检查Redis键是否存在
    
    Args:
        key: Redis键
        
    Returns:
        bool: 键是否存在
    """
    try:
        client = get_redis_client()
        if client is None:
            return False
        return client.exists(key) > 0
    except redis.ConnectionError as e:
        logger.error(f"Redis连接失败: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"检查Redis键失败: {str(e)}")
        return False


def redis_delete(key: str) -> bool:
    """
    删除Redis键
    
    Args:
        key: Redis键
        
    Returns:
        bool: 操作是否成功
    """
    try:
        client = get_redis_client()
        if client is None:
            return False
        client.delete(key)
        return True
    except redis.ConnectionError as e:
        logger.error(f"Redis连接失败: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"删除Redis键失败: {str(e)}")
        return False
