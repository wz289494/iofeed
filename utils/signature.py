"""
请求签名工具模块
生成和校验基于时间戳和MD5的请求签名
"""
import hashlib
import time
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import Request

from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('signature')

# 签名过期时间（秒），默认5分钟
SIGNATURE_EXPIRY_SECONDS = 300


def generate_signature(timestamp: int, secret_key: str) -> str:
    """
    生成签名：MD5(时间戳 + 密钥)
    
    Args:
        timestamp: Unix时间戳（秒）
        secret_key: 签名密钥
        
    Returns:
        str: MD5签名字符串（32位十六进制）
    """
    # 拼接时间戳和密钥
    sign_string = f"{timestamp}{secret_key}"
    
    # 计算MD5
    md5_hash = hashlib.md5(sign_string.encode('utf-8'))
    signature = md5_hash.hexdigest()
    
    return signature


def verify_signature(
    timestamp: int,
    signature: str,
    secret_key: str,
    expiry_seconds: int = SIGNATURE_EXPIRY_SECONDS
) -> tuple[bool, Optional[str]]:
    """
    校验签名是否有效
    
    Args:
        timestamp: Unix时间戳（秒）
        signature: 待校验的签名
        secret_key: 签名密钥
        expiry_seconds: 签名过期时间（秒），默认5分钟
        
    Returns:
        tuple[bool, Optional[str]]: 
            - 第一个值：是否有效（True=有效，False=无效）
            - 第二个值：错误信息（如果无效）
    """
    # 检查时间戳格式
    if not isinstance(timestamp, int) or timestamp <= 0:
        return False, "时间戳格式错误"
    
    # 检查签名格式（MD5应该是32位十六进制字符串）
    if not signature or len(signature) != 32:
        return False, "签名格式错误"
    
    # 检查时间戳是否过期
    current_timestamp = int(time.time())
    time_diff = abs(current_timestamp - timestamp)
    
    if time_diff > expiry_seconds:
        return False, f"签名已过期（时间差: {time_diff}秒，允许: {expiry_seconds}秒）"
    
    # 重新计算签名
    expected_signature = generate_signature(timestamp, secret_key)
    
    # 比较签名（使用安全的字符串比较，防止时序攻击）
    if not _secure_compare(signature.lower(), expected_signature.lower()):
        return False, "签名校验失败"
    
    return True, None


def _secure_compare(a: str, b: str) -> bool:
    """
    安全的字符串比较，防止时序攻击
    
    Args:
        a: 字符串a
        b: 字符串b
        
    Returns:
        bool: 是否相等
    """
    if len(a) != len(b):
        return False
    
    result = 0
    for x, y in zip(a, b):
        result |= ord(x) ^ ord(y)
    
    return result == 0


def get_signature_from_request(request: "Request") -> tuple[Optional[int], Optional[str]]:
    """
    从请求头中提取时间戳和签名
    
    Args:
        request: FastAPI 请求对象
        
    Returns:
        tuple[Optional[int], Optional[str]]: (时间戳, 签名)
    """
    # 从请求头获取时间戳和签名
    timestamp_str = request.headers.get("X-Timestamp")
    signature = request.headers.get("X-Signature")
    
    # 解析时间戳
    timestamp = None
    if timestamp_str:
        try:
            timestamp = int(timestamp_str)
        except (ValueError, TypeError):
            pass
    
    return timestamp, signature


def validate_request_signature(
    request: "Request",
    secret_key: str,
    expiry_seconds: int = SIGNATURE_EXPIRY_SECONDS
) -> tuple[bool, Optional[str]]:
    """
    校验请求签名
    
    Args:
        request: FastAPI 请求对象
        secret_key: 签名密钥
        expiry_seconds: 签名过期时间（秒）
        
    Returns:
        tuple[bool, Optional[str]]: 
            - 第一个值：是否有效（True=有效，False=无效）
            - 第二个值：错误信息（如果无效）
    """
    # 获取时间戳和签名
    timestamp, signature = get_signature_from_request(request)
    
    # 检查是否缺少时间戳或签名
    if timestamp is None:
        return False, "缺少 X-Timestamp 请求头"
    
    if not signature:
        return False, "缺少 X-Signature 请求头"
    
    # 校验签名
    return verify_signature(timestamp, signature, secret_key, expiry_seconds)
