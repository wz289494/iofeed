"""
YouTube解析器模块
解析YouTube Data API返回的数据并转换为DataFrame
"""
import hashlib
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
import pandas as pd
import html
import re

from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('parser_youtube')

# 最大提取数量
MAX_ITEMS = 10


def _generate_id_from_link(link: str) -> int:
    """
    将link通过算法加密为数值ID
    
    Args:
        link: YouTube视频链接
        
    Returns:
        int: 加密后的数值ID
    """
    # 使用SHA256哈希算法
    hash_object = hashlib.sha256(link.encode('utf-8'))
    hash_hex = hash_object.hexdigest()
    
    # 将16进制字符串转换为整数（取前16位避免溢出）
    # 使用int(hash_hex[:16], 16)可能太大，改用取模
    hash_int = int(hash_hex[:15], 16) % (10 ** 15)  # 确保不超过15位数字
    
    return hash_int


def _clean_description(description: str) -> str:
    """
    清理description中的HTML标签，提取纯文本内容
    
    Args:
        description: 包含HTML的description字符串
        
    Returns:
        str: 清理后的纯文本内容
    """
    if not description:
        return ''
    
    # 移除iframe标签及其内容
    description = re.sub(r'<iframe[^>]*>.*?</iframe>', '', description, flags=re.DOTALL | re.IGNORECASE)
    
    # 移除其他HTML标签
    description = re.sub(r'<[^>]+>', '', description)
    
    # 解码HTML实体
    description = html.unescape(description)
    
    # 清理多余的空白字符
    description = re.sub(r'\s+', ' ', description).strip()
    
    return description


def _format_pub_date(iso_date: str) -> str:
    """
    将ISO8601格式的日期时间转换为RFC1123格式
    
    Args:
        iso_date: ISO8601格式的日期时间字符串，例如: "2026-01-27T13:00:27Z"
        
    Returns:
        str: RFC1123格式的日期时间字符串，例如: "Tue, 27 Jan 2026 13:00:27 GMT"
    """
    try:
        # 处理ISO8601格式
        if iso_date.endswith('Z'):
            iso_date = iso_date[:-1] + '+00:00'
        
        # 解析ISO8601格式
        dt = datetime.fromisoformat(iso_date.replace('Z', '+00:00'))
        
        # 确保有时区信息
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        
        # 转换为RFC1123格式
        return dt.strftime("%a, %d %b %Y %H:%M:%S GMT")
        
    except Exception as e:
        logger.warning(f"日期格式转换失败: {iso_date}, 错误: {str(e)}")
        return iso_date  # 如果转换失败，返回原始值


def parse_youtube_rss(api_data: Dict[str, Any]) -> Optional[pd.DataFrame]:
    """
    解析YouTube Data API返回的数据并转换为DataFrame
    
    Args:
        api_data: 由 crawler_youtube.crawl_youtube_user 返回的字典，
                  形如 {"channel_title": str, "videos": [...]}
        
    Returns:
        pd.DataFrame: 包含解析后数据的DataFrame，如果解析失败则返回None
    """
    if not api_data:
        logger.error("API 数据为空，无法解析")
        return None
    
    channel_title: str = api_data.get("channel_title", "")
    videos: List[Dict[str, Any]] = api_data.get("videos", [])
    
    if not videos:
        logger.warning("未找到任何视频数据")
        return pd.DataFrame()
    
    if not channel_title:
        logger.warning("未找到频道标题")
        return pd.DataFrame()
    
    # 限制提取数量
    videos = videos[:MAX_ITEMS]
    
    # 存储解析后的数据
    parsed_data = []
    
    for idx, video in enumerate(videos, 1):
        try:
            video_id = video.get("video_id", "")
            title = video.get("title", "")
            description_raw = video.get("description", "")
            published_at = video.get("published_at", "")
            
            if not video_id or not title:
                logger.warning(f"第 {idx} 条视频缺少 video_id 或 title，跳过")
                continue
            
            # 构建视频链接
            link = f"https://www.youtube.com/watch?v={video_id}"
            
            # 生成ID（从link加密）
            video_id_num = _generate_id_from_link(link)
            
            # 清理description中的HTML标签
            description = _clean_description(description_raw)
            
            # 转换日期格式
            pub_date = _format_pub_date(published_at) if published_at else ""
            
            # 添加到数据列表
            parsed_data.append({
                'id': video_id_num,
                'title': title,
                'description': description,
                'link': link,
                'pub_date': pub_date,
                'author': channel_title
            })
            
        except Exception as e:
            logger.warning(f"解析第 {idx} 条视频时发生错误: {str(e)}")
            continue
    
    if not parsed_data:
        logger.warning("解析后没有有效数据")
        return pd.DataFrame()
    
    # 创建DataFrame
    df = pd.DataFrame(parsed_data)
    
    # 确保id列在第一列
    columns_order = ['id'] + [col for col in df.columns if col != 'id']
    df = df[columns_order]
    
    return df
