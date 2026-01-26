"""
YouTube数据增强模块
提供YouTube数据的各种增强处理功能
"""
import json
from typing import Optional
import pandas as pd

from config.prompt.youtube_noise import YOUTUBE_NOISE_PROMPT
from config.prompt.youtube_translate import YOUTUBE_TRANSLATE_PROMPT
from utils.llm import call_qwen
from utils.logger import get_logger
from utils.noise_manager import load_youtube_noise_ids, update_youtube_noise_ids


# 初始化日志记录器
logger = get_logger('augmenter_youtube')


def base_augment(df: pd.DataFrame) -> pd.DataFrame:
    """
    基础数据增强函数（占位函数）
    
    Args:
        df: 输入的DataFrame
        
    Returns:
        pd.DataFrame: 处理后的DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    logger.info(f"基础增强处理，输入数据行数: {len(df)}")
    
    # 基础函数直接返回原DataFrame
    return df.copy()


def remove_noise(df: pd.DataFrame) -> pd.DataFrame:
    """
    去除噪声：使用Qwen模型判断视频摘要是否为AI前沿领军人物的访谈
    
    输入DataFrame，读取description字段，依次将description拼接给prompt，
    交给qwen-plus判断，最终输出非噪音的df
    
    Args:
        df: 输入的DataFrame，必须包含description列
        
    Returns:
        pd.DataFrame: 去除噪声后的DataFrame，只包含非噪音的视频
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    if 'description' not in df.columns:
        logger.error("DataFrame中缺少description列")
        return pd.DataFrame()
    
    # 加载历史噪音ID（仅保留最近7天内记录）
    historical_noise_ids = load_youtube_noise_ids()

    # 存储非噪音的数据索引和本次识别出的噪音ID
    non_noise_indices: list[int] = []
    current_noise_ids: list[int] = []
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(df.iterrows(), 1):
        try:
            # 优先基于历史噪音ID进行快速过滤（如果存在id列）
            row_id = None
            if 'id' in df.columns and pd.notna(row.get('id')):
                try:
                    row_id = int(row['id'])
                except (TypeError, ValueError):
                    row_id = None

                if row_id is not None and row_id in historical_noise_ids:
                    current_noise_ids.append(row_id)
                    continue

            description = str(row['description']) if pd.notna(row['description']) else ''
            
            if not description:
                continue
            
            # 拼接提示词和视频摘要内容
            full_prompt = YOUTUBE_NOISE_PROMPT + description
            
            # 调用Qwen模型判断
            response = call_qwen(full_prompt)
            
            if not response:
                logger.warning(f"第 {idx} 行调用Qwen失败，跳过")
                continue
            
            # 解析JSON响应
            try:
                # 尝试提取JSON（可能包含其他文本）
                response_clean = response.strip()
                # 查找JSON部分
                json_start = response_clean.find('{')
                json_end = response_clean.rfind('}') + 1
                
                if json_start >= 0 and json_end > json_start:
                    json_str = response_clean[json_start:json_end]
                    result = json.loads(json_str)
                    
                    # 判断是否为噪音
                    is_noise = result.get('noise', True)
                    
                    if not is_noise:
                        # 非噪音，保留
                        non_noise_indices.append(idx)
                        logger.info(f"第 {idx} 行判定为非噪音，保留")
                    else:
                        logger.info(f"第 {idx} 行判定为噪音，过滤")
                        if row_id is not None:
                            current_noise_ids.append(row_id)
                else:
                    logger.warning(f"第 {idx} 行响应中未找到有效JSON，跳过")
                    
            except json.JSONDecodeError as e:
                logger.warning(f"第 {idx} 行JSON解析失败: {str(e)}，响应内容: {response[:100]}")
                continue
                
        except Exception as e:
            logger.error(f"处理第 {idx} 行时发生错误: {str(e)}")
            continue

    # 在识别结束后，更新本地噪音ID记录（按7天保留策略合并/覆盖）
    try:
        update_youtube_noise_ids(current_noise_ids)
    except Exception as e:
        logger.warning(f"更新YouTube噪音ID记录失败: {str(e)}")
    
    # 根据索引筛选非噪音数据
    if non_noise_indices:
        filtered_df = df.loc[non_noise_indices].copy()
        return filtered_df
    else:
        logger.warning("所有数据都被判定为噪音或处理失败")
        return pd.DataFrame()


def translate_title_description(df: pd.DataFrame) -> pd.DataFrame:
    """
    翻译标题和摘要：使用Qwen模型将视频标题和摘要翻译成中文
    
    输入DataFrame，读取title和description字段，依次将title和description拼接给prompt，
    交给qwen-plus翻译，最终输出新增title_cn和description_cn两列的df
    
    Args:
        df: 输入的DataFrame，必须包含title和description列
        
    Returns:
        pd.DataFrame: 添加了title_cn和description_cn列的DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    if 'title' not in df.columns or 'description' not in df.columns:
        logger.error("DataFrame中缺少title或description列")
        return pd.DataFrame()
    
    # 复制DataFrame，避免修改原数据
    result_df = df.copy()
    
    # 初始化翻译列
    result_df['title_cn'] = ''
    result_df['description_cn'] = ''
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        try:
            title = str(row['title']) if pd.notna(row['title']) else ''
            description = str(row['description']) if pd.notna(row['description']) else ''
            
            if not title and not description:
                logger.warning(f"第 {idx} 行title和description都为空，跳过")
                continue
            
            # 拼接提示词和视频内容
            full_prompt = f"{YOUTUBE_TRANSLATE_PROMPT}\n标题：{title}\n摘要：{description}"
            
            # 调用Qwen模型翻译
            response = call_qwen(full_prompt)
            
            if not response:
                logger.warning(f"第 {idx} 行调用Qwen失败，跳过")
                continue
            
            # 解析JSON响应
            try:
                # 尝试提取JSON（可能包含其他文本）
                response_clean = response.strip()
                # 查找JSON部分
                json_start = response_clean.find('{')
                json_end = response_clean.rfind('}') + 1
                
                if json_start >= 0 and json_end > json_start:
                    json_str = response_clean[json_start:json_end]
                    result = json.loads(json_str)
                    
                    # 提取翻译结果
                    title_cn = result.get('title_cn', '')
                    description_cn = result.get('description_cn', '')
                    
                    # 更新DataFrame
                    result_df.at[idx, 'title_cn'] = title_cn
                    result_df.at[idx, 'description_cn'] = description_cn
                    
                    logger.info(f"第 {idx} 行翻译完成")
                else:
                    logger.warning(f"第 {idx} 行响应中未找到有效JSON，跳过")
                    
            except json.JSONDecodeError as e:
                logger.warning(f"第 {idx} 行JSON解析失败: {str(e)}，响应内容: {response[:100]}")
                continue
                
        except Exception as e:
            logger.error(f"处理第 {idx} 行时发生错误: {str(e)}")
            continue
    
    # 统计翻译结果
    success_count = len(result_df[(result_df['title_cn'] != '') & (result_df['description_cn'] != '')])
    logger.info(f"翻译完成，成功翻译 {success_count}/{len(result_df)} 条数据")
    
    return result_df
