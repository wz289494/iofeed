"""
LLM模型配置模块
配置各种大语言模型的连接信息
"""
from pathlib import Path
from dotenv import load_dotenv
import os

# 加载.env文件
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Qwen模型配置
qwen_model = 'qwen-plus'
qwen_api_key = os.getenv('QWEN_API_KEY', '')
