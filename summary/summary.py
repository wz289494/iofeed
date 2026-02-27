"""
每日跨源总结模块

提供 Twitter / YouTube / arXiv 的「昨日总结」生成能力：
- 从各自 MySQL 库读取昨天的数据
- 调用 Qwen 模型生成结构化 summary
- 将结果写入对应库的 summary 表（summary_date, summary）
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from apis.api_ops import (
    query_twitter_data_by_date,
    query_youtube_data_by_date,
    query_arxiv_data_by_date,
)
from apis.api_ops import parse_arxiv_date
from storager.twitter_init import init_twitter_database
from storager.youtube_init import init_youtube_database
from storager.arxiv_init import init_arxiv_database
from utils.llm import call_gemini
from utils.logger import get_logger
from utils.sql import get_twitter_db, get_youtube_db, get_arxiv_db
from config.prompt.twitter_daily_summary import TWITTER_DAILY_SUMMARY_PROMPT
from config.prompt.youtube_daily_summary import YOUTUBE_DAILY_SUMMARY_PROMPT
from config.prompt.arxiv_daily_summary import ARXIV_DAILY_SUMMARY_PROMPT


logger = get_logger("summary_daily")


def _yesterday_date_str() -> str:
    """获取昨天的日期字符串，格式为YYYY-MM-DD。"""
    yesterday = datetime.now().date() - timedelta(days=1)
    return yesterday.strftime("%Y-%m-%d")


def _ensure_summary_table(db, table: str = "summary") -> bool:
    """
    确保 summary 表存在。
    
    结构：
    - summary_date: VARCHAR(10) NOT NULL，格式为YYYY-MM-DD
    - summary: TEXT NOT NULL
    - PRIMARY KEY(summary_date)
    """
    schema = {
        "summary_date": "VARCHAR(10) NOT NULL",
        "summary": "TEXT NOT NULL",
    }
    return db.create_table(table, schema, primary_key="summary_date")


def _upsert_summary(db, summary_date: str, summary_text: str, table: str = "summary") -> bool:
    """
    将 summary 写入数据库，如果同一天已有记录则覆盖。
    """
    # 确保数据库连接存在
    if not db.connection:
        if not db.connect():
            logger.error("summary表写入时数据库连接失败")
            return False
    else:
        # 即使连接存在，也尝试 ping 一下确保连接有效
        try:
            db.connection.ping(reconnect=True)
        except Exception:
            # ping 失败，重新连接
            db.close()
            if not db.connect():
                logger.error("summary表写入时数据库重连失败")
                return False
    
    sql = (
        f"INSERT INTO `{table}` (`summary_date`, `summary`) "
        "VALUES (%s, %s) "
        "ON DUPLICATE KEY UPDATE `summary` = VALUES(`summary`)"
    )
    result = db.execute_update(sql, (summary_date, summary_text))
    
    if not result:
        logger.error(f"执行 SQL 失败: {sql}, 参数: ({summary_date}, {len(summary_text)} 字符)")
    
    return result


# =========================
# 1. Twitter 昨日资讯整理
# =========================
# 提示词从 config.prompt.twitter_daily_summary 导入


def generate_twitter_daily_summary(target_date: Optional[str] = None) -> bool:
    """
    生成 Twitter 指定日期的日度总结，并写入 twitter.summary 表。
    
    Args:
        target_date: 目标日期 YYYY-MM-DD，为 None 时使用昨日。
    
    表结构：
    - summary_date: 日期（YYYY-MM-DD）
    - summary: LLM 生成的聚合摘要
    """
    # 确保基础表存在
    if not init_twitter_database():
        logger.error("Twitter 数据库初始化失败，跳过 Twitter 日总结生成")
        return False
    
    date_str = target_date if target_date else _yesterday_date_str()
    logger.info(f"开始生成 Twitter 日总结，目标日期: {date_str}")
    
    # 获取昨天的数据（严格按日期过滤）
    records = query_twitter_data_by_date(date_str)
    if not records:
        logger.warning(f"Twitter 在 {date_str} 无可用数据，将写入占位 summary")
        summary_text = f"{date_str} Twitter 未采集到可用资讯数据，暂无日度总结。"
    else:
        # 构造模型输入，每行：[分类] 标题
        lines: List[str] = []
        for item in records:
            category = item.get("category") or "其他"
            title_cn = item.get("title_cn") or ""
            if not title_cn:
                continue
            lines.append(f"[{category}] {title_cn}")
        
        if not lines:
            logger.warning(f"Twitter 在 {date_str} 虽有记录，但缺少 title_cn，将写入占位 summary")
            summary_text = f"{date_str} Twitter 数据缺少可用中文标题，暂无有效日度总结。"
        else:
            full_prompt = TWITTER_DAILY_SUMMARY_PROMPT + "\n".join(lines)
            response = call_gemini(full_prompt)
            if not response:
                logger.error("调用 Qwen 生成 Twitter 日总结失败")
                return False
            summary_text = str(response).strip()
    
    # 写入 twitter.summary 表
    db = get_twitter_db()
    if not db.create_database_if_not_exists():
        logger.error("Twitter 数据库连接/创建失败，无法写入 summary")
        return False
    
    if not _ensure_summary_table(db):
        logger.error("创建 Twitter summary 表失败")
        db.close()
        return False
    
    ok = _upsert_summary(db, date_str, summary_text)
    if ok:
        logger.info(f"Twitter 日总结写入成功，日期: {date_str}")
    else:
        logger.error(f"Twitter 日总结写入失败，日期: {date_str}")
    db.close()
    return ok


# =========================
# 2. YouTube 昨日黄金观点整理
# =========================
# 提示词从 config.prompt.youtube_daily_summary 导入


def generate_youtube_daily_summary(target_date: Optional[str] = None) -> bool:
    """
    生成 YouTube 指定日期的访谈黄金观点总结，并写入 youtube.summary 表。
    
    Args:
        target_date: 目标日期 YYYY-MM-DD，为 None 时使用昨日。
    
    表结构：
    - summary_date: 日期（YYYY-MM-DD）
    - summary: LLM 基于单日多视频 summary 汇总出的黄金观点
    """
    if not init_youtube_database():
        logger.error("YouTube 数据库初始化失败，跳过 YouTube 日总结生成")
        return False
    
    date_str = target_date if target_date else _yesterday_date_str()
    logger.info(f"开始生成 YouTube 日总结，目标日期: {date_str}")
    
    records = query_youtube_data_by_date(date_str)
    if not records:
        logger.warning(f"YouTube 在 {date_str} 无可用数据，将写入占位 summary")
        summary_text = f"{date_str} YouTube 未采集到可用访谈数据，暂无黄金观点总结。"
    else:
        # 将所有视频的中文 summary 串起来，中间用分隔线
        parts: List[str] = []
        for idx, item in enumerate(records, 1):
            part_summary = (item.get("summary") or "").strip()
            if not part_summary:
                continue
            parts.append(f"【第 {idx} 个视频】\n{part_summary}")
        
        if not parts:
            logger.warning(f"YouTube 在 {date_str} 虽有记录，但缺少 summary 字段，将写入占位 summary")
            summary_text = f"{date_str} YouTube 数据缺少可用 summary 字段，暂无黄金观点总结。"
        else:
            joined = "\n\n---\n\n".join(parts)
            full_prompt = YOUTUBE_DAILY_SUMMARY_PROMPT + "\n\n" + joined
            response = call_gemini(full_prompt)
            if not response:
                logger.error("调用 Qwen 生成 YouTube 日总结失败")
                return False
            summary_text = str(response).strip()
    
    db = get_youtube_db()
    if not db.create_database_if_not_exists():
        logger.error("YouTube 数据库连接/创建失败，无法写入 summary")
        return False
    
    if not _ensure_summary_table(db):
        logger.error("创建 YouTube summary 表失败")
        db.close()
        return False
    
    ok = _upsert_summary(db, date_str, summary_text)
    if ok:
        logger.info(f"YouTube 日总结写入成功，日期: {date_str}")
    else:
        logger.error(f"YouTube 日总结写入失败，日期: {date_str}")
    db.close()
    return ok


# =========================
# 3. arXiv 昨日论文按分类总结
# =========================
# 提示词从 config.prompt.arxiv_daily_summary 导入


def generate_arxiv_daily_summary(target_date: Optional[str] = None) -> bool:
    """
    生成 arXiv 指定日期的论文按分类总结，并写入 arxiv.summary 表。
    
    Args:
        target_date: 目标日期 YYYY-MM-DD，为 None 时使用昨日。
    
    来源字段：
    - arxiv.base.category
    - arxiv.content.solution
    """
    if not init_arxiv_database():
        logger.error("arXiv 数据库初始化失败，跳过 arXiv 日总结生成")
        return False
    
    date_str = target_date if target_date else _yesterday_date_str()
    logger.info(f"开始生成 arXiv 日总结，目标日期: {date_str}")
    
    db = get_arxiv_db()
    if not db.create_database_if_not_exists():
        logger.error("arXiv 数据库连接/创建失败，无法生成 summary")
        return False
    
    # 查询昨天的论文（按 pub_date 严格匹配日期）
    if not db.connect():
        logger.error("arXiv 数据库连接失败")
        return False
    
    try:
        # 优化：在SQL层面过滤日期，提高查询效率
        # pub_date 格式为 2026-01-27T17:35:05Z，使用 LIKE 匹配日期部分
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        sql = """
        SELECT 
            b.id,
            b.pub_date,
            b.category,
            c.solution
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        WHERE b.pub_date LIKE %s
        ORDER BY b.pub_date DESC
        """
        # 使用 LIKE 匹配日期：2026-01-27%
        date_pattern = f"{date_str}%"
        rows = db.execute_query(sql, (date_pattern,))
        if not rows:
            logger.warning(f"arXiv 在 {date_str} 无可用数据，将写入占位 summary")
            summary_text = f"{date_str} arXiv 未采集到可用论文数据，暂无日度总结。"
        else:
            lines: List[str] = []
            for row in rows:
                pub_date_str = row.get("pub_date")
                if not pub_date_str:
                    continue
                # 再次验证日期（确保精确匹配）
                dt = parse_arxiv_date(pub_date_str)
                if dt is None or dt.date() != target_date:
                    continue
                category = row.get("category") or "其他"
                solution = (row.get("solution") or "").strip()
                if not solution:
                    continue
                lines.append(f"[{category}] {solution}")
            
            if not lines:
                logger.warning(f"arXiv 在 {date_str} 虽有记录，但缺少 solution 字段，将写入占位 summary")
                summary_text = f"{date_str} arXiv 数据缺少可用 solution 字段，暂无分类总结。"
            else:
                full_prompt = ARXIV_DAILY_SUMMARY_PROMPT + "\n".join(lines)
                logger.info(f"准备调用 LLM 生成 arXiv 日总结，输入 {len(lines)} 条论文数据")
                response = call_gemini(full_prompt)
                if not response:
                    logger.error("调用 Gemini 生成 arXiv 日总结失败")
                    db.close()
                    return False
                summary_text = str(response).strip()
                logger.info(f"LLM 生成 arXiv 日总结成功，长度: {len(summary_text)} 字符")
    finally:
        db.close()
    
    # 重新获取一个 db 实例用于写入 summary 表
    db = get_arxiv_db()
    if not db.create_database_if_not_exists():
        logger.error("arXiv 数据库连接/创建失败，无法写入 summary")
        return False
    
    if not _ensure_summary_table(db):
        logger.error("创建 arXiv summary 表失败")
        db.close()
        return False
    
    ok = _upsert_summary(db, date_str, summary_text)
    if ok:
        logger.info(f"arXiv 日总结写入成功，日期: {date_str}")
    else:
        logger.error(f"arXiv 日总结写入失败，日期: {date_str}")
    db.close()
    return ok


def run_daily_summaries(target_date: Optional[str] = None) -> bool:
    """
    运行三大源的日度总结任务，并写入各库的 summary 表（一键阅读数据）。
    
    Args:
        target_date: 目标日期 YYYY-MM-DD，为 None 时使用昨日（定时任务场景）。
    
    Returns:
        bool: 三个子任务是否全部成功。
    """
    date_label = target_date if target_date else _yesterday_date_str()
    logger.info(f"开始执行跨源日总结任务（Twitter / YouTube / arXiv），目标日期: {date_label}")
    twitter_ok = generate_twitter_daily_summary(target_date=target_date)
    youtube_ok = generate_youtube_daily_summary(target_date=target_date)
    arxiv_ok = generate_arxiv_daily_summary(target_date=target_date)
    all_ok = twitter_ok and youtube_ok and arxiv_ok
    if all_ok:
        logger.info(f"跨源日总结任务全部成功，日期: {date_label}")
    else:
        logger.warning(
            f"跨源日总结任务部分失败（日期: {date_label}）：twitter={twitter_ok}, youtube={youtube_ok}, arxiv={arxiv_ok}"
        )
    return all_ok


# =========================
# 4. 首页总结生成（基于今日+昨日数据，不保存到数据库）
# =========================

def generate_home_summaries() -> Dict[str, Optional[str]]:
    """
    生成三个渠道的首页总结（基于今日+昨日的数据），用于首页一键阅读功能
    不保存到 MySQL 数据库，只返回结果供 Redis 缓存使用
    
    Returns:
        Dict: 包含 twitter、youtube、arxiv 总结的字典，如果生成失败则为 None
    """
    from datetime import datetime, timedelta
    
    today = datetime.now()
    yesterday = today - timedelta(days=1)
    
    today_str = today.strftime('%Y-%m-%d')
    yesterday_str = yesterday.strftime('%Y-%m-%d')
    
    logger.info(f"开始生成首页总结，查询日期: {today_str} 和 {yesterday_str}")
    
    summaries = {
        "twitter": None,
        "youtube": None,
        "arxiv": None
    }
    
    # 1. 生成 Twitter 总结
    try:
        twitter_today = query_twitter_data_by_date(today_str)
        twitter_yesterday = query_twitter_data_by_date(yesterday_str)
        twitter_data = twitter_today + twitter_yesterday
        
        if twitter_data:
            # 构造模型输入，每行：[分类] 标题
            lines = []
            for item in twitter_data:
                category = item.get("category") or "其他"
                title_cn = item.get("title_cn") or ""
                if not title_cn:
                    continue
                lines.append(f"[{category}] {title_cn}")
            
            if lines:
                full_prompt = TWITTER_DAILY_SUMMARY_PROMPT + "\n".join(lines)
                response = call_gemini(full_prompt)
                if response:
                    summaries["twitter"] = str(response).strip()
                    logger.info(f"Twitter 首页总结生成成功，长度: {len(summaries['twitter'])} 字符")
                else:
                    logger.warning("Twitter 首页总结生成失败：LLM 调用失败")
            else:
                logger.warning("Twitter 首页总结生成失败：无可用中文标题")
        else:
            logger.warning("Twitter 首页总结生成失败：今日和昨日无数据")
    except Exception as e:
        logger.error(f"生成 Twitter 首页总结时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    # 2. 生成 YouTube 总结
    try:
        youtube_today = query_youtube_data_by_date(today_str)
        youtube_yesterday = query_youtube_data_by_date(yesterday_str)
        youtube_data = youtube_today + youtube_yesterday
        
        if youtube_data:
            # 将所有视频的中文 summary 串起来
            parts = []
            for idx, item in enumerate(youtube_data, 1):
                part_summary = (item.get("summary") or "").strip()
                if not part_summary:
                    continue
                parts.append(f"【第 {idx} 个视频】\n{part_summary}")
            
            if parts:
                joined = "\n\n---\n\n".join(parts)
                full_prompt = YOUTUBE_DAILY_SUMMARY_PROMPT + "\n\n" + joined
                response = call_gemini(full_prompt)
                if response:
                    summaries["youtube"] = str(response).strip()
                    logger.info(f"YouTube 首页总结生成成功，长度: {len(summaries['youtube'])} 字符")
                else:
                    logger.warning("YouTube 首页总结生成失败：LLM 调用失败")
            else:
                logger.warning("YouTube 首页总结生成失败：无可用 summary 字段")
        else:
            logger.warning("YouTube 首页总结生成失败：今日和昨日无数据")
    except Exception as e:
        logger.error(f"生成 YouTube 首页总结时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    # 3. 生成 arXiv 总结
    try:
        arxiv_today = query_arxiv_data_by_date(today_str)
        arxiv_yesterday = query_arxiv_data_by_date(yesterday_str)
        arxiv_data = arxiv_today + arxiv_yesterday
        
        if arxiv_data:
            # 需要查询 content 表的 solution 字段
            db = get_arxiv_db()
            if not db.connect():
                logger.warning("arXiv 数据库连接失败，跳过首页总结生成")
            else:
                try:
                    # 构造模型输入，每行：[分类] solution
                    lines = []
                    for item in arxiv_data:
                        category = item.get("category") or "其他"
                        paper_id = item.get("id")
                        
                        # 从数据库查询 solution
                        solution = ""
                        if paper_id:
                            try:
                                sql = "SELECT solution FROM content WHERE id = %s"
                                results = db.execute_query(sql, (paper_id,))
                                if results and len(results) > 0:
                                    solution = (results[0].get("solution") or "").strip()
                            except Exception:
                                pass
                        
                        if solution:
                            lines.append(f"[{category}] {solution}")
                    
                    if lines:
                        full_prompt = ARXIV_DAILY_SUMMARY_PROMPT + "\n".join(lines)
                        response = call_gemini(full_prompt)
                        if response:
                            summaries["arxiv"] = str(response).strip()
                            logger.info(f"arXiv 首页总结生成成功，长度: {len(summaries['arxiv'])} 字符")
                        else:
                            logger.warning("arXiv 首页总结生成失败：LLM 调用失败")
                    else:
                        logger.warning("arXiv 首页总结生成失败：无可用 solution 字段")
                finally:
                    db.close()
        else:
            logger.warning("arXiv 首页总结生成失败：今日和昨日无数据")
    except Exception as e:
        logger.error(f"生成 arXiv 首页总结时发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    logger.info(f"首页总结生成完成 - Twitter: {'成功' if summaries['twitter'] else '失败'}, "
                f"YouTube: {'成功' if summaries['youtube'] else '失败'}, "
                f"arXiv: {'成功' if summaries['arxiv'] else '失败'}")
    
    return summaries

