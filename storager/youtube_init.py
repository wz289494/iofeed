"""
YouTube数据库初始化程序
检查并创建youtube数据库和相关表
"""

from utils.sql import get_youtube_db
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('youtube_init')


def init_youtube_database() -> bool:
    """
    初始化YouTube数据库

    检查是否有youtube库，其中是否有base、content表，
    如果没有则创建

    Returns:
        bool: 初始化是否成功
    """
    # 获取数据库管理器
    db = get_youtube_db()

    # 1. 创建数据库（如果不存在）
    if not db.create_database_if_not_exists():
        logger.error("创建数据库失败")
        return False

    # 2. 定义表结构（字段格式参考 models.youtube_scheme）
    # base表：id, link, pub_date, author
    base_table_schema = {
        'id': 'BIGINT UNSIGNED NOT NULL',
        'link': 'VARCHAR(500) NOT NULL',
        'pub_date': 'VARCHAR(100) NOT NULL',
        'author': 'VARCHAR(100) NOT NULL'
    }

    # content表：id, title, description, title_cn, description_cn, subtitle, summary
    content_table_schema = {
        'id': 'BIGINT UNSIGNED NOT NULL',
        'title': 'VARCHAR(500) NOT NULL',
        'description': 'TEXT NOT NULL',
        'title_cn': 'VARCHAR(500)',
        'description_cn': 'TEXT',
        'subtitle': 'TEXT',
        'summary': 'TEXT'
    }

    # 3. 检查并创建base表
    if not db.table_exists('base'):
        if not db.create_table('base', base_table_schema, primary_key='id'):
            logger.error("创建base表失败")
            db.close()
            return False

    # 添加base表的索引
    try:
        indexes = db.execute_query("SHOW INDEXES FROM `base`")
        index_names = [idx['Key_name'] for idx in indexes] if indexes else []

        if 'idx_base_link' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_link` ON `base` (`link`)")
        if 'idx_base_author' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_author` ON `base` (`author`)")
    except Exception as e:
        logger.warning(f"创建base表索引时发生错误: {str(e)}")

    # 4. 检查并创建content表
    if not db.table_exists('content'):
        if not db.create_table('content', content_table_schema, primary_key='id'):
            logger.error("创建content表失败")
            db.close()
            return False

    db.close()
    return True
