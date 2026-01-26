"""
任务调度程序
定时执行Twitter核心处理流程
"""
import schedule
import time
import logging
from core.twitter_core import run_twitter_core
from utils.logger import setup_logger, get_logger
from config.settings import scheduler_interval_minutes


# 初始化日志记录器
logger = get_logger('scheduler')


def run_scheduled_task():
    """
    执行定时任务
    """

    try:
        success = run_twitter_core()
        if success:
            logger.info("定时任务执行成功")
        else:
            logger.error("定时任务执行失败")
    except Exception as e:
        logger.error(f"定时任务执行时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())


def start_scheduler():
    """
    启动调度器
    根据配置的间隔时间运行twitter_core程序
    """
    logger.info("启动Twitter数据调度器")
    
    # 立即执行任务
    run_scheduled_task()
    
    # 设置定时任务：按配置的分钟数执行
    schedule.every(scheduler_interval_minutes).minutes.do(run_scheduled_task)
    
    # 持续运行
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # 每分钟检查一次
    except KeyboardInterrupt:
        logger.info("调度器已停止")
