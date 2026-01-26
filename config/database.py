"""
数据库配置模块
配置各种数据库连接信息
支持Windows和Linux两套密码配置
"""
import platform
from pathlib import Path
from dotenv import load_dotenv
import os

# 加载.env文件
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# 检测操作系统
is_windows = platform.system().lower() == 'windows'

# 根据操作系统选择对应的密码
if is_windows:
    db_password = os.getenv('DB_PASSWORD_WINDOWS', '')
    logger_msg = "Windows环境"
else:
    db_password = os.getenv('DB_PASSWORD_LINUX', '')
    logger_msg = "Linux环境"

# Twitter数据库配置
twitter_config = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': db_password,
    'database': 'twitter',
    'charset': 'utf8mb4'
}

# YouTube数据库配置
youtube_config = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': db_password,
    'database': 'youtube',
    'charset': 'utf8mb4'
}
