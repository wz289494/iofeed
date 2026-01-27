"""
主程序入口
启动调度器
"""
import logging
from jobs.scheduler import start_scheduler
from utils.logger import setup_logger


def main():
    """
    主函数
    启动 Twitter、YouTube 数据采集调度器
    """
    # 设置日志记录器
    setup_logger('main', level=logging.INFO, console_output=True)

    # 启动调度器
    start_scheduler()


if __name__ == "__main__":
    main()
