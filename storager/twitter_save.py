"""
Twitter数据保存程序
将DataFrame的不同字段分别存到不同的表中
"""

from typing import Optional
import pandas as pd

from utils.sql import get_twitter_db
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('twitter_save')


def save_twitter_data(df: pd.DataFrame, ignore_duplicate: bool = True) -> bool:
    """
    保存Twitter数据到数据库
    
    将不同的字段分别存到不同的表中：
    - base表：id, link, pub_date, author, category
    - score表：id, source_reliability, information_completeness, information_quality, score, concern
    - content表：id, title, description, title_cn, summary_cn
    
    Args:
        df: 输入的DataFrame，包含所有字段
        ignore_duplicate: 是否忽略重复数据（使用INSERT IGNORE），默认为True
        
    Returns:
        bool: 保存是否成功
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return False
    
    logger.info(f"开始保存Twitter数据，共 {len(df)} 条")
    
    # 获取数据库管理器
    db = get_twitter_db()
    
    if not db.connect():
        logger.error("数据库连接失败")
        return False
    
    try:
        # 定义各表需要的字段
        base_fields = ['id', 'link', 'pub_date', 'author', 'category']
        score_fields = ['id', 'source_reliability', 'information_completeness', 'information_quality', 'score', 'concern']
        content_fields = ['id', 'title', 'description', 'title_cn', 'summary_cn']
        
        # 检查DataFrame中是否包含必要的字段
        missing_base = [f for f in base_fields if f not in df.columns]
        missing_score = [f for f in score_fields if f not in df.columns]
        missing_content = [f for f in content_fields if f not in df.columns]
        
        if missing_base:
            logger.error(f"DataFrame中缺少base表必要字段: {missing_base}")
            return False
        
        # 统计保存结果
        base_success = 0
        score_success = 0
        content_success = 0
        
        logger.info(f"开始逐条保存数据，共 {len(df)} 条")
        
        # 遍历每一行数据
        for idx, row in df.iterrows():
            try:
                # 1. 保存到base表
                base_data = {field: row[field] if pd.notna(row[field]) else None for field in base_fields}
                # 确保id不为None
                if base_data['id'] is None:
                    logger.warning(f"第 {idx} 行id为空，跳过")
                    continue
                
                if db.insert('base', base_data, ignore_duplicate=ignore_duplicate):
                    base_success += 1
                else:
                    logger.warning(f"第 {idx} 行保存到base表失败")
                
                # 2. 保存到score表（如果字段存在且不为空）
                score_data = {}
                for field in score_fields:
                    if field in df.columns and pd.notna(row[field]):
                        score_data[field] = row[field]
                
                # 至少要有id字段
                if 'id' in score_data and len(score_data) > 1:
                    if db.insert('score', score_data, ignore_duplicate=ignore_duplicate):
                        score_success += 1
                    else:
                        logger.warning(f"第 {idx} 行保存到score表失败")
                
                # 3. 保存到content表
                content_data = {}
                for field in content_fields:
                    if field in df.columns:
                        if pd.notna(row[field]) and str(row[field]).strip():
                            content_data[field] = row[field]
                        else:
                            # 对于必填字段，设置默认值
                            if field == 'title' or field == 'description':
                                content_data[field] = ''
                            else:
                                content_data[field] = None
                    else:
                        # 字段不存在，设置默认值
                        if field == 'title' or field == 'description':
                            content_data[field] = ''
                
                # 确保id不为None
                if 'id' in df.columns and pd.notna(row['id']):
                    content_data['id'] = row['id']
                else:
                    logger.warning(f"第 {idx} 行content表缺少id，跳过")
                    continue
                
                if db.insert('content', content_data, ignore_duplicate=ignore_duplicate):
                    content_success += 1
                else:
                    logger.warning(f"第 {idx} 行保存到content表失败")
                
            except Exception as e:
                logger.error(f"保存第 {idx} 行数据时发生错误: {str(e)}")
                continue
        
        # 统计结果
        logger.info(
            f"保存完成 - base表: {base_success}/{len(df)}, "
            f"score表: {score_success}/{len(df)}, "
            f"content表: {content_success}/{len(df)}"
        )
        
        return True
        
    except Exception as e:
        logger.error(f"保存数据时发生错误: {str(e)}")
        return False
    finally:
        db.close()
