"""
日志工具模块
提供统一的日志配置和格式化功能
"""
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


class CustomFormatter(logging.Formatter):
    """自定义日志格式化器，符合项目日志格式要求"""
    
    def format(self, record: logging.LogRecord) -> str:
        """
        格式化日志记录
        
        Args:
            record: 日志记录对象
            
        Returns:
            str: 格式化后的日志字符串
        """
        # 格式化时间戳：[2026-01-23 15:30:45.123]
        timestamp = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
        
        # 获取日志级别
        level = record.levelname
        
        # 获取模块名（logger名称）
        module_name = record.name if record.name else 'root'
        
        # 格式化消息：[时间] [级别] [模块名] 消息内容
        formatted_message = f"[{timestamp}] [{level}] [{module_name}] {record.getMessage()}"
        
        return formatted_message


def setup_logger(
    name: str,
    level: int = logging.INFO,
    log_file: Optional[Path] = None,
    console_output: bool = True
) -> logging.Logger:
    """
    设置并返回配置好的日志记录器
    
    Args:
        name: 日志记录器名称（通常使用模块名）
        level: 日志级别，默认为INFO
        log_file: 日志文件路径，如果为None则不写入文件
        console_output: 是否输出到控制台，默认为True
        
    Returns:
        logging.Logger: 配置好的日志记录器
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    formatter = CustomFormatter()
    
    # 控制台输出
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # 文件输出
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    获取日志记录器（快捷方法）
    如果logger还没有配置handler，则自动配置基本的控制台输出和文件输出
    
    Args:
        name: 日志记录器名称
        
    Returns:
        logging.Logger: 日志记录器实例
    """
    logger = logging.getLogger(name)
    
    # 如果logger还没有handler，则配置基本的控制台输出和文件输出
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        formatter = CustomFormatter()
        
        # 控制台输出
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # 文件输出：按日期保存日志
        log_dir = Path(__file__).parent.parent / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now().strftime('%Y-%m-%d')
        log_file = log_dir / f'{today}.log'
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # 防止日志向上传播到root logger
        logger.propagate = False
    
    return logger
