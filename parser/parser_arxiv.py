"""
arXiv Atom Feed解析器模块
解析arXiv API响应并转换为DataFrame
"""
import hashlib
from typing import Optional
import xml.etree.ElementTree as ET
import pandas as pd
from requests import Response
import html

from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('parser_arxiv')

# 最大提取数量
MAX_ITEMS = 10

# 定义命名空间
ARXIV_NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom"
}


def _generate_id_from_link(link: str) -> int:
    """
    将link通过算法加密为数值ID
    
    Args:
        link: arXiv论文链接
        
    Returns:
        int: 加密后的数值ID
    """
    # 使用SHA256哈希算法
    hash_object = hashlib.sha256(link.encode('utf-8'))
    hash_hex = hash_object.hexdigest()
    
    # 将16进制字符串转换为整数（取前15位避免溢出）
    hash_int = int(hash_hex[:15], 16) % (10 ** 15)
    
    return hash_int


def _get_text(node) -> str:
    """
    从XML节点提取文本内容
    
    Args:
        node: XML节点对象
        
    Returns:
        str: 提取的文本内容，如果节点为None则返回空字符串
    """
    if node is None:
        return ""
    text = node.text or ""
    return text.strip()


def parse_arxiv_atom(response: Response) -> Optional[pd.DataFrame]:
    """
    解析arXiv Atom Feed响应并转换为DataFrame
    
    Args:
        response: requests响应对象，包含Atom XML数据
        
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
        
        # 查找所有entry元素
        entries = root.findall("atom:entry", ARXIV_NAMESPACES)
        
        if not entries:
            logger.warning("未找到任何entry元素")
            return pd.DataFrame()
        
        # 限制提取数量，只取最前面的MAX_ITEMS条
        entries = entries[:MAX_ITEMS]
        
        # 存储解析后的数据
        parsed_data = []
        
        for idx, entry in enumerate(entries, 1):
            try:
                # 提取基础字段
                arxiv_id = _get_text(entry.find("atom:id", ARXIV_NAMESPACES))
                updated = _get_text(entry.find("atom:updated", ARXIV_NAMESPACES))
                published = _get_text(entry.find("atom:published", ARXIV_NAMESPACES))
                title = html.unescape(_get_text(entry.find("atom:title", ARXIV_NAMESPACES)))
                summary = html.unescape(_get_text(entry.find("atom:summary", ARXIV_NAMESPACES)))
                
                # 提取作者列表
                authors = []
                for author_elem in entry.findall("atom:author", ARXIV_NAMESPACES):
                    author_name = _get_text(author_elem.find("atom:name", ARXIV_NAMESPACES))
                    if author_name:
                        authors.append(author_name)
                author = "; ".join(authors) if authors else ""
                
                # 提取其他字段
                comment = _get_text(entry.find("arxiv:comment", ARXIV_NAMESPACES))
                journal_ref = _get_text(entry.find("arxiv:journal_ref", ARXIV_NAMESPACES))
                doi = _get_text(entry.find("arxiv:doi", ARXIV_NAMESPACES))
                
                # 构建DOI链接
                link_doi = f"https://doi.org/{doi}" if doi else ""
                
                # 查找PDF链接
                link_pdf = ""
                for link_elem in entry.findall("atom:link", ARXIV_NAMESPACES):
                    href = link_elem.attrib.get("href", "")
                    link_type = link_elem.attrib.get("type", "")
                    title_attr = link_elem.attrib.get("title", "")
                    if link_type == "application/pdf" or title_attr.lower() == "pdf":
                        link_pdf = href
                        break
                
                # 使用PDF链接或DOI链接作为主链接，如果都没有则使用arXiv ID链接
                if link_pdf:
                    link = link_pdf
                elif link_doi:
                    link = link_doi
                elif arxiv_id:
                    # 从arXiv ID中提取论文ID（格式：http://arxiv.org/abs/2301.12345v1）
                    # 提取出 2301.12345 部分
                    if "abs/" in arxiv_id:
                        paper_id_str = arxiv_id.split("abs/")[-1].split("v")[0]
                        link = f"https://arxiv.org/abs/{paper_id_str}"
                    else:
                        link = arxiv_id
                else:
                    link = ""
                
                # 生成ID（从link加密）
                paper_id = _generate_id_from_link(link) if link else 0
                
                # 添加到数据列表
                parsed_data.append({
                    'id': paper_id,
                    'title': title,
                    'description': summary,  
                    'link': link,
                    'pub_date': published,
                    'author': author,
                    'updated': updated,
                    'link_doi': link_doi,
                    'link_pdf': link_pdf,
                    'comment': comment,
                    'journal_ref': journal_ref,
                    'arxiv_id': arxiv_id,
                    'doi': doi
                })
                
            except Exception as e:
                logger.warning(f"解析第 {idx} 条entry时发生错误: {str(e)}")
                import traceback
                logger.debug(traceback.format_exc())
                continue
        
        if not parsed_data:
            logger.warning("解析后没有有效数据")
            return pd.DataFrame()
        
        # 创建DataFrame
        df = pd.DataFrame(parsed_data)
        
        # 确保id列在第一列
        columns_order = ['id'] + [col for col in df.columns if col != 'id']
        df = df[columns_order]
        
        logger.info(f"成功解析 {len(df)} 条arXiv论文数据")
        return df
        
    except ET.ParseError as e:
        logger.error(f"XML解析错误: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"解析过程中发生未知错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None
