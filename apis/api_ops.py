"""
API操作模块
用于生成和存储当天与昨天的数据到Redis，以及查询MySQL数据
"""
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from utils.sql import get_twitter_db, get_youtube_db, get_arxiv_db
from utils.redis import redis_set, redis_get, redis_exists
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('api_ops')

# Redis键名
REDIS_KEY = 'home'


def format_date_for_query(date_str: str) -> str:
    """
    将日期字符串（如0126）转换为MySQL查询格式（如2024-01-26）
    
    Args:
        date_str: 日期字符串，格式为MMDD（如0126）
        
    Returns:
        str: MySQL查询格式的日期字符串
    """
    current_year = datetime.now().year
    month = date_str[:2]
    day = date_str[2:]
    return f"{current_year}-{month}-{day}"


def query_twitter_data_by_date(date_str: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    查询Twitter数据库指定日期的数据
    
    Args:
        date_str: 日期字符串，格式为YYYY-MM-DD
        limit: 限制返回条数，如果为None则不限制
        
    Returns:
        List[Dict]: 查询结果列表
    """
    db = get_twitter_db()
    if not db.connect():
        logger.error("Twitter数据库连接失败")
        return []
    
    try:
        # 查询base表和content表、score表，通过JOIN获取完整数据
        # 注意：pub_date是VARCHAR类型，使用LIKE匹配日期部分
        sql = """
        SELECT 
            b.id,
            b.link,
            b.pub_date,
            b.author,
            b.category,
            s.score,
            s.concern,
            c.title_cn,
            c.summary_cn
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        LEFT JOIN score s ON b.id = s.id
        WHERE b.pub_date LIKE %s
        ORDER BY b.pub_date DESC
        """
        
        if limit:
            sql += f" LIMIT {limit}"
        
        # 使用LIKE匹配日期（pub_date是VARCHAR类型）
        date_pattern = f"{date_str}%"
        results = db.execute_query(sql, (date_pattern,))
        
        if not results:
            return []
        
        # 转换为字典列表
        data_list = []
        for row in results:
            data_list.append({
                'id': row.get('id'),
                'link': row.get('link'),
                'pubdate': row.get('pub_date'),  # 注意：JSON中使用pubdate
                'author': row.get('author'),
                'category': row.get('category'),
                'score': float(row['score']) if row.get('score') is not None else None,
                'concern': row.get('concern'),
                'title_cn': row.get('title_cn'),
                'summary_cn': row.get('summary_cn')
            })
        
        return data_list
    except Exception as e:
        logger.error(f"查询Twitter数据失败: {str(e)}")
        return []
    finally:
        db.close()


def query_youtube_data_by_date(date_str: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    查询YouTube数据库指定日期的数据
    
    Args:
        date_str: 日期字符串，格式为YYYY-MM-DD
        limit: 限制返回条数，如果为None则不限制
        
    Returns:
        List[Dict]: 查询结果列表
    """
    db = get_youtube_db()
    if not db.connect():
        logger.error("YouTube数据库连接失败")
        return []
    
    try:
        # 查询base表和content表，通过JOIN获取完整数据
        # 注意：pub_date是VARCHAR类型，使用LIKE匹配日期部分
        sql = """
        SELECT 
            b.id,
            b.link,
            b.pub_date,
            b.author,
            c.title_cn,
            c.description_cn,
            c.summary
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        WHERE b.pub_date LIKE %s
        ORDER BY b.pub_date DESC
        """
        
        if limit:
            sql += f" LIMIT {limit}"
        
        # 使用LIKE匹配日期（pub_date是VARCHAR类型）
        date_pattern = f"{date_str}%"
        results = db.execute_query(sql, (date_pattern,))
        
        if not results:
            return []
        
        # 转换为字典列表
        data_list = []
        for row in results:
            data_list.append({
                'id': row.get('id'),
                'link': row.get('link'),
                'pub_date': row.get('pub_date'),
                'author': row.get('author'),
                'title_cn': row.get('title_cn'),
                'description_cn': row.get('description_cn'),
                'summary': row.get('summary')
            })
        
        return data_list
    except Exception as e:
        logger.error(f"查询YouTube数据失败: {str(e)}")
        return []
    finally:
        db.close()


def query_arxiv_data_by_date(date_str: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    查询arXiv数据库指定日期的数据
    
    Args:
        date_str: 日期字符串，格式为YYYY-MM-DD
        limit: 限制返回条数，如果为None则不限制
        
    Returns:
        List[Dict]: 查询结果列表
    """
    db = get_arxiv_db()
    if not db.connect():
        logger.error("arXiv数据库连接失败")
        return []
    
    try:
        # 查询base表和content表，通过JOIN获取完整数据
        # 注意：pub_date是VARCHAR类型，使用LIKE匹配日期部分
        sql = """
        SELECT 
            b.id,
            b.link,
            b.pub_date,
            b.author,
            b.link_pdf,
            b.category,
            c.title_cn,
            c.description_cn
        FROM arxiv.base b
        LEFT JOIN arxiv.content c ON b.id = c.id
        WHERE b.pub_date LIKE %s
        ORDER BY b.pub_date DESC
        """
        
        if limit:
            sql += f" LIMIT {limit}"
        
        # 使用LIKE匹配日期（pub_date是VARCHAR类型）
        date_pattern = f"{date_str}%"
        results = db.execute_query(sql, (date_pattern,))
        
        if not results:
            return []
        
        # 转换为字典列表
        data_list = []
        for row in results:
            data_list.append({
                'id': row.get('id'),
                'link': row.get('link'),
                'pubdate': row.get('pub_date'),  # 注意：JSON中使用pubdate
                'author': row.get('author'),
                'link_pdf': row.get('link_pdf'),
                'category': row.get('category'),
                'title_cn': row.get('title_cn'),
                'description_cn': row.get('description_cn')
            })
        
        return data_list
    except Exception as e:
        logger.error(f"查询arXiv数据失败: {str(e)}")
        return []
    finally:
        db.close()


def get_latest_twitter_data(limit: int = 5) -> List[Dict[str, Any]]:
    """
    获取Twitter数据库最新的数据
    
    Args:
        limit: 返回条数，默认为5
        
    Returns:
        List[Dict]: 查询结果列表
    """
    db = get_twitter_db()
    if not db.connect():
        logger.error("Twitter数据库连接失败")
        return []
    
    try:
        sql = """
        SELECT 
            b.id,
            b.link,
            b.pub_date,
            b.author,
            b.category,
            s.score,
            s.concern,
            c.title_cn,
            c.summary_cn
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        LEFT JOIN score s ON b.id = s.id
        ORDER BY b.pub_date DESC
        LIMIT %s
        """
        
        results = db.execute_query(sql, (limit,))
        
        if not results:
            return []
        
        data_list = []
        for row in results:
            data_list.append({
                'id': row.get('id'),
                'link': row.get('link'),
                'pubdate': row.get('pub_date'),  # 注意：JSON中使用pubdate
                'author': row.get('author'),
                'category': row.get('category'),
                'score': float(row['score']) if row.get('score') is not None else None,
                'concern': row.get('concern'),
                'title_cn': row.get('title_cn'),
                'summary_cn': row.get('summary_cn')
            })
        
        return data_list
    except Exception as e:
        logger.error(f"查询Twitter最新数据失败: {str(e)}")
        return []
    finally:
        db.close()


def get_latest_youtube_data(limit: int = 5) -> List[Dict[str, Any]]:
    """
    获取YouTube数据库最新的数据
    
    Args:
        limit: 返回条数，默认为5
        
    Returns:
        List[Dict]: 查询结果列表
    """
    db = get_youtube_db()
    if not db.connect():
        logger.error("YouTube数据库连接失败")
        return []
    
    try:
        sql = """
        SELECT 
            b.id,
            b.link,
            b.pub_date,
            b.author,
            c.title_cn,
            c.description_cn,
            c.summary
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        ORDER BY b.pub_date DESC
        LIMIT %s
        """
        
        results = db.execute_query(sql, (limit,))
        
        if not results:
            return []
        
        data_list = []
        for row in results:
            data_list.append({
                'id': row.get('id'),
                'link': row.get('link'),
                'pub_date': row.get('pub_date'),
                'author': row.get('author'),
                'title_cn': row.get('title_cn'),
                'description_cn': row.get('description_cn'),
                'summary': row.get('summary')
            })
        
        return data_list
    except Exception as e:
        logger.error(f"查询YouTube最新数据失败: {str(e)}")
        return []
    finally:
        db.close()


def get_latest_arxiv_data(limit: int = 5) -> List[Dict[str, Any]]:
    """
    获取arXiv数据库最新的数据
    
    Args:
        limit: 返回条数，默认为5
        
    Returns:
        List[Dict]: 查询结果列表
    """
    db = get_arxiv_db()
    if not db.connect():
        logger.error("arXiv数据库连接失败")
        return []
    
    try:
        sql = """
        SELECT 
            b.id,
            b.link,
            b.pub_date,
            b.author,
            b.link_pdf,
            b.category,
            c.title_cn,
            c.description_cn
        FROM arxiv.base b
        LEFT JOIN arxiv.content c ON b.id = c.id
        ORDER BY b.pub_date DESC
        LIMIT %s
        """
        
        results = db.execute_query(sql, (limit,))
        
        if not results:
            return []
        
        data_list = []
        for row in results:
            data_list.append({
                'id': row.get('id'),
                'link': row.get('link'),
                'pubdate': row.get('pub_date'),  # 注意：JSON中使用pubdate
                'author': row.get('author'),
                'link_pdf': row.get('link_pdf'),
                'category': row.get('category'),
                'title_cn': row.get('title_cn'),
                'description_cn': row.get('description_cn')
            })
        
        return data_list
    except Exception as e:
        logger.error(f"查询arXiv最新数据失败: {str(e)}")
        return []
    finally:
        db.close()


def generate_home_data() -> Dict[str, Any]:
    """
    生成home数据（当天与昨天的数据）
    如果某个库没有数据，则取该库最近的5条
    
    Returns:
        Dict: 包含twitter、youtube、arxiv数据的字典
    """
    today = datetime.now()
    yesterday = today - timedelta(days=1)
    
    today_str = today.strftime('%Y-%m-%d')
    yesterday_str = yesterday.strftime('%Y-%m-%d')
    
    logger.info(f"生成home数据，查询日期: {today_str} 和 {yesterday_str}")
    
    # 查询Twitter数据
    twitter_today = query_twitter_data_by_date(today_str)
    twitter_yesterday = query_twitter_data_by_date(yesterday_str)
    twitter_data = twitter_today + twitter_yesterday
    
    if not twitter_data:
        logger.info("Twitter当日和昨日无数据，获取最新5条")
        twitter_data = get_latest_twitter_data(5)
    
    # 查询YouTube数据
    youtube_today = query_youtube_data_by_date(today_str)
    youtube_yesterday = query_youtube_data_by_date(yesterday_str)
    youtube_data = youtube_today + youtube_yesterday
    
    if not youtube_data:
        logger.info("YouTube当日和昨日无数据，获取最新5条")
        youtube_data = get_latest_youtube_data(5)
    
    # 查询arXiv数据
    arxiv_today = query_arxiv_data_by_date(today_str)
    arxiv_yesterday = query_arxiv_data_by_date(yesterday_str)
    arxiv_data = arxiv_today + arxiv_yesterday
    
    if not arxiv_data:
        logger.info("arXiv当日和昨日无数据，获取最新5条")
        arxiv_data = get_latest_arxiv_data(5)
    
    result = {
        "code": 200,
        "msg": "success",
        "data": {
            "twitter": twitter_data,
            "youtube": youtube_data,
            "arxiv": arxiv_data
        }
    }
    
    logger.info(f"生成home数据完成 - Twitter: {len(twitter_data)}条, YouTube: {len(youtube_data)}条, arXiv: {len(arxiv_data)}条")
    
    return result


def update_redis_home() -> bool:
    """
    更新Redis中的home数据
    
    Returns:
        bool: 更新是否成功
    """
    try:
        # 生成数据
        data = generate_home_data()
        
        # 存储到Redis（自动覆盖）
        success = redis_set(REDIS_KEY, data, json_encode=True)
        
        if success:
            logger.info("Redis home数据更新成功")
        else:
            logger.error("Redis home数据更新失败")
        
        return success
        
    except Exception as e:
        logger.error(f"更新Redis home数据失败: {str(e)}")
        return False


def get_home_data() -> Dict[str, Any]:
    """
    获取home数据（优先从Redis获取，如果Redis查询不到则从数据库查询）
    
    Returns:
        Dict: 包含twitter、youtube、arxiv数据的字典
    """
    # 先尝试从Redis获取
    data = redis_get(REDIS_KEY, json_decode=True)
    
    if data:
        logger.info("从Redis获取home数据成功")
        return data
    else:
        # Redis查询不到，从数据库查询（今日+昨日）
        logger.info("Redis中无home数据，从数据库查询（今日+昨日）")
        return generate_home_data()
