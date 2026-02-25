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

# Gemini模型配置
gemini_host = os.getenv('GEMINI_HOST', 'http://api.model-eval.woa.com')
gemini_user = os.getenv('GEMINI_USER', '')
gemini_apikey = os.getenv('GEMINI_APIKEY', '')
gemini_model_marker = os.getenv('GEMINI_MODEL_MARKER', 'api_google_gemini-2.5-pro')