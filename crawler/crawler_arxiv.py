"""
arXiv爬虫模块
通过arXiv API获取指定分类的最新论文数据
"""
import time
from typing import Optional
import requests
from requests import Response
import urllib.parse

from utils.logger import get_logger


# arXiv API基础URL
BASE_URL = "http://export.arxiv.org/api/query"

# 初始化日志记录器
logger = get_logger('crawler_arxiv')


def crawl_arxiv_category(
    category: str,
    max_results: int = 10,
    max_retries: int = 3,
    retry_delay: float = 2.5
) -> Optional[Response]:
    """
    爬取指定arXiv分类的最新论文数据
    
    Args:
        category: arXiv分类（如：cs.AI, cs.CL, cs.LG等）
        max_results: 最大返回结果数，默认为10
        max_retries: 最大重试次数，默认为3次
        retry_delay: 重试延迟时间（秒），默认为2.5秒
        
    Returns:
        Response: requests响应对象，如果失败则返回None
    """
    # 构建查询参数
    query_params = {
        "search_query": f"cat:{category}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    
    # 构建完整URL
    url = BASE_URL + "?" + urllib.parse.urlencode(query_params)
    
    # 设置请求头
    headers = {
        "User-Agent": "crawler_arxiv/1.0"
    }
    
    for attempt in range(1, max_retries + 1):
        try:
            # 发送GET请求
            response = requests.get(url, headers=headers, timeout=30)
            
            # 检查响应状态
            if response.status_code == 200:
                logger.info(f"爬取arXiv分类 {category} 成功，获得 {max_results} 条结果")
                return response
            else:
                logger.warning(
                    f"爬取arXiv分类 {category} 失败，状态码: {response.status_code}，"
                    f"响应内容: {response.text[:100]}"
                )
            # 如果不是最后一次尝试，等待后重试
            if attempt < max_retries:
                time.sleep(retry_delay)
                
        except requests.exceptions.RequestException as e:
            logger.error(
                f"第 {attempt} 次请求arXiv分类 {category} 时发生异常: {str(e)}"
            )
            
            # 如果不是最后一次尝试，等待后重试
            if attempt < max_retries:
                time.sleep(retry_delay)
    
    # 所有重试都失败
    logger.error(f"爬取arXiv分类 {category} 失败，已重试 {max_retries} 次")
    return None
