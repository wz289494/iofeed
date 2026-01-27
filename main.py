"""
主程序入口
启动调度器和API服务
"""
import logging
import threading
import uvicorn
from jobs.scheduler import start_scheduler
from utils.logger import setup_logger


def start_api_server():
    """
    启动FastAPI服务（在后台线程运行）
    """
    import sys
    import platform
    import warnings
    
    try:
        
        uvicorn.run(
            "apis.app:app", 
            host="0.0.0.0", 
            port=8002, 
            log_level="info"
        )
    except Exception as e:
        from utils.logger import get_logger
        logger = get_logger('main')
        logger.error(f"API服务启动失败: {str(e)}")


def main():
    """
    主函数
    启动 Twitter、YouTube、arXiv 数据采集调度器和API服务
    """
    # 设置日志记录器
    logger = setup_logger('main', level=logging.INFO, console_output=True)

    # 在后台线程启动API服务
    api_thread = threading.Thread(target=start_api_server, daemon=True)
    api_thread.start()
    logger.info("API服务已启动，端口: 8002")

    # 启动调度器（主线程）
    start_scheduler()


if __name__ == "__main__":
    main()
