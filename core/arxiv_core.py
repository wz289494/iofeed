"""
arXiv核心处理流程
串联爬取、解析、增强、校验、保存等步骤
"""
import json
from pathlib import Path
import time
import pandas as pd

from storager.arxiv_init import init_arxiv_database
from storager.arxiv_save import save_arxiv_data
from crawler.crawler_arxiv import crawl_arxiv_category
from parser.parser_arxiv import parse_arxiv_atom
from augmenter.augmenter_arxiv import (
    remove_noise,
    add_category,
    translate_title_description,
    add_solution,
)
from utils.sql import get_arxiv_db
from models.arxiv_scheme import validate_arxiv_dataframe_row
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('arxiv_core')


def run_arxiv_core() -> bool:
    """
    核心流程：
    1. 初始化数据库
    2. 轮流爬取各个领域分类
    3. 解析并拼接数据
    4. 去重（与数据库base表比对）
    5. 增强处理（去噪、分类、翻译）
    6. 格式校验
    7. 保存到数据库
    
    Returns:
        bool: 处理是否成功
    """
    
    try:
        # 步骤1: 初始化数据库
        if not init_arxiv_database():
            logger.error("步骤1失败: 数据库初始化失败")
            return False
        logger.info("arXiv数据库检验成功")
        
        # 步骤2: 读取分类列表
        category_file = Path(__file__).parent.parent / 'config' / 'arxiv_account.json'

        if not category_file.exists():
            logger.error(f"步骤2失败: 分类配置文件不存在: {category_file}")
            return False

        with open(category_file, 'r', encoding='utf-8') as f:
            categories = json.load(f)

        if not categories:
            logger.warning("步骤2失败: 分类列表为空")
            return False

        logger.info(f"读取分类列表成功: 共计 {len(categories)} 个分类")

        # 步骤3: 轮流爬取各个领域分类
        all_dataframes = []

        # 重试配置
        max_retries = 3  # 最大重试次数
        retry_delay = 3  # 重试间隔（秒）
        category_interval = 1  # 分类之间间隔 1 秒

        for idx, category in enumerate(categories, 1):
            try:
                logger.info(f"  正在爬取第 {idx}/{len(categories)} 个分类: {category}")
                
                df = None
                retry_count = 0
                
                # 爬取和解析循环，如果解析无数据则重试
                while retry_count <= max_retries:
                    # 爬取数据
                    response = crawl_arxiv_category(category)
                    
                    if response:
                        # 解析数据
                        df = parse_arxiv_atom(response)
                        
                        # 检查是否解析出数据
                        if df is not None and not df.empty:
                            # 解析成功，有数据
                            all_dataframes.append(df)
                            if retry_count > 0:
                                logger.info(f"  分类 {category} 第 {retry_count + 1} 次重试成功，获得 {len(df)} 条数据")
                            else:
                                logger.info(f"  分类 {category} 爬取成功，获得 {len(df)} 条数据")
                            break  # 成功获取数据，跳出重试循环
                        else:
                            # 解析后无数据，准备重试
                            retry_count += 1
                            if retry_count <= max_retries:
                                logger.warning(f"  分类 {category} 解析后无数据，准备第 {retry_count} 次重试（最多 {max_retries} 次）")
                                time.sleep(retry_delay)
                            else:
                                logger.warning(f"  分类 {category} 解析后无数据，已重试 {max_retries} 次仍无数据")
                    else:
                        # 爬取失败，准备重试
                        retry_count += 1
                        if retry_count <= max_retries:
                            logger.warning(f"  分类 {category} 爬取失败，准备第 {retry_count} 次重试（最多 {max_retries} 次）")
                            time.sleep(retry_delay)
                        else:
                            logger.warning(f"  分类 {category} 爬取失败，已重试 {max_retries} 次仍失败")
                
                # 间隔1秒（分类之间的间隔）
                if idx < len(categories):
                    time.sleep(category_interval)
                    
            except Exception as e:
                logger.error(f"  处理分类 {category} 时发生错误: {str(e)}")
                continue
        
        # 步骤3: 拼接所有数据
        if not all_dataframes:
            logger.warning("步骤3失败: 没有爬取到任何数据")
            return False
        
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        logger.info(f"爬虫完成：共拼接 {len(combined_df)} 条数据")
        
        # 步骤4: 去重（与数据库base表比对）
        
        db = get_arxiv_db()
        if not db.connect():
            logger.error("步骤4失败: 数据库连接失败")
            return False
        
        try:
            # 获取所有id列表
            id_list = combined_df['id'].tolist()
            
            # 过滤出数据库中不存在的id
            non_existing_ids = db.filter_non_existing(id_list, 'id', 'base')
            
            if not non_existing_ids:
                logger.info("对比去重: 所有数据都已存在于数据库中，无需处理")
                return True
            
            # 过滤DataFrame，只保留新数据
            filtered_df = combined_df[combined_df['id'].isin(non_existing_ids)].copy()
            logger.info(f"对比去重：原始 {len(combined_df)} 条，去重后 {len(filtered_df)} 条")
            
            if filtered_df.empty:
                logger.info("数据去重完成: 去重后无新数据")
                return True
            
        finally:
            db.close()
        
        # 步骤5: 去除噪声
        filtered_df = remove_noise(filtered_df)
        
        if filtered_df.empty:
            logger.info("去除噪声完成: 去除噪声后无数据")
            return True
        
        logger.info(f"去除噪声完成: 去除噪声后剩余 {len(filtered_df)} 条数据")
        
        # 步骤6: 添加分类
        filtered_df = add_category(filtered_df)
        
        if filtered_df.empty:
            logger.info("分类完成: 分类后无数据")
            return True
        
        logger.info("分类完成: 所有数据已分类")
        
        # 步骤7: 翻译标题和摘要
        filtered_df = translate_title_description(filtered_df)
        
        if filtered_df.empty:
            logger.info("翻译完成: 翻译后无数据")
            return True
        
        logger.info("翻译完成: 所有数据已翻译")
        
        # 步骤8: 生成solution字段（论文提出了什么 + 解决了什么问题）
        filtered_df = add_solution(filtered_df)
        if filtered_df.empty:
            logger.info("生成solution完成: 生成后无数据")
            return True
        logger.info("生成solution完成: 所有数据已生成solution或为空字符串")
        
        # 步骤9: 格式校验
        valid_rows = []
        invalid_count = 0
        
        for idx, row in filtered_df.iterrows():
            try:
                validate_arxiv_dataframe_row(row.to_dict())
                valid_rows.append(idx)
            except Exception as e:
                logger.warning(f"  第 {idx} 行数据校验失败: {str(e)}")
                invalid_count += 1
        
        if not valid_rows:
            logger.warning("步骤8失败: 所有数据校验失败")
            return False
        
        validated_df = filtered_df.loc[valid_rows].copy()
        logger.info(f"数据校验完成，有效数据 {len(validated_df)}/{len(filtered_df)} 条")
        
        # 步骤10: 保存到数据库
        if save_arxiv_data(validated_df, ignore_duplicate=True):
            pass
        else:
            logger.error("数据保存失败")
            return False
            
        return True
        
    except Exception as e:
        logger.error(f"arXiv核心处理流程发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False
