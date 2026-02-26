"""
FastAPI应用入口
提供数据查询API接口
"""
import sys
import platform
from fastapi import FastAPI, Query, Request, status, Body
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional

from apis.api_ops import (
    get_home_data,
    get_home_summaries,
    query_twitter_data_by_date,
    query_youtube_data_by_date,
    query_arxiv_data_by_date,
    format_date_for_query,
    query_twitter_summary_by_date,
    query_youtube_summary_by_date,
    query_arxiv_summary_by_date
)
from apis.discussion_analyze import stream_analyze
from config.settings import production_frontend_url, api_signature_secret
from utils.logger import get_logger
from utils.rate_limit import check_rate_limit, get_client_ip
from utils.signature import validate_request_signature

# 初始化日志记录器
logger = get_logger('api_app')

# 限流配置：每分钟10次
RATE_LIMIT_MAX_REQUESTS = 10
RATE_LIMIT_WINDOW_SECONDS = 60


class SignatureMiddleware(BaseHTTPMiddleware):
    """
    请求签名校验中间件
    校验请求签名，防止爬虫直接模拟请求
    """
    
    async def dispatch(self, request: Request, call_next):
        # 排除API文档等路径和OPTIONS预检请求
        excluded_paths = ["/docs", "/redoc", "/openapi.json"]
        # OPTIONS请求是CORS预检请求，不需要签名验证
        if request.method == "OPTIONS" or request.url.path in excluded_paths:
            return await call_next(request)
        
        # 校验签名
        valid, error_msg = validate_request_signature(request, api_signature_secret)
        
        if not valid:
            client_ip = get_client_ip(request)
            logger.warning(f"IP {client_ip} 请求签名校验失败: {error_msg}")
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={
                    "code": 403,
                    "msg": f"请求签名校验失败: {error_msg}",
                    "data": None
                }
            )
        
        # 继续处理请求
        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    请求频率限制中间件
    每分钟每个IP最多允许10次请求
    """
    
    async def dispatch(self, request: Request, call_next):
        # 获取客户端IP
        client_ip = get_client_ip(request)
        
        # 检查限流（排除API文档等路径）
        excluded_paths = ["/docs", "/redoc", "/openapi.json"]
        if request.url.path not in excluded_paths:
            # 检查并增加计数
            allowed, remaining = check_rate_limit(
                identifier=client_ip,
                max_requests=RATE_LIMIT_MAX_REQUESTS,
                window_seconds=RATE_LIMIT_WINDOW_SECONDS,
                increment=True
            )
            
            if not allowed:
                # 超过限流，返回429状态码
                logger.warning(f"IP {client_ip} 请求频率超限，已拒绝请求")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "code": 429,
                        "msg": f"请求频率超限，每分钟最多允许 {RATE_LIMIT_MAX_REQUESTS} 次请求",
                        "data": None
                    },
                    headers={
                        "X-RateLimit-Limit": str(RATE_LIMIT_MAX_REQUESTS),
                        "X-RateLimit-Window": str(RATE_LIMIT_WINDOW_SECONDS),
                        "X-RateLimit-Remaining": "0",
                    }
                )
            
            # 继续处理请求
            response = await call_next(request)
            
            # 添加限流响应头
            if remaining is not None:
                response.headers["X-RateLimit-Remaining"] = str(remaining)
                response.headers["X-RateLimit-Limit"] = str(RATE_LIMIT_MAX_REQUESTS)
                response.headers["X-RateLimit-Window"] = str(RATE_LIMIT_WINDOW_SECONDS)
            
            return response
        else:
            # API文档路径不限制
            return await call_next(request)


# 创建FastAPI应用
app = FastAPI(title="IOFeed API", description="数据查询API接口")

# 配置CORS，允许前端跨域访问（必须在其他中间件之前添加）
# 开发环境：localhost
# 生产环境：通过环境变量 PRODUCTION_FRONTEND_URL 配置
cors_origins = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
]
# 如果配置了生产环境前端地址，则添加到允许列表中
if production_frontend_url:
    cors_origins.append(production_frontend_url)
    logger.info(f"CORS允许的前端地址: {cors_origins}")
else:
    logger.warning("PRODUCTION_FRONTEND_URL 未配置，生产环境可能无法访问")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "OPTIONS", "POST"],  # 明确允许GET、OPTIONS、POST
    allow_headers=["Content-Type", "X-Timestamp", "X-Signature"],  # 明确允许自定义请求头
)

# 添加签名校验中间件（在CORS之后）
app.add_middleware(SignatureMiddleware)

# 添加限流中间件
app.add_middleware(RateLimitMiddleware)


@app.get("/home")
async def get_home():
    """
    获取home数据（优先从Redis获取，如果Redis查询不到则从数据库查询今日+昨日）
    
    Returns:
        JSON: 包含twitter、youtube、arxiv数据的JSON响应
    """
    try:
        data = get_home_data()
        logger.info(f"获取home数据成功，数据类型: {type(data)}, 包含keys: {list(data.keys()) if isinstance(data, dict) else 'N/A'}")
        
        # 统一处理：如果是包装格式，提取data；否则直接返回
        if isinstance(data, dict) and 'code' in data and 'data' in data:
            # 包装格式，提取data部分
            return JSONResponse(content=data['data'])
        else:
            # 直接数据格式
            return JSONResponse(content=data)
            
    except Exception as e:
        logger.error(f"获取home数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "msg": f"服务器错误: {str(e)}",
                "data": {
                    "twitter": [],
                    "youtube": [],
                    "arxiv": []
                }
            }
        )


@app.get("/getdata")
async def get_data(date: str = Query(..., description="日期，格式为MMDD，如0126")):
    """
    根据日期查询MySQL数据
    
    Args:
        date: 日期字符串，格式为MMDD（如0126）
        
    Returns:
        JSON: 包含twitter、youtube、arxiv数据的JSON响应
    """
    try:
        # 验证日期格式
        if len(date) != 4 or not date.isdigit():
            return JSONResponse(
                status_code=400,
                content={
                    "code": 400,
                    "msg": "日期格式错误，应为MMDD格式（如0126）",
                    "data": {
                        "twitter": [],
                        "youtube": [],
                        "arxiv": []
                    }
                }
            )
        
        # 转换为MySQL查询格式
        date_str = format_date_for_query(date)
        
        logger.info(f"查询日期数据: {date_str}")
        
        # 查询各库数据
        twitter_data = query_twitter_data_by_date(date_str)
        youtube_data = query_youtube_data_by_date(date_str)
        arxiv_data = query_arxiv_data_by_date(date_str)
        
        result = {
            "code": 200,
            "msg": "success",
            "data": {
                "twitter": twitter_data,
                "youtube": youtube_data,
                "arxiv": arxiv_data
            }
        }
        
        logger.info(f"查询完成 - Twitter: {len(twitter_data)}条, YouTube: {len(youtube_data)}条, arXiv: {len(arxiv_data)}条")
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"查询数据失败: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "msg": f"服务器错误: {str(e)}",
                "data": {
                    "twitter": [],
                    "youtube": [],
                    "arxiv": []
                }
            }
        )


@app.get("/summary")
async def get_summary(date: str = Query(..., description="日期，格式为MMDD（如0126）或YYYY-MM-DD（如2026-01-26）")):
    """
    根据日期查询三个数据库的summary数据
    
    Args:
        date: 日期字符串，格式为MMDD（如0126）或YYYY-MM-DD（如2026-01-26）
        
    Returns:
        JSON: 包含twitter、youtube、arxiv的summary数据的JSON响应
    """
    try:
        # 判断日期格式并转换
        if len(date) == 4 and date.isdigit():
            # MMDD格式，转换为YYYY-MM-DD
            date_str = format_date_for_query(date)
        elif len(date) == 10 and date.count('-') == 2:
            # YYYY-MM-DD格式，直接使用
            date_str = date
            # 验证日期格式是否正确
            try:
                from datetime import datetime
                datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={
                        "code": 400,
                        "msg": "日期格式错误，应为MMDD格式（如0126）或YYYY-MM-DD格式（如2026-01-26）",
                        "data": {
                            "twitter": None,
                            "youtube": None,
                            "arxiv": None
                        }
                    }
                )
        else:
            return JSONResponse(
                status_code=400,
                content={
                    "code": 400,
                    "msg": "日期格式错误，应为MMDD格式（如0126）或YYYY-MM-DD格式（如2026-01-26）",
                    "data": {
                        "twitter": None,
                        "youtube": None,
                        "arxiv": None
                    }
                }
            )
        
        logger.info(f"查询summary数据，日期: {date_str}")
        
        # 查询各库的summary数据
        twitter_summary = query_twitter_summary_by_date(date_str)
        youtube_summary = query_youtube_summary_by_date(date_str)
        arxiv_summary = query_arxiv_summary_by_date(date_str)
        
        result = {
            "code": 200,
            "msg": "success",
            "data": {
                "twitter": twitter_summary,
                "youtube": youtube_summary,
                "arxiv": arxiv_summary
            }
        }
        
        logger.info(f"查询summary完成 - Twitter: {'有数据' if twitter_summary else '无数据'}, "
                   f"YouTube: {'有数据' if youtube_summary else '无数据'}, "
                   f"arXiv: {'有数据' if arxiv_summary else '无数据'}")
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logger.error(f"查询summary失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "msg": f"服务器错误: {str(e)}",
                "data": {
                    "twitter": None,
                    "youtube": None,
                    "arxiv": None
                }
            }
        )


@app.get("/home/summaries")
async def get_home_summaries_api():
    """
    获取首页总结数据（用于一键阅读功能）
    优先从Redis获取，如果Redis查询不到则生成
    
    Returns:
        JSON: 包含twitter、youtube、arxiv总结的JSON响应
    """
    try:
        summaries = get_home_summaries()
        logger.info(f"获取首页总结数据成功")
        
        return JSONResponse(content={
            "code": 200,
            "msg": "success",
            "data": summaries
        })
            
    except Exception as e:
        logger.error(f"获取首页总结数据失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "msg": f"服务器错误: {str(e)}",
                "data": {
                    "twitter": None,
                    "youtube": None,
                    "arxiv": None
                }
            }
        )


@app.post("/discussion/analyze")
async def discussion_analyze_api(body: dict = Body(..., embed=False)):
    """
    Discussion 热点分析：根据前端输入的搜索词，拉取 Twitter 数据并交 LLM 分析。
    请求体: { "query": "搜索词" }
    响应: 流式 NDJSON，每行一个 JSON：{ "stage": "collecting" | "analyzing" | "result" | "error", "text"?, "msg"? }
    """
    query = (body or {}).get("query") or ""
    query = query.strip()
    if not query:
        return JSONResponse(
            status_code=400,
            content={"code": 400, "msg": "缺少 query 或为空", "data": None},
        )
    try:
        return StreamingResponse(
            stream_analyze(query),
            media_type="application/x-ndjson",
            headers={"Cache-Control": "no-store"},
        )
    except Exception as e:
        logger.error(f"discussion/analyze 失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={"code": 500, "msg": str(e), "data": None},
        )
