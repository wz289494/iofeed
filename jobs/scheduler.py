"""
任务调度程序
定时执行Twitter、YouTube、arXiv核心处理流程
"""
import schedule
import time
import logging
from core.twitter_core import run_twitter_core
from core.youtube_core import run_youtube_core
from core.arxiv_core import run_arxiv_core
from summary.summary import run_daily_summaries
from utils.logger import setup_logger, get_logger
from config.settings import scheduler_interval_minutes
from apis.api_ops import update_redis_home



# 初始化日志记录器
logger = get_logger('scheduler')


def run_scheduled_task():
    """
    执行定时任务（Twitter、YouTube、arXiv）
    所有爬虫运行完成后，更新Redis home数据
    """
    # Twitter
    try:
        success = run_twitter_core()
        if success:
            logger.info("Twitter定时任务执行成功")
        else:
            logger.error("Twitter定时任务执行失败")
    except Exception as e:
        logger.error(f"Twitter定时任务执行时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())

    # YouTube
    try:
        success = run_youtube_core()
        if success:
            logger.info("YouTube定时任务执行成功")
        else:
            logger.error("YouTube定时任务执行失败")
    except Exception as e:
        logger.error(f"YouTube定时任务执行时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())

    # arXiv
    try:
        success = run_arxiv_core()
        if success:
            logger.info("arXiv定时任务执行成功")
        else:
            logger.error("arXiv定时任务执行失败")
    except Exception as e:
        logger.error(f"arXiv定时任务执行时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    # 所有爬虫运行完成后，更新Redis home数据
    try:
        if update_redis_home():
            logger.info("Redis home数据更新成功")
        else:
            logger.error("Redis home数据更新失败")
    except Exception as e:
        logger.error(f"更新Redis home数据时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())


def run_summary_task():
    """
    执行每日跨源总结任务（Twitter / YouTube / arXiv）
    默认在每天 23:30 运行一次
    """
    try:
        success = run_daily_summaries()
        if success:
            logger.info("每日跨源总结任务执行成功")
        else:
            logger.error("每日跨源总结任务执行存在失败子任务")
    except Exception as e:
        logger.error(f"每日跨源总结任务执行时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())


def start_scheduler():
    """
    启动调度器
    根据配置的间隔时间运行 twitter_core、youtube_core、arxiv_core 程序
    """
    logger.info("调度器启动")

    # 立即执行任务
    run_scheduled_task()

    # 设置定时任务：按配置的分钟数执行核心采集任务
    schedule.every(scheduler_interval_minutes).minutes.do(run_scheduled_task)

    # 每天固定时间执行一次跨源总结任务（格式必须为 HH:MM 或 HH:MM:SS，如 09:00、23:30）
    schedule.every().day.at("09:00").do(run_summary_task)

    # 持续运行
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)
    except KeyboardInterrupt:
        logger.info("调度器已停止")
