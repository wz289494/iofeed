# -*- coding: utf-8 -*-
"""
Discussion 热点分析 API 逻辑
异步：接收搜索词 -> Twitter API 拉取推文 -> 拼装 prompt -> 调用项目 LLM 分析 -> SSE 流式返回进度与结果
"""
import asyncio
import json
import time
from typing import Any, Dict, List

import requests

from config.settings import twitter_bearer_token
from config.prompt.discussion_sentiment import (
    DISCUSSION_SENTIMENT_SYSTEM,
    build_discussion_sentiment_prompt,
)
from utils.llm import call_gemini


TWITTER_SEARCH_URL = "https://api.twitter.com/2/tweets/search/recent"
MAX_RESULTS = 200
MAX_PER_REQUEST = 100
REQUEST_DELAY = 1


def _search_tweets_sync(query: str, max_results: int = MAX_RESULTS) -> List[Dict[str, Any]]:
    """
    同步调用 Twitter API 最近 7 天搜索（相关度排序）。
    使用项目配置的 bearer token，不写死密钥。
    """
    if not twitter_bearer_token:
        return []
    headers = {"Authorization": f"Bearer {twitter_bearer_token}"}
    all_tweets: List[Dict[str, Any]] = []
    next_token = None
    request_count = 0
    while len(all_tweets) < max_results:
        remaining = max_results - len(all_tweets)
        current_max = min(MAX_PER_REQUEST, remaining)
        params: Dict[str, Any] = {
            "query": query,
            "max_results": current_max,
            "sort_order": "relevancy",
            "tweet.fields": "created_at,author_id,public_metrics,lang,source",
            "user.fields": "name,username,public_metrics",
            "expansions": "author_id",
        }
        if next_token:
            params["next_token"] = next_token
        try:
            request_count += 1
            response = requests.get(
                TWITTER_SEARCH_URL,
                headers=headers,
                params=params,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            tweets = data.get("data", [])
            users = {}
            if "includes" in data and "users" in data["includes"]:
                for u in data["includes"]["users"]:
                    users[u["id"]] = u
            for tweet in tweets:
                author_id = tweet.get("author_id")
                author_info = users.get(author_id, {})
                author_metrics = author_info.get("public_metrics", {}) or {}
                follower_count = author_metrics.get("followers_count", 0)
                formatted = {
                    "id": tweet.get("id"),
                    "text": tweet.get("text", ""),
                    "created_at": tweet.get("created_at", ""),
                    "author_id": author_id,
                    "author_name": author_info.get("name", "未知"),
                    "author_username": author_info.get("username", "未知"),
                    "author_followers": follower_count,
                    "metrics": tweet.get("public_metrics", {}),
                    "lang": tweet.get("lang", "未知"),
                    "source": tweet.get("source", "未知"),
                }
                all_tweets.append(formatted)
            meta = data.get("meta", {})
            next_token = meta.get("next_token")
            if not next_token or len(all_tweets) >= max_results:
                break
            time.sleep(REQUEST_DELAY)
        except requests.exceptions.HTTPError as e:
            if hasattr(e, "response") and e.response is not None:
                try:
                    err_body = e.response.json()
                    if "errors" in err_body:
                        for err in err_body["errors"]:
                            if err.get("code") == 429:
                                time.sleep(60)
                                continue
                except Exception:
                    pass
            break
        except Exception:
            break
    return all_tweets


def _format_tweets_block(tweets: List[Dict[str, Any]]) -> str:
    """将推文列表格式化为 prompt 中的推文块（按粉丝数降序）。"""
    sorted_tweets = sorted(
        tweets,
        key=lambda x: x.get("author_followers", 0),
        reverse=True,
    )
    lines = []
    for idx, t in enumerate(sorted_tweets, 1):
        metrics = t.get("metrics", {}) or {}
        like_count = metrics.get("like_count", 0)
        retweet_count = metrics.get("retweet_count", 0)
        reply_count = metrics.get("reply_count", 0)
        followers = t.get("author_followers", 0)
        lines.append(
            f"""推文 {idx}
用户名: {t.get('author_username', '')}
显示名: {t.get('author_name', '')}
粉丝数: {followers}
推文内容: {t.get('text', '')}
点赞数: {like_count}
转推数: {retweet_count}
回复数: {reply_count}
发布时间: {t.get('created_at', '')}
"""
        )
    return "\n".join(lines)


def _build_full_prompt(tweets: List[Dict[str, Any]], search_query: str) -> str:
    """拼装完整 prompt（含系统角色说明 + 用户内容）。"""
    tweets_block = _format_tweets_block(tweets)
    user_prompt = build_discussion_sentiment_prompt(
        search_query=search_query,
        total_tweets=len(tweets),
        tweets_block=tweets_block,
    )
    return f"{DISCUSSION_SENTIMENT_SYSTEM}\n\n{user_prompt}"


async def stream_analyze(query: str):
    """
    异步流程：先发「收集数据」再「分析」再「结果」。
    阻塞部分用 asyncio.to_thread 执行，避免阻塞事件循环。
    """
    # 阶段：收集数据
    yield json.dumps({"stage": "collecting"}, ensure_ascii=False) + "\n"
    await asyncio.sleep(0)
    tweets = await asyncio.to_thread(_search_tweets_sync, query)
    if not tweets:
        yield json.dumps(
            {"stage": "error", "msg": "未获取到推文数据，请检查搜索词或稍后重试"},
            ensure_ascii=False,
        ) + "\n"
        return
    # 阶段：分析中
    yield json.dumps({"stage": "analyzing"}, ensure_ascii=False) + "\n"
    await asyncio.sleep(0)
    full_prompt = _build_full_prompt(tweets, query)
    result_text = await asyncio.to_thread(call_gemini, full_prompt)
    if result_text is None or not result_text.strip():
        yield json.dumps(
            {"stage": "error", "msg": "分析生成失败，请稍后重试"},
            ensure_ascii=False,
        ) + "\n"
        return
    yield json.dumps(
        {"stage": "result", "text": result_text},
        ensure_ascii=False,
    ) + "\n"
