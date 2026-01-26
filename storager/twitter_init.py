"""
Twitter数据库初始化程序
检查并创建twitter数据库和相关表
"""

from utils.sql import get_twitter_db
from models.twitter_scheme import TwitterDataModel
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('twitter_init')


def init_twitter_database() -> bool:
    """
    初始化Twitter数据库
    
    检查是否有twitter库，其中是否有base、score、content表，
    如果没有则创建
    
    Returns:
        bool: 初始化是否成功
    """
    logger.info("开始初始化Twitter数据库")
    
    # 获取数据库管理器
    db = get_twitter_db()
    
    # 1. 创建数据库（如果不存在）
    if not db.create_database_if_not_exists():
        logger.error("创建数据库失败")
        return False
    
    # 2. 定义三个表的结构
    # base表：id, link, pub_date, author, category
    base_table_schema = {
        'id': 'BIGINT UNSIGNED NOT NULL',
        'link': 'VARCHAR(500) NOT NULL',
        'pub_date': 'VARCHAR(100) NOT NULL',
        'author': 'VARCHAR(100) NOT NULL',
        'category': 'VARCHAR(50)'
    }
    
    # score表：id, source_reliability, information_completeness, information_quality, score, concern
    score_table_schema = {
        'id': 'BIGINT UNSIGNED NOT NULL',
        'source_reliability': 'TINYINT UNSIGNED',
        'information_completeness': 'TINYINT UNSIGNED',
        'information_quality': 'TINYINT UNSIGNED',
        'score': 'DECIMAL(3,2)',
        'concern': 'VARCHAR(100)'
    }
    
    # content表：id, title, description, title_cn, summary_cn
    content_table_schema = {
        'id': 'BIGINT UNSIGNED NOT NULL',
        'title': 'VARCHAR(500) NOT NULL',
        'description': 'TEXT NOT NULL',
        'title_cn': 'VARCHAR(500)',
        'summary_cn': 'TEXT'
    }
    
    # 3. 检查并创建base表
    if not db.table_exists('base'):
        if db.create_table('base', base_table_schema, primary_key='id'):
            logger.info("成功创建base表")
        else:
            logger.error("创建base表失败")
            db.close()
            return False
    else:
        logger.info("base表已存在")
    
    # 添加base表的索引
    try:
        # 检查索引是否存在，不存在则创建
        indexes = db.execute_query("SHOW INDEXES FROM `base`")
        index_names = [idx['Key_name'] for idx in indexes] if indexes else []
        
        if 'idx_base_category' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_category` ON `base` (`category`)")
        if 'idx_base_author' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_author` ON `base` (`author`)")
        logger.info("base表索引检查完成")
    except Exception as e:
        logger.warning(f"创建base表索引时发生错误: {str(e)}")
    
    # 4. 检查并创建score表
    if not db.table_exists('score'):
        if db.create_table('score', score_table_schema, primary_key='id'):
            logger.info("成功创建score表")
        else:
            logger.error("创建score表失败")
            db.close()
            return False
    else:
        logger.info("score表已存在")
    
    # 添加score表的索引
    try:
        indexes = db.execute_query("SHOW INDEXES FROM `score`")
        index_names = [idx.get('Key_name', '') for idx in indexes] if indexes else []
        
        if 'idx_score_score' not in index_names:
            db.execute_update("CREATE INDEX `idx_score_score` ON `score` (`score`)")
        if 'idx_score_concern' not in index_names:
            db.execute_update("CREATE INDEX `idx_score_concern` ON `score` (`concern`)")
        logger.info("score表索引检查完成")
    except Exception as e:
        logger.warning(f"创建score表索引时发生错误: {str(e)}")
    
    # 5. 检查并创建content表
    if not db.table_exists('content'):
        if db.create_table('content', content_table_schema, primary_key='id'):
            logger.info("成功创建content表")
        else:
            logger.error("创建content表失败")
            db.close()
            return False
    else:
        logger.info("content表已存在")
    
    # 关闭连接
    db.close()
    
    return True


