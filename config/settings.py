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

# Twitter RSSHub配置
rsshub_ip_twitter: str = os.getenv('RSSHUB_IP_TWITTER', '')
rsshub_key_twitter: str = os.getenv('RSSHUB_KEY_TWITTER', '')

# Youtube RSSHub配置
rsshub_ip_youtube: str = os.getenv('RSSHUB_IP_YOUTUBE', '')

# 关心领域配置（用|分隔）
concern ='翻译|notebooklm|文本创作benchmark|角色扮演|角色扮演benchmark'

# 调度器配置，单位：分钟，默认60分钟
scheduler_interval_minutes = 60