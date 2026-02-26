"""
Twitter爬虫模块
通过官方 API (Tweepy) 获取Twitter用户的时间线数据
"""
from typing import Optional, Dict, Any, List

import tweepy

from config.settings import twitter_bearer_token
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('crawler_twitter')


def crawl_twitter_user(
    user_id: str,
    username: str,
    max_results: int = 10,
) -> Optional[Dict[str, Any]]:
    """
    使用官方API获取指定Twitter用户的时间线数据

    Args:
        user_id: Twitter 用户 ID（数字字符串）
        username: Twitter 用户名（用于构造 link 和 author）
        max_results: 最大推文条数

    Returns:
        dict: 形如 {"username": str, "tweets": [...]} 的字典，如果失败则返回None
    """
    if not twitter_bearer_token:
        logger.error("Twitter Bearer Token 未配置，请在.env中设置 TWITTER_BEARER_TOKEN")
        return None

    try:
        client = tweepy.Client(bearer_token=twitter_bearer_token, wait_on_rate_limit=True)

        # 获取该用户的最新推文
        tweet_fields: List[str] = [
            "id",
            "text",
            "created_at",
            "lang",
            "public_metrics",
            "possibly_sensitive",
            "referenced_tweets",
        ]

        tweets_response = client.get_users_tweets(
            id=user_id,
            max_results=max_results,
            tweet_fields=tweet_fields,
            exclude=None,  # 如需排除转推/回复，可传入 ['retweets', 'replies']
        )

        if not tweets_response.data:
            logger.info(f"用户 {username} (ID: {user_id}) 最近没有推文")
            return None

        tweets = []
        for t in tweets_response.data:
            tweets.append(
                {
                    "id": str(t.id),
                    "text": t.text,
                    "created_at": t.created_at,
                }
            )

        return {
            "username": username,
            "tweets": tweets,
        }

    except tweepy.Forbidden as e:
        logger.error(f"Twitter API 权限错误（可能需要更高权限套餐）: {e}")
        return None
    except tweepy.TooManyRequests as e:
        logger.error(f"Twitter API 触发限流，请稍后重试: {e}")
        return None
    except tweepy.TweepyException as e:
        logger.error(f"调用 Twitter 官方 API 失败: {e}")
        return None
    except Exception as e:
        logger.error(f"请求 Twitter 用户 {user_id} 时发生未知异常: {e}")
        return None