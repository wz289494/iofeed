"""
每日跨源总结模块

提供 Twitter / YouTube / arXiv 的「昨日总结」生成能力：
- 从各自 MySQL 库读取昨天的数据
- 调用 Qwen 模型生成结构化 summary
- 将结果写入对应库的 summary 表（summary_date, summary）
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List

from apis.api_ops import (
    query_twitter_data_by_date,
    query_youtube_data_by_date,
)
from apis.api_ops import parse_arxiv_date
from storager.twitter_init import init_twitter_database
from storager.youtube_init import init_youtube_database
from storager.arxiv_init import init_arxiv_database
from utils.llm import call_gemini
from utils.logger import get_logger
from utils.sql import get_twitter_db, get_youtube_db, get_arxiv_db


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

TWITTER_DAILY_SUMMARY_PROMPT = """
你是一个擅长整理 AI 资讯的专家，下面我会给你一组来自 Twitter 的 AI 资讯。

每一行的格式为：
[分类] 标题
其中分类来自：模型更新 / 应用产品 / 资本市场 / 前沿观点 / 技术报告 / 其他。

你的任务：
1. 按照资讯种类进行归类整理，并用粗体中文标题标识每个分类；
2. 同一类中去除明显重复或高度相似的信息，只保留最有代表性的要点；
3. 按照对 AI 从业者（工程师、研究员、创业者）的「信息价值」从高到低排序；
4. 每条只保留最精简的价值点，一条一句话，不要啰嗦背景；
5. 如果某个分类当天没有内容，可以省略该分类。

输出格式（示例，仅供参考，你需要根据实际内容生成）：
**模型更新：**
1、qwen 发布 Qwen4 系列，显著提升推理与工具调用能力

**应用产品：**
1、NotebookLM 上线新功能，支持多文档跨模态知识整理

**资本市场：**
1、OpenAI 收购 Cursor，强化代码智能体产品线

**前沿观点：**
1、Sam Altman 提出：AGI 的实现不只是靠语言模型，还需要新的交互范式

请严格按照上述格式输出，用中文输出，不要添加多余解释。

下面是昨天的 AI 资讯（每行一个）：
"""


def generate_twitter_daily_summary() -> bool:
    """
    生成 Twitter 昨日资讯的日度总结，并写入 twitter.summary 表。
    
    表结构：
    - summary_date: 昨天的日期（YYYY-MM-DD）
    - summary: LLM 生成的聚合摘要
    """
    # 确保基础表存在
    if not init_twitter_database():
        logger.error("Twitter 数据库初始化失败，跳过 Twitter 日总结生成")
        return False
    
    date_str = _yesterday_date_str()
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

YOUTUBE_GOLDEN_INSIGHTS_PROMPT = """
你是一个擅长从长访谈中提炼「黄金观点」的专家。

我会给你一段针对某期 YouTube 访谈视频的「中文总结」，它已经是对整期内容的归纳。
你的任务是基于这段总结，重新为用户梳理出结构化的关键信息。

输出目标：帮助忙碌的 AI 从业者在 30 秒内抓住这期视频的价值点。

请按照下面的结构输出（如果某一部分信息缺失，可以适当精简，但仍需保留标题）：
**嘉宾介绍：**
- 用 1~2 句话介绍嘉宾的身份、机构或代表性成果（如果总结中没有，简要推断或说明信息有限）

**观点洞悉：**
1、用要点列出嘉宾在 AI / AGI / 行业应用等方面最有价值的 3~8 条观点
2、每条观点尽量是「结论导向」而不是叙事过程，例如：
   - AGI 的实现需要跨模态推理与长期记忆，而不仅是更大的语言模型
   - 开源模型在垂直场景会长期占优势，闭源模型更适合通用场景

要求：
- 全程使用中文；
- 条理清晰，有层次感；
- 不要直接复读原文，用更凝练的表达重新组织。

下面是这期视频的中文总结全文：
"""


def generate_youtube_daily_summary() -> bool:
    """
    生成 YouTube 昨日访谈黄金观点总结，并写入 youtube.summary 表。
    
    表结构：
    - summary_date: 昨天的日期（YYYY-MM-DD）
    - summary: LLM 基于单日多视频 summary 汇总出的黄金观点
    
    实现上：会将昨天所有视频的中文 summary 串联成一个长文本交给模型处理。
    """
    if not init_youtube_database():
        logger.error("YouTube 数据库初始化失败，跳过 YouTube 日总结生成")
        return False
    
    date_str = _yesterday_date_str()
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
            full_prompt = YOUTUBE_GOLDEN_INSIGHTS_PROMPT + "\n\n" + joined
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

ARXIV_DAILY_SUMMARY_PROMPT = """
你是一个 AI 领域的论文专家，熟悉推理加速、模型对齐、应用工程等各类前沿研究。

我会给你一批论文的「结论性描述」，每一行的格式为：
[分类] 该论文提出了什么，并主要解决了什么问题

其中分类严格来自以下 8 类之一：
- 基础架构与预训练
- 推理加速与压缩
- 模型对齐与微调
- 能力增强工程
- 基于LLM的框架及应用
- 垂直领域实践
- 评测基准与数据集
- 伦理偏见与安全审核

你的任务：按照分类为这些论文做一个「按主题聚合」的总结，帮助读者快速了解昨天 arXiv 上值得关注的工作。

输出格式要求：
- 先按分类分块输出，每个分类用粗体标题，例如：**推理加速与压缩：**
- 在每个分类下，用若干行进行罗列，每行格式为：
  ## 提出XXX，解决了YYY
  其中 XXX 概括论文提出的关键方法 / 框架 / 系统，YYY 概括所解决的核心问题或瓶颈。
- 如果某个分类没有论文，可以省略该分类。

示例（仅为示意，请根据实际内容改写）：
**推理加速与压缩：**
## 提出一种结合 KV Cache 重用与低秩近似的推理框架，解决大模型在长上下文推理场景中延迟和显存占用过高的问题

**模型对齐与微调：**
## 提出面向专业领域的指令微调配方，缓解通用对齐策略在垂直场景下回答不专业的问题

请严格按照上述格式输出，用中文输出，不要添加额外解释。

下面是昨天论文的结论列表（每行一个）：
"""


def generate_arxiv_daily_summary() -> bool:
    """
    生成 arXiv 昨日论文按分类总结，并写入 arxiv.summary 表。
    
    来源字段：
    - arxiv.base.category
    - arxiv.content.solution
    仅使用 solution 字段中对「提出了什么 + 解决了什么问题」的描述。
    """
    if not init_arxiv_database():
        logger.error("arXiv 数据库初始化失败，跳过 arXiv 日总结生成")
        return False
    
    date_str = _yesterday_date_str()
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
        sql = """
        SELECT 
            b.id,
            b.pub_date,
            b.category,
            c.solution
        FROM base b
        LEFT JOIN content c ON b.id = c.id
        ORDER BY b.pub_date DESC
        """
        rows = db.execute_query(sql)
        if not rows:
            logger.warning(f"arXiv 在 {date_str} 无可用数据，将写入占位 summary")
            summary_text = f"{date_str} arXiv 未采集到可用论文数据，暂无日度总结。"
        else:
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            lines: List[str] = []
            for row in rows:
                pub_date_str = row.get("pub_date")
                if not pub_date_str:
                    continue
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
                response = call_gemini(full_prompt)
                if not response:
                    logger.error("调用 Qwen 生成 arXiv 日总结失败")
                    db.close()
                    return False
                summary_text = str(response).strip()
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


def run_daily_summaries() -> bool:
    """
    运行三大源的「昨日总结」任务。
    
    返回：
        bool: 三个子任务是否全部成功。
    """
    logger.info("开始执行跨源昨日总结任务（Twitter / YouTube / arXiv）")
    twitter_ok = generate_twitter_daily_summary()
    youtube_ok = generate_youtube_daily_summary()
    arxiv_ok = generate_arxiv_daily_summary()
    all_ok = twitter_ok and youtube_ok and arxiv_ok
    if all_ok:
        logger.info("跨源昨日总结任务全部成功")
    else:
        logger.warning(
            f"跨源昨日总结任务部分失败：twitter={twitter_ok}, youtube={youtube_ok}, arxiv={arxiv_ok}"
        )
    return all_ok

