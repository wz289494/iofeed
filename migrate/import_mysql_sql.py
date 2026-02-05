"""
MySQL 数据导入脚本

功能：
- 将 `migrate/export_mysql_sql.py` 导出的 twitter / youtube / arxiv SQL 文件，
  导入到当前服务器的 MySQL 中（使用项目已有的数据库配置）。

使用方式（在项目根目录执行）：

    python -m migrate.import_mysql_sql

要求：
- `.env` 中数据库配置正确，可连接到 MySQL
- 目标数据库名与当前配置一致（twitter / youtube / arxiv）
"""

from __future__ import annotations

from pathlib import Path

import pymysql

from utils.logger import get_logger
from utils.sql import DatabaseManager, get_twitter_db, get_youtube_db, get_arxiv_db


logger = get_logger("migrate_import")


INPUT_DIR = Path(__file__).parent / "output"


def _execute_sql_file(db: DatabaseManager, db_name: str, sql_path: Path) -> None:
    """
    在指定数据库中执行给定 SQL 文件中的所有语句。

    为避免重复导入，针对 INSERT 语句会自动改写为 INSERT IGNORE，
    借助主键/唯一索引实现“已存在则跳过”的去重导入。
    """
    if not sql_path.exists():
        logger.warning(f"SQL 文件不存在，跳过 {db_name}: {sql_path}")
        return

    logger.info(f"开始导入数据库 {db_name}，SQL 文件: {sql_path}")

    # 确保数据库存在并连接
    if not db.create_database_if_not_exists():
        logger.error(f"创建或连接数据库失败: {db_name}")
        return

    conn = db.connection
    if conn is None:
        logger.error(f"数据库连接为空: {db_name}")
        return

    cursor = conn.cursor()

    with sql_path.open("r", encoding="utf-8") as f:
        statement_buffer: list[str] = []

        for line in f:
            stripped = line.strip()

            # 跳过空行和注释
            if not stripped or stripped.startswith("--"):
                continue

            statement_buffer.append(line)

            # 简单判断语句结束：以分号结尾
            if stripped.endswith(";"):
                sql_stmt = "".join(statement_buffer).strip()
                statement_buffer.clear()

                if not sql_stmt:
                    continue

                # 去重导入：把 INSERT 改写为 INSERT IGNORE（利用主键/唯一索引）
                normalized = sql_stmt.lstrip()
                if normalized.upper().startswith("INSERT INTO"):
                    prefix_len = len(sql_stmt) - len(normalized)
                    normalized = normalized.replace("INSERT INTO", "INSERT IGNORE INTO", 1)
                    sql_stmt = sql_stmt[:prefix_len] + normalized

                try:
                    cursor.execute(sql_stmt)
                except pymysql.MySQLError as e:
                    logger.error(f"执行 SQL 失败（db={db_name}）: {e}\nSQL: {sql_stmt}")
                    # 不中断整个导入，继续执行后续语句
                    continue

        # 处理最后一条可能没有分号结尾的语句
        if statement_buffer:
            sql_stmt = "".join(statement_buffer).strip()
            if sql_stmt:
                normalized = sql_stmt.lstrip()
                if normalized.upper().startswith("INSERT INTO"):
                    prefix_len = len(sql_stmt) - len(normalized)
                    normalized = normalized.replace("INSERT INTO", "INSERT IGNORE INTO", 1)
                    sql_stmt = sql_stmt[:prefix_len] + normalized

                try:
                    cursor.execute(sql_stmt)
                except pymysql.MySQLError as e:
                    logger.error(f"执行尾部 SQL 失败（db={db_name}）: {e}\nSQL: {sql_stmt}")

    conn.commit()
    cursor.close()
    db.close()

    logger.info(f"数据库导入完成: {db_name}")


def main() -> None:
    """导入 twitter / youtube / arxiv 三个数据库的 SQL。"""
    twitter_db = get_twitter_db()
    youtube_db = get_youtube_db()
    arxiv_db = get_arxiv_db()

    try:
        _execute_sql_file(twitter_db, "twitter", INPUT_DIR / "twitter_dump.sql")
        _execute_sql_file(youtube_db, "youtube", INPUT_DIR / "youtube_dump.sql")
        _execute_sql_file(arxiv_db, "arxiv", INPUT_DIR / "arxiv_dump.sql")
        logger.info("所有数据库导入流程结束")
    except Exception as e:
        logger.error(f"导入过程中发生未知错误: {e}")


if __name__ == "__main__":
    main()

