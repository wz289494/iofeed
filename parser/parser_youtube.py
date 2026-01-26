"""
YouTube RSS解析器模块
解析YouTube RSS响应并转换为DataFrame
"""
import hashlib
from typing import Optional
from datetime import datetime
import xml.etree.ElementTree as ET
import pandas as pd
from requests import Response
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


def parse_youtube_rss(response: Response) -> Optional[pd.DataFrame]:
    """
    解析YouTube RSS响应并转换为DataFrame
    
    Args:
        response: requests响应对象，包含RSS XML数据
        
    Returns:
        pd.DataFrame: 包含解析后数据的DataFrame，如果解析失败则返回None
    """
    if response is None:
        logger.error("响应对象为None，无法解析")
        return None
    
    if response.status_code != 200:
        logger.error(f"响应状态码不是200: {response.status_code}")
        return None
    
    try:
        # 解析XML
        root = ET.fromstring(response.text)
        
        # 查找所有item元素
        items = root.findall('.//item')
        
        if not items:
            logger.warning("未找到任何item元素")
            return pd.DataFrame()
        
        total_items = len(items)
        
        # 限制提取数量，只取最前面的MAX_ITEMS条
        items = items[:MAX_ITEMS]
        
        # 存储解析后的数据
        parsed_data = []
        
        for idx, item in enumerate(items, 1):
            try:
                # 提取各个字段
                title_elem = item.find('title')
                title = html.unescape(title_elem.text) if title_elem is not None and title_elem.text else ''
                
                description_elem = item.find('description')
                description_raw = description_elem.text if description_elem is not None and description_elem.text else ''
                # 清理description中的HTML标签
                description = _clean_description(description_raw)
                
                link_elem = item.find('link')
                link = link_elem.text if link_elem is not None and link_elem.text else ''
                
                pub_date_elem = item.find('pubDate')
                pub_date = pub_date_elem.text if pub_date_elem is not None and pub_date_elem.text else ''
                
                author_elem = item.find('author')
                author = author_elem.text if author_elem is not None and author_elem.text else ''
                
                # 生成ID（从link加密）
                video_id = _generate_id_from_link(link) if link else 0
                
                # 添加到数据列表
                parsed_data.append({
                    'id': video_id,
                    'title': title,
                    'description': description,
                    'link': link,
                    'pub_date': pub_date,
                    'author': author
                })
                
            except Exception as e:
                logger.warning(f"解析第 {idx} 条item时发生错误: {str(e)}")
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
        
    except ET.ParseError as e:
        logger.error(f"XML解析错误: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"解析过程中发生未知错误: {str(e)}")
        return None
