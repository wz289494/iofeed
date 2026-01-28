"""
FastAPI应用入口
提供数据查询API接口
"""
import sys
import platform
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

from apis.api_ops import (
    get_home_data,
    query_twitter_data_by_date,
    query_youtube_data_by_date,
    query_arxiv_data_by_date,
    format_date_for_query
)
from utils.logger import get_logger

# 初始化日志记录器
logger = get_logger('api_app')

# 创建FastAPI应用
app = FastAPI(title="IOFeed API", description="数据查询API接口")

# 配置CORS，允许前端跨域访问（开发机 localhost + 生产机 8.135.28.82:5173）
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://8.135.28.82:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
