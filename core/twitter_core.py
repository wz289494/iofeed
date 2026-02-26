"""
Twitter核心处理流程
串联爬取、解析、增强、校验、保存等步骤
"""
import json
import time
from pathlib import Path
from typing import Optional
import pandas as pd

from storager.twitter_init import init_twitter_database
from storager.twitter_save import save_twitter_data
from crawler.crawler_twitter import crawl_twitter_user
from parser.parser_twitter import parse_twitter_rss
from augmenter.augmenter_twitter import remove_noise, add_category, add_score, add_concern, add_title_summary
from utils.sql import get_twitter_db
from models.twitter_scheme import validate_twitter_dataframe_row
from utils.logger import get_logger

# 初始化日志记录器
logger = get_logger('twitter_core')

def run_twitter_core() -> bool:
    """
    核心流程：
    1. 初始化数据库
    2. 读取账号列表，轮流爬取
    3. 解析并拼接数据
    4. 去重（与数据库比对）
    5. 增强处理（分类、打分、领域匹配、标题摘要）
    6. 格式校验
    7. 保存到数据库
    
    Returns:
        bool: 处理是否成功
    """
    
    try:
        # 步骤1: 初始化数据库
        if not init_twitter_database():
            logger.error("步骤1失败: 数据库初始化失败")
            return False
        logger.info("Twitter数据库检验成功")
        
        # 步骤2: 读取账号列表
        account_file = Path(__file__).parent.parent / 'config' / 'twitter_account.json'
        
        if not account_file.exists():
            logger.error(f"步骤2失败: 账号配置文件不存在: {account_file}")
            return False
        
        with open(account_file, 'r', encoding='utf-8') as f:
            accounts = json.load(f)
        
        if not accounts:
            logger.warning("步骤2失败: 账号列表为空")
            return False
        
        logger.info(f"读取账户列表成功: 共计 {len(accounts)} 个账号")
        
        # 步骤3: 轮流爬取并解析
        all_dataframes = []
        
        # 重试配置
        max_retries = 3  # 最大重试次数
        retry_delay = 3  # 重试间隔（秒）
        account_interval = 1  # 账号之间爬取间隔（秒）
        
        for idx, (account_name, user_id) in enumerate(accounts.items(), 1):
            try:
                logger.info(f"  正在爬取第 {idx}/{len(accounts)} 个账号: {account_name} (ID: {user_id})")
                
                df = None
                retry_count = 0
                
                # 爬取和解析循环，如果解析无数据则重试
                while retry_count <= max_retries:
                    # 爬取数据（传递用户名和用户ID）
                    response = crawl_twitter_user(user_id, account_name)
                    
                    if response:
                        # 解析数据
                        df = parse_twitter_rss(response)
                        
                        # 检查是否解析出数据
                        if df is not None and not df.empty:
                            # 解析成功，有数据
                            all_dataframes.append(df)
                            if retry_count > 0:
                                logger.info(f"  账号 {account_name} 第 {retry_count + 1} 次重试成功，获得 {len(df)} 条数据")
                            else:
                                logger.info(f"  账号 {account_name} 爬取成功，获得 {len(df)} 条数据")
                            break  # 成功获取数据，跳出重试循环
                        else:
                            # 解析后无数据，准备重试
                            retry_count += 1
                            if retry_count <= max_retries:
                                logger.warning(f"  账号 {account_name} 解析后无数据，准备第 {retry_count} 次重试（最多 {max_retries} 次）")
                                time.sleep(retry_delay)
                            else:
                                logger.warning(f"  账号 {account_name} 解析后无数据，已重试 {max_retries} 次仍无数据")
                    else:
                        # 爬取失败，准备重试
                        retry_count += 1
                        if retry_count <= max_retries:
                            logger.warning(f"  账号 {account_name} 爬取失败，准备第 {retry_count} 次重试（最多 {max_retries} 次）")
                            time.sleep(retry_delay)
                        else:
                            logger.warning(f"  账号 {account_name} 爬取失败，已重试 {max_retries} 次仍失败")
                
                # 账号之间的爬取间隔
                if idx < len(accounts):
                    time.sleep(account_interval)
                    
            except Exception as e:
                logger.error(f"  处理账号 {account_name} 时发生错误: {str(e)}")
                continue
        
        # 步骤4: 拼接所有数据
        if not all_dataframes:
            logger.warning("步骤4失败: 没有爬取到任何数据")
            return False
        
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        logger.info(f"爬虫完成：共拼接 {len(combined_df)} 条数据")
        
        # 步骤5: 去重（与数据库base表比对）
        
        db = get_twitter_db()
        if not db.connect():
            logger.error("步骤5失败: 数据库连接失败")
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
        
        # 步骤6: 去除噪声
        filtered_df = remove_noise(filtered_df)
        
        if filtered_df.empty:
            logger.info("去除噪声完成: 去除噪声后无数据")
            return True
        
        logger.info(f"去除噪声完成: 去除噪声后剩余 {len(filtered_df)} 条数据")
        
        # 步骤7: 添加分类
        filtered_df = add_category(filtered_df)
        
        if filtered_df.empty:
            logger.info("分类完成: 分类后无数据")
            return True
        
        logger.info("分类完成: 所有数据已分类")
        
        # 步骤8: 添加打分
        filtered_df = add_score(filtered_df)
        logger.info("打分完成:所有数据已打分")
        
        # 步骤9: 添加领域匹配
        filtered_df = add_concern(filtered_df)
        logger.info("关注领域匹配完成: 所有数据已标注")
        
        # 步骤10: 添加标题和摘要
        filtered_df = add_title_summary(filtered_df)
        logger.info("标题与摘要生成成功: 标题和摘要处理完成")
        
        # 步骤11: 格式校验
        valid_rows = []
        invalid_count = 0
        
        for idx, row in filtered_df.iterrows():
            try:
                validate_twitter_dataframe_row(row.to_dict())
                valid_rows.append(idx)
            except Exception as e:
                logger.warning(f"  第 {idx} 行数据校验失败: {str(e)}")
                invalid_count += 1
        
        if not valid_rows:
            logger.warning("步骤11失败: 所有数据校验失败")
            return False
        
        validated_df = filtered_df.loc[valid_rows].copy()
        logger.info(f"数据校验完成，有效数据 {len(validated_df)}/{len(filtered_df)} 条")
        
        # 步骤12: 保存到数据库
        if save_twitter_data(validated_df, ignore_duplicate=True):
            pass
        else:
            logger.error("数据保存失败")
            return False
            
        return True
        
    except Exception as e:
        logger.error(f"Twitter核心处理流程发生错误: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False

