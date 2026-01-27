"""
YouTube爬虫模块
通过RSSHub获取YouTube用户/频道的数据
"""
import time
from typing import Optional
import requests
from requests import Response

from config.settings import rsshub_ip_youtube
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('crawler_youtube')

# 反爬浏览器头
BROWSER_HEADERS = {
    'Upgrade-Insecure-Requests': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36',
    'sec-ch-ua': '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"'
}

def crawl_youtube_user(
    username: str,
    max_retries: int = 3,
    retry_delay: float = 2.5
) -> Optional[Response]:
    """
    爬取指定YouTube用户/频道的数据
    
    Args:
        username: YouTube用户名（不含@符号，函数会自动添加）
        max_retries: 最大重试次数，默认为3次
        retry_delay: 重试延迟时间（秒），默认为2.0秒
        
    Returns:
        Response: requests响应对象，如果失败则返回None
    """
    # 确保用户名以@开头
    if not username.startswith('@'):
        username = f'@{username}'
    
    # 构建RSSHub API URL
    url = f"{rsshub_ip_youtube}/youtube/user/{username}"
    
    for attempt in range(1, max_retries + 1):
        try:
            # 发送GET请求（带浏览器头）
            response = requests.get(url, headers=BROWSER_HEADERS, timeout=30)
            
            # 检查响应状态
            if response.status_code == 200:
                return response
            else:
                logger.warning(
                    f"爬取YouTube用户 {username} 失败，状态码: {response.status_code}，"
                    f"响应内容: {response.text[:100]}"
                )
            # 如果不是最后一次尝试，等待后重试
            if attempt < max_retries:
                time.sleep(retry_delay)
                
        except requests.exceptions.RequestException as e:
            logger.error(
                f"第 {attempt} 次请求YouTube用户 {username} 时发生异常: {str(e)}"
            )
            
            # 如果不是最后一次尝试，等待后重试
            if attempt < max_retries:
                time.sleep(retry_delay)
    
    # 所有重试都失败
    logger.error(f"爬取YouTube用户 {username} 失败，已重试 {max_retries} 次")
    return None
