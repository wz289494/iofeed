"""
YouTube数据保存程序
将DataFrame的不同字段分别存到不同的表中
"""

import pandas as pd

from utils.sql import get_youtube_db
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('youtube_save')


def save_youtube_data(df: pd.DataFrame, ignore_duplicate: bool = True) -> bool:
    """
    保存YouTube数据到数据库

    将不同的字段分别存到不同的表中：
    - base表：id, link, pub_date, author
    - content表：id, title, description, title_cn, description_cn, subtitle, summary

    字段格式参考 models.youtube_scheme。

    Args:
        df: 输入的DataFrame，包含所有字段
        ignore_duplicate: 是否忽略重复数据（使用INSERT IGNORE），默认为True

    Returns:
        bool: 保存是否成功
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return False

    db = get_youtube_db()

    if not db.connect():
        logger.error("数据库连接失败")
        return False

    base_fields = ['id', 'link', 'pub_date', 'author']
    content_fields = ['id', 'title', 'description', 'title_cn', 'description_cn', 'subtitle', 'summary']

    missing_base = [f for f in base_fields if f not in df.columns]
    missing_content = [f for f in content_fields if f not in df.columns]

    if missing_base:
        logger.error(f"DataFrame中缺少base表必要字段: {missing_base}")
        return False

    base_success = 0
    content_success = 0

    try:
        for idx, row in df.iterrows():
            try:
                # 1. 保存到base表
                base_data = {field: row[field] if pd.notna(row[field]) else None for field in base_fields}
                if base_data['id'] is None:
                    logger.warning(f"第 {idx} 行id为空，跳过")
                    continue

                if db.insert('base', base_data, ignore_duplicate=ignore_duplicate):
                    base_success += 1
                else:
                    logger.warning(f"第 {idx} 行保存到base表失败")

                # 2. 保存到content表
                content_data = {}
                for field in content_fields:
                    if field in df.columns:
                        if pd.notna(row[field]) and str(row[field]).strip():
                            content_data[field] = row[field]
                        else:
                            if field in ('title', 'description'):
                                content_data[field] = ''
                            else:
                                content_data[field] = None
                    else:
                        if field in ('title', 'description'):
                            content_data[field] = ''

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

        logger.info(
            f"保存完成 - base表: {base_success}/{len(df)}, "
            f"content表: {content_success}/{len(df)}"
        )
        return True

    except Exception as e:
        logger.error(f"保存数据时发生错误: {str(e)}")
        return False
    finally:
        db.close()
