"""
项目配置文件
从环境变量文件中读取配置信息，避免敏感信息直接暴露在代码中
"""
from typing import Optional
from pathlib import Path
from dotenv import load_dotenv
import os

# 加载.env文件
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Twitter BEARER TOKEN 配置
twitter_bearer_token: str = os.getenv('TWITTER_BEARER_TOKEN', '')

# YouTube Data API配置
youtube_api_key: str = os.getenv('YOUTUBE_API_KEY', '')

# Supadata API配置（用于获取YouTube字幕）
supadata_api_key: str = os.getenv('SUPADATA_API_KEY', '')

# 关心领域配置（用|分隔）
concern ='翻译|notebooklm|文本创作benchmark|角色扮演|角色扮演benchmark'

# 调度器配置，单位：分钟，默认60分钟
scheduler_interval_minutes = 720

# 生产环境前端地址（可选，用于CORS配置）
production_frontend_url: str = os.getenv('PRODUCTION_FRONTEND_URL', '')

# API签名密钥（用于请求签名校验）
api_signature_secret: str = os.getenv('API_SIGNATURE_SECRET', '')
