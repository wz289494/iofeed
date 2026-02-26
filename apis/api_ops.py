"""
API操作模块
用于生成和存储当天与昨天的数据到Redis，以及查询MySQL数据
"""
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import re

from utils.sql import get_twitter_db, get_youtube_db, get_arxiv_db
from utils.redis import redis_set, redis_get, redis_exists
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('api_ops')

# Redis键名
REDIS_KEY = 'home'
REDIS_SUMMARY_KEY = 'home_summaries'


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


def parse_twitter_youtube_date(date_str: str) -> Optional[datetime]:
    """
    解析Twitter/YouTube的日期格式：Tue, 18 Nov 2025 22:29:42 GMT
    
    Args:
        date_str: 日期字符串
        
    Returns:
        datetime对象，解析失败返回None
    """
    if not date_str:
        return None
    try:
        # 格式：Tue, 18 Nov 2025 22:29:42 GMT
        # 使用strptime解析
        return datetime.strptime(date_str, '%a, %d %b %Y %H:%M:%S %Z')
    except (ValueError, TypeError) as e:
        logger.warning(f"解析Twitter/YouTube日期失败: {date_str}, 错误: {str(e)}")
        return None


def parse_arxiv_date(date_str: str) -> Optional[datetime]:
    """
    解析arXiv的日期格式：2026-01-27T17:35:05Z
    
    Args:
        date_str: 日期字符串
        
    Returns:
        datetime对象，解析失败返回None
    """
    if not date_str:
        return None
    try:
        # 格式：2026-01-27T17:35:05Z 或 2026-01-27T17:35:05+00:00
        # 移除时区信息，统一处理
        date_clean = date_str.replace('Z', '+00:00')
        if '+' in date_clean or date_clean.count('-') == 3:
            # 有时区信息
            return datetime.fromisoformat(date_clean.replace('Z', '+00:00'))
        else:
            # 无时区信息，假设是UTC
            return datetime.strptime(date_str, '%Y-%m-%dT%H:%M:%SZ')
    except (ValueError, TypeError) as e:
        logger.warning(f"解析arXiv日期失败: {date_str}, 错误: {str(e)}")
        return None


def extract_date_from_datetime(dt: datetime) -> str:
    """
    从datetime对象提取日期字符串（YYYY-MM-DD）
    
    Args:
        dt: datetime对象
        
    Returns:
        str: 日期字符串，格式为YYYY-MM-DD
    """
    return dt.strftime('%Y-%m-%d')


def query_twitter_data_by_date(date_str: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    查询Twitter数据库指定日期的数据（严格按日期匹配）
    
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
        # 查询所有数据，然后在Python中按日期严格过滤
        sql = """
        SELECT 
            b.id,
            b.link,
            b.pub_date,
            b.author,
            b.category,
            s.score,
            s.source_reliability,
            s.information_completeness,
            s.information_quality,
            s.concern,
            c.title_cn,
            c.summary_cn
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        LEFT JOIN score s ON b.id = s.id
        ORDER BY b.pub_date DESC
        """
        
        results = db.execute_query(sql)
        
        if not results:
            return []
        
        # 解析目标日期
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # 转换为字典列表，并严格按日期过滤
        data_list = []
        for row in results:
            pub_date_str = row.get('pub_date')
            if not pub_date_str:
                continue
            
            # 解析Twitter日期格式：Tue, 18 Nov 2025 22:29:42 GMT
            pub_dt = parse_twitter_youtube_date(pub_date_str)
            if pub_dt is None:
                continue
            
            # 严格匹配日期（忽略时间部分）
            if pub_dt.date() == target_date:
                data_list.append({
                    'id': row.get('id'),
                    'link': row.get('link'),
                    'pubdate': pub_date_str,  # 注意：JSON中使用pubdate
                    'author': row.get('author'),
                    'category': row.get('category'),
                    'score': float(row['score']) if row.get('score') is not None else None,
                    'source_reliability': int(row['source_reliability']) if row.get('source_reliability') is not None else None,
                    'information_completeness': int(row['information_completeness']) if row.get('information_completeness') is not None else None,
                    'information_quality': int(row['information_quality']) if row.get('information_quality') is not None else None,
                    'concern': row.get('concern'),
                    'title_cn': row.get('title_cn'),
                    'summary_cn': row.get('summary_cn')
                })
                
                # 如果设置了limit，达到数量后停止
                if limit and len(data_list) >= limit:
                    break
        
        return data_list
    except Exception as e:
        logger.error(f"查询Twitter数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    finally:
        db.close()


def query_youtube_data_by_date(date_str: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    查询YouTube数据库指定日期的数据（严格按日期匹配）
    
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
        # 查询所有数据，然后在Python中按日期严格过滤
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
        """
        
        results = db.execute_query(sql)
        
        if not results:
            return []
        
        # 解析目标日期
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # 转换为字典列表，并严格按日期过滤
        data_list = []
        for row in results:
            pub_date_str = row.get('pub_date')
            if not pub_date_str:
                continue
            
            # 解析YouTube日期格式：Tue, 18 Nov 2025 22:29:42 GMT
            pub_dt = parse_twitter_youtube_date(pub_date_str)
            if pub_dt is None:
                continue
            
            # 严格匹配日期（忽略时间部分）
            if pub_dt.date() == target_date:
                data_list.append({
                    'id': row.get('id'),
                    'link': row.get('link'),
                    'pub_date': pub_date_str,
                    'author': row.get('author'),
                    'title_cn': row.get('title_cn'),
                    'description_cn': row.get('description_cn'),
                    'summary': row.get('summary')
                })
                
                # 如果设置了limit，达到数量后停止
                if limit and len(data_list) >= limit:
                    break
        
        return data_list
    except Exception as e:
        logger.error(f"查询YouTube数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    finally:
        db.close()


def query_arxiv_data_by_date(date_str: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    查询arXiv数据库指定日期的数据（严格按日期匹配）
    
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
        # 查询所有数据，然后在Python中按日期严格过滤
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
        """
        
        results = db.execute_query(sql)
        
        if not results:
            return []
        
        # 解析目标日期
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        # 转换为字典列表，并严格按日期过滤
        data_list = []
        for row in results:
            pub_date_str = row.get('pub_date')
            if not pub_date_str:
                continue
            
            # 解析arXiv日期格式：2026-01-27T17:35:05Z
            pub_dt = parse_arxiv_date(pub_date_str)
            if pub_dt is None:
                continue
            
            # 严格匹配日期（忽略时间部分）
            if pub_dt.date() == target_date:
                data_list.append({
                    'id': row.get('id'),
                    'link': row.get('link'),
                    'pubdate': pub_date_str,  # 注意：JSON中使用pubdate
                    'author': row.get('author'),
                    'link_pdf': row.get('link_pdf'),
                    'category': row.get('category'),
                    'title_cn': row.get('title_cn'),
                    'description_cn': row.get('description_cn')
                })
                
                # 如果设置了limit，达到数量后停止
                if limit and len(data_list) >= limit:
                    break
        
        return data_list
    except Exception as e:
        logger.error(f"查询arXiv数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    finally:
        db.close()


def get_latest_twitter_data(limit: int = 5) -> List[Dict[str, Any]]:
    """
    获取Twitter数据库距离当天最近的数据（按日期距离排序）
    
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
            s.source_reliability,
            s.information_completeness,
            s.information_quality,
            s.concern,
            c.title_cn,
            c.summary_cn
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        LEFT JOIN score s ON b.id = s.id
        """
        
        results = db.execute_query(sql)
        
        if not results:
            return []
        
        today = datetime.now().date()
        
        # 解析日期并计算日期差
        data_with_date_diff = []
        for row in results:
            pub_date_str = row.get('pub_date')
            if not pub_date_str:
                continue
            
            pub_dt = parse_twitter_youtube_date(pub_date_str)
            if pub_dt is None:
                continue
            
            # 计算日期差（绝对值）
            date_diff = abs((pub_dt.date() - today).days)
            
            data_with_date_diff.append({
                'date_diff': date_diff,
                'pub_dt': pub_dt,
                'data': {
                    'id': row.get('id'),
                    'link': row.get('link'),
                    'pubdate': pub_date_str,  # 注意：JSON中使用pubdate
                    'author': row.get('author'),
                    'category': row.get('category'),
                    'score': float(row['score']) if row.get('score') is not None else None,
                    'source_reliability': int(row['source_reliability']) if row.get('source_reliability') is not None else None,
                    'information_completeness': int(row['information_completeness']) if row.get('information_completeness') is not None else None,
                    'information_quality': int(row['information_quality']) if row.get('information_quality') is not None else None,
                    'concern': row.get('concern'),
                    'title_cn': row.get('title_cn'),
                    'summary_cn': row.get('summary_cn')
                }
            })
        
        # 按日期差排序（距离今天最近的在前）
        data_with_date_diff.sort(key=lambda x: (x['date_diff'], x['pub_dt']))
        
        # 返回前limit条
        return [item['data'] for item in data_with_date_diff[:limit]]
        
    except Exception as e:
        logger.error(f"查询Twitter最新数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    finally:
        db.close()


def get_latest_youtube_data(limit: int = 5) -> List[Dict[str, Any]]:
    """
    获取YouTube数据库距离当天最近的数据（按日期距离排序）
    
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
        """
        
        results = db.execute_query(sql)
        
        if not results:
            return []
        
        today = datetime.now().date()
        
        # 解析日期并计算日期差
        data_with_date_diff = []
        for row in results:
            pub_date_str = row.get('pub_date')
            if not pub_date_str:
                continue
            
            pub_dt = parse_twitter_youtube_date(pub_date_str)
            if pub_dt is None:
                continue
            
            # 计算日期差（绝对值）
            date_diff = abs((pub_dt.date() - today).days)
            
            data_with_date_diff.append({
                'date_diff': date_diff,
                'pub_dt': pub_dt,
                'data': {
                    'id': row.get('id'),
                    'link': row.get('link'),
                    'pub_date': pub_date_str,
                    'author': row.get('author'),
                    'title_cn': row.get('title_cn'),
                    'description_cn': row.get('description_cn'),
                    'summary': row.get('summary')
                }
            })
        
        # 按日期差排序（距离今天最近的在前）
        data_with_date_diff.sort(key=lambda x: (x['date_diff'], x['pub_dt']))
        
        # 返回前limit条
        return [item['data'] for item in data_with_date_diff[:limit]]
        
    except Exception as e:
        logger.error(f"查询YouTube最新数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    finally:
        db.close()


def get_latest_arxiv_data(limit: int = 5) -> List[Dict[str, Any]]:
    """
    获取arXiv数据库距离当天最近的数据（按日期距离排序）
    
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
        """
        
        results = db.execute_query(sql)
        
        if not results:
            return []
        
        today = datetime.now().date()
        
        # 解析日期并计算日期差
        data_with_date_diff = []
        for row in results:
            pub_date_str = row.get('pub_date')
            if not pub_date_str:
                continue
            
            pub_dt = parse_arxiv_date(pub_date_str)
            if pub_dt is None:
                continue
            
            # 计算日期差（绝对值）
            date_diff = abs((pub_dt.date() - today).days)
            
            data_with_date_diff.append({
                'date_diff': date_diff,
                'pub_dt': pub_dt,
                'data': {
                    'id': row.get('id'),
                    'link': row.get('link'),
                    'pubdate': pub_date_str,  # 注意：JSON中使用pubdate
                    'author': row.get('author'),
                    'link_pdf': row.get('link_pdf'),
                    'category': row.get('category'),
                    'title_cn': row.get('title_cn'),
                    'description_cn': row.get('description_cn')
                }
            })
        
        # 按日期差排序（距离今天最近的在前）
        data_with_date_diff.sort(key=lambda x: (x['date_diff'], x['pub_dt']))
        
        # 返回前limit条
        return [item['data'] for item in data_with_date_diff[:limit]]
        
    except Exception as e:
        logger.error(f"查询arXiv最新数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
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
    更新Redis中的home数据，同时更新首页总结数据
    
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
        
        # 同时更新首页总结数据
        try:
            from summary.summary import generate_home_summaries
            
            summaries = generate_home_summaries()
            redis_set(REDIS_SUMMARY_KEY, summaries, json_encode=True)
            logger.info("Redis 首页总结数据更新成功")
        except Exception as e:
            logger.warning(f"更新Redis首页总结数据时发生错误（不影响主流程）: {str(e)}")
        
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


def query_twitter_summary_by_date(date_str: str) -> Optional[str]:
    """
    查询Twitter数据库指定日期的summary数据
    
    Args:
        date_str: 日期字符串，格式为YYYY-MM-DD
        
    Returns:
        Optional[str]: summary文本，如果不存在则返回None
    """
    db = get_twitter_db()
    if not db.connect():
        logger.error("Twitter数据库连接失败")
        return None
    
    try:
        sql = "SELECT summary FROM summary WHERE summary_date = %s"
        results = db.execute_query(sql, (date_str,))
        
        if results and len(results) > 0:
            return results[0].get('summary')
        return None
    except Exception as e:
        logger.error(f"查询Twitter summary失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None
    finally:
        db.close()


def query_youtube_summary_by_date(date_str: str) -> Optional[str]:
    """
    查询YouTube数据库指定日期的summary数据
    
    Args:
        date_str: 日期字符串，格式为YYYY-MM-DD
        
    Returns:
        Optional[str]: summary文本，如果不存在则返回None
    """
    db = get_youtube_db()
    if not db.connect():
        logger.error("YouTube数据库连接失败")
        return None
    
    try:
        sql = "SELECT summary FROM summary WHERE summary_date = %s"
        results = db.execute_query(sql, (date_str,))
        
        if results and len(results) > 0:
            return results[0].get('summary')
        return None
    except Exception as e:
        logger.error(f"查询YouTube summary失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None
    finally:
        db.close()


def query_arxiv_summary_by_date(date_str: str) -> Optional[str]:
    """
    查询arXiv数据库指定日期的summary数据
    
    Args:
        date_str: 日期字符串，格式为YYYY-MM-DD
        
    Returns:
        Optional[str]: summary文本，如果不存在则返回None
    """
    db = get_arxiv_db()
    if not db.connect():
        logger.error("arXiv数据库连接失败")
        return None
    
    try:
        sql = "SELECT summary FROM summary WHERE summary_date = %s"
        results = db.execute_query(sql, (date_str,))
        
        if results and len(results) > 0:
            return results[0].get('summary')
        return None
    except Exception as e:
        logger.error(f"查询arXiv summary失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return None
    finally:
        db.close()


def get_home_summaries() -> Dict[str, Optional[str]]:
    """
    获取首页总结数据（优先从Redis获取，如果Redis查询不到则生成）
    
    Returns:
        Dict: 包含 twitter、youtube、arxiv 总结的字典
    """
    # 先尝试从Redis获取
    summaries = redis_get(REDIS_SUMMARY_KEY, json_decode=True)
    
    if summaries:
        logger.info("从Redis获取首页总结数据成功")
        return summaries
    else:
        # Redis查询不到，生成新的总结
        logger.info("Redis中无首页总结数据，生成新的总结")
        from summary.summary import generate_home_summaries
        
        summaries = generate_home_summaries()
        # 尝试保存到Redis（即使失败也返回数据）
        try:
            redis_set(REDIS_SUMMARY_KEY, summaries, json_encode=True)
        except Exception:
            pass
        return summaries