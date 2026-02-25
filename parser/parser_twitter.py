"""
Twitter 解析器模块
解析 Twitter 官方 API 返回的数据并转换为 DataFrame
"""
import hashlib
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
import pandas as pd

from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('parser_twitter')

# 最大提取数量
MAX_ITEMS = 10


def _generate_id_from_link(link: str) -> int:
    """
    将link通过算法加密为数值ID

    Args:
        link: Twitter推文链接

    Returns:
        int: 加密后的数值ID
    """
    hash_object = hashlib.sha256(link.encode('utf-8'))
    hash_hex = hash_object.hexdigest()
    hash_int = int(hash_hex[:15], 16) % (10**15)
    return hash_int


def _format_pub_date(dt: datetime) -> str:
    """
    将 datetime 转换为 RFC1123 风格，例如:
    Wed, 04 Feb 2026 07:53:30 GMT
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%a, %d %b %Y %H:%M:%S GMT")


def parse_twitter_rss(api_data: Dict[str, Any]) -> Optional[pd.DataFrame]:
    """
    解析 Twitter 官方 API 数据并转换为 DataFrame

    Args:
        api_data: 由 crawler_twitter.crawl_twitter_user 返回的字典，
                  形如 {"username": str, "tweets": [...]}

    Returns:
        pd.DataFrame: 包含解析后数据的 DataFrame，如果解析失败则返回None
    """
    if not api_data:
        logger.error("API 数据为空，无法解析")
        return None

    username: str = api_data.get("username", "")
    tweets: List[Dict[str, Any]] = api_data.get("tweets") or []

    if not tweets:
        logger.warning("未找到任何推文数据")
        return pd.DataFrame()

    if not username:
        logger.warning("未找到用户名")
        return pd.DataFrame()

    author_name = username

    parsed_data: List[Dict[str, Any]] = []

    for idx, tweet in enumerate(tweets[:MAX_ITEMS], 1):
        try:
            text = tweet.get("text", "") or ""
            raw_id = tweet.get("id")
            created_at = tweet.get("created_at")

            if not raw_id or not username:
                logger.warning(f"第 {idx} 条推文缺少 id 或 username，跳过")
                continue

            # 帖子链接
            link = f"https://twitter.com/{username}/status/{raw_id}"

            # twitter_id：使用 link 加密生成
            tweet_id = _generate_id_from_link(link)

            # 处理时间格式 -> Wed, 04 Feb 2026 07:53:30 GMT
            pub_date_str = ""
            if isinstance(created_at, datetime):
                pub_date_str = _format_pub_date(created_at)
            elif isinstance(created_at, str) and created_at:
                try:
                    # 兼容 ISO8601 字符串
                    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                    pub_date_str = _format_pub_date(dt)
                except Exception as e:
                    logger.warning(f"第 {idx} 条推文时间解析失败: {created_at} ({e})")

            parsed_data.append(
                {
                    "id": tweet_id,
                    "title": text,         # title 使用 text
                    "description": text,   # description 使用 text
                    "link": link,          # 帖子链接
                    "pub_date": pub_date_str,
                    "author": author_name,
                }
            )

        except Exception as e:
            logger.warning(f"解析第 {idx} 条推文时发生错误: {str(e)}")
            continue

    if not parsed_data:
        logger.warning("解析后没有有效数据")
        return pd.DataFrame()

    df = pd.DataFrame(parsed_data)

    # 确保 id 列在第一列
    columns_order = ["id"] + [col for col in df.columns if col != "id"]
    df = df[columns_order]

    return df