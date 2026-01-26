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


def crawl_youtube_user(
    username: str,
    max_retries: int = 3,
    retry_delay: float = 1.0
) -> Optional[Response]:
    """
    爬取指定YouTube用户/频道的数据
    
    Args:
        username: YouTube用户名（不含@符号，函数会自动添加）
        max_retries: 最大重试次数，默认为3次
        retry_delay: 重试延迟时间（秒），默认为1.0秒
        
    Returns:
        Response: requests响应对象，如果失败则返回None
    """
    # 确保用户名以@开头
    if not username.startswith('@'):
        username = f'@{username}'
    
    # 构建RSSHub API URL
    url = f"{rsshub_ip_youtube}/youtube/user/{username}"
    
    logger.info(f"开始爬取YouTube用户: {username}")
    print(f"[crawler_youtube] 开始爬取YouTube用户: {username}")
    
    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"第 {attempt} 次尝试请求: {url}")
            print(f"[crawler_youtube] 第 {attempt} 次尝试请求")
            
            # 发送GET请求
            response = requests.get(url, timeout=30)
            
            # 检查响应状态
            if response.status_code == 200:
                logger.info(f"成功爬取YouTube用户 {username} 的数据，状态码: {response.status_code}")
                print(f"[crawler_youtube] 成功爬取YouTube用户 {username} 的数据")
                return response
            else:
                logger.warning(
                    f"爬取YouTube用户 {username} 失败，状态码: {response.status_code}，"
                    f"响应内容: {response.text[:100]}"
                )
                print(f"[crawler_youtube] 请求失败，状态码: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            logger.error(
                f"第 {attempt} 次请求YouTube用户 {username} 时发生异常: {str(e)}"
            )
            print(f"[crawler_youtube] 第 {attempt} 次请求发生异常: {str(e)}")
            
            # 如果不是最后一次尝试，等待后重试
            if attempt < max_retries:
                logger.info(f"等待 {retry_delay} 秒后重试...")
                print(f"[crawler_youtube] 等待 {retry_delay} 秒后重试...")
                time.sleep(retry_delay)
    
    # 所有重试都失败
    logger.error(f"爬取YouTube用户 {username} 失败，已重试 {max_retries} 次")
    print(f"[crawler_youtube] 爬取失败，已重试 {max_retries} 次")
    return None
