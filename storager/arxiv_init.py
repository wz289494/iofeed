"""
arXiv数据库初始化程序
检查并创建arxiv数据库和相关表
"""

from utils.sql import get_arxiv_db
from models.arxiv_scheme import ArxivDataModel
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('arxiv_init')


def init_arxiv_database() -> bool:
    """
    初始化arXiv数据库
    
    检查是否有arxiv库，其中是否有base、content表，
    如果没有则创建
    
    Returns:
        bool: 初始化是否成功
    """    
    # 获取数据库管理器
    db = get_arxiv_db()
    
    # 1. 创建数据库（如果不存在）
    if not db.create_database_if_not_exists():
        logger.error("创建数据库失败")
        return False
    
    # 2. 定义两个表的结构
    # base表：id, link, pub_date, author, updated, link_doi, link_pdf, arxiv_id, doi, category
    base_table_schema = {
        'id': 'BIGINT UNSIGNED NOT NULL',
        'link': 'VARCHAR(500) NOT NULL',
        'pub_date': 'VARCHAR(100) NOT NULL',
        'author': 'VARCHAR(100) NOT NULL',
        'updated': 'VARCHAR(100)',
        'link_doi': 'VARCHAR(500)',
        'link_pdf': 'VARCHAR(500)',
        'arxiv_id': 'VARCHAR(200)',
        'doi': 'VARCHAR(200)',
        'category': 'VARCHAR(50)'
    }
    
    # content表：id, title, description, title_cn, description_cn, solution, comment, journal_ref
    content_table_schema = {
        'id': 'BIGINT UNSIGNED NOT NULL',
        'title': 'VARCHAR(500) NOT NULL',
        'description': 'TEXT NOT NULL',
        'title_cn': 'VARCHAR(500)',
        'description_cn': 'TEXT',
        'solution': 'VARCHAR(500)',
        'comment': 'TEXT',
        'journal_ref': 'VARCHAR(500)'
    }
    
    # 3. 检查并创建base表
    if not db.table_exists('base'):
        if db.create_table('base', base_table_schema, primary_key='id'):
            pass
        else:
            logger.error("创建base表失败")
            db.close()
            return False
    else:
        # 检查base表是否有category字段，如果没有则添加
        try:
            columns = db.execute_query("SHOW COLUMNS FROM `base`")
            column_names = [col['Field'] for col in columns] if columns else []
            
            if 'category' not in column_names:
                logger.info("base表缺少category字段，正在添加...")
                db.execute_update("ALTER TABLE `base` ADD COLUMN `category` VARCHAR(50) AFTER `doi`")
                logger.info("base表category字段添加成功")
        except Exception as e:
            logger.warning(f"检查或添加base表category字段时发生错误: {str(e)}")
    
    # 添加base表的索引
    try:
        # 检查索引是否存在，不存在则创建
        indexes = db.execute_query("SHOW INDEXES FROM `base`")
        index_names = [idx['Key_name'] for idx in indexes] if indexes else []
        
        if 'idx_base_author' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_author` ON `base` (`author`)")
        if 'idx_base_arxiv_id' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_arxiv_id` ON `base` (`arxiv_id`)")
        if 'idx_base_doi' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_doi` ON `base` (`doi`)")
        if 'idx_base_category' not in index_names:
            db.execute_update("CREATE INDEX `idx_base_category` ON `base` (`category`)")
    except Exception as e:
        logger.warning(f"创建base表索引时发生错误: {str(e)}")
    
    # 4. 检查并创建content表
    if not db.table_exists('content'):
        if db.create_table('content', content_table_schema, primary_key='id'):
            pass
        else:
            logger.error("创建content表失败")
            db.close()
            return False
    else:
        # 检查content表字段，处理历史字段兼容（保留已有字段，不主动删除）
        try:
            columns = db.execute_query("SHOW COLUMNS FROM `content`")
            column_names = [col['Field'] for col in columns] if columns else []
            
            # 如果缺少solution字段，则添加（老库平滑升级）
            if 'solution' not in column_names:
                logger.info("content表缺少solution字段，正在添加...")
                db.execute_update(
                    "ALTER TABLE `content` "
                    "ADD COLUMN `solution` VARCHAR(500) AFTER `description_cn`"
                )
                logger.info("content表solution字段添加成功")
        except Exception as e:
            logger.warning(f"检查或调整content表字段时发生错误: {str(e)}")
    
    # 关闭连接
    db.close()
    
    return True
