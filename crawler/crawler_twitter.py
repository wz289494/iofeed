"""
Twitter爬虫模块
通过RSSHub获取Twitter用户的时间线数据
"""
from typing import Optional
import requests
from requests import Response
from requests import Session

from config.settings import rsshub_ip_twitter
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('crawler_twitter')

# 创建全局 Session 对象（参考代码使用 Session）
_session = None

def _get_session() -> Session:
    """获取或创建 Session 对象"""
    global _session
    if _session is None:
        _session = requests.Session()
        # 使用与参考代码相同的 User-Agent
        _session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })
    return _session

def crawl_twitter_user(
    username: str
) -> Optional[Response]:
    """
    爬取指定Twitter用户的时间线数据
    
    Args:
        username: Twitter用户名（不含@符号）
        
    Returns:
        Response: requests响应对象，如果失败则返回None
    """
    # 构建RSSHub API URL（不包含key参数）
    url = f"{rsshub_ip_twitter}/twitter/user/{username}"
    print(url)
    # 使用 params 传递 key 参数（参考代码的方式）
    params = {"key": "my-secret-key"}
    
    session = _get_session()
    
    try:
        # 使用 Session 发送GET请求（参考代码使用 Session）
        response = session.get(url, params=params, timeout=30)
        
        # 检查响应状态
        if response.status_code != 200:
            logger.warning(
                f"爬取Twitter用户 {username} 失败，状态码: {response.status_code}，"
                f"响应内容: {response.text[:100]}"
            )
            return None
        
        # 检查响应内容是否包含错误信息（参考代码的验证）
        text = response.text
        if "Looks like something went wrong" in text:
            logger.warning(
                f"爬取Twitter用户 {username} 失败：RSSHUB服务器访问失效（出现Looks like something went wrong）"
            )
            return None
        
        # 验证RSS内容结构（参考代码的验证）
        if not (("<item" in text) or ("<rss" in text) or ("<?xml" in text) or ("<feed" in text)):
            logger.warning(
                f"爬取Twitter用户 {username} 失败：响应内容不是有效的RSS/XML格式"
            )
            return None
        
        return response
            
    except requests.exceptions.RequestException as e:
        logger.error(
            f"请求Twitter用户 {username} 时发生异常: {str(e)}"
        )
        return None

