"""
arXiv数据增强模块
提供arXiv数据的各种增强处理功能
"""
import json
from typing import Optional
import pandas as pd

from config.prompt.arxiv_noise import ARXIV_NOISE_PROMPT
from config.prompt.arxiv_category import ARXIV_CATEGORY_PROMPT
from config.prompt.arxiv_translate import ARXIV_TRANSLATE_PROMPT
from config.prompt.arxiv_solution import ARXIV_SOLUTION_PROMPT
from utils.llm import call_gemini
from utils.logger import get_logger
from utils.noise_manager import load_arxiv_noise_ids, update_arxiv_noise_ids


# 初始化日志记录器
logger = get_logger('augmenter_arxiv')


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
    去除噪声：使用Qwen模型判断论文摘要是否与LLM大语言模型高度相关
    
    输入DataFrame，读取description字段，依次将description拼接给prompt，
    交给qwen-plus判断，最终输出非噪音的df
    
    Args:
        df: 输入的DataFrame，必须包含description列
        
    Returns:
        pd.DataFrame: 去除噪声后的DataFrame，只包含非噪音的论文
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    if 'description' not in df.columns:
        logger.error("DataFrame中缺少description列")
        return pd.DataFrame()
    
    # 加载历史噪音ID（仅保留最近7天内记录）
    historical_noise_ids = load_arxiv_noise_ids()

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
            
            # 拼接提示词和论文摘要
            full_prompt = ARXIV_NOISE_PROMPT + description
                        
            # 调用Qwen模型判断
            response = call_gemini(full_prompt)
            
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
        update_arxiv_noise_ids(current_noise_ids)
    except Exception as e:
        logger.warning(f"更新噪音ID记录失败: {str(e)}")
    
    # 根据索引筛选非噪音数据
    if non_noise_indices:
        filtered_df = df.loc[non_noise_indices].copy()
        logger.info(f"去除噪声完成: 原始 {len(df)} 条，去除噪声后 {len(filtered_df)} 条")
        return filtered_df
    else:
        logger.warning("所有数据都被判定为噪音或处理失败")
        return pd.DataFrame()


def add_category(df: pd.DataFrame) -> pd.DataFrame:
    """
    添加分类：使用Qwen模型将论文分类到8个类别之一
    
    输入DataFrame，读取description字段，依次将description拼接给prompt，
    交给qwen-plus判断，最终输出新增category一列的df
    
    Args:
        df: 输入的DataFrame，必须包含description列
        
    Returns:
        pd.DataFrame: 添加了category列的DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    if 'description' not in df.columns:
        logger.error("DataFrame中缺少description列")
        return pd.DataFrame()
        
    # 复制DataFrame，避免修改原数据
    result_df = df.copy()
    
    # 初始化category列
    result_df['category'] = ''
    
    # 定义有效的分类类别
    valid_categories = [
        '基础架构与预训练',
        '推理加速与压缩',
        '模型对齐与微调',
        '能力增强工程',
        '基于LLM的框架及应用',
        '垂直领域实践',
        '评测基准与数据集',
        '伦理偏见与安全审核'
    ]
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        try:
            description = str(row['description']) if pd.notna(row['description']) else ''
            
            if not description:
                logger.warning(f"第 {idx} 行description为空，分类设为空")
                result_df.at[idx, 'category'] = ''
                continue
            
            # 拼接提示词和论文摘要
            full_prompt = ARXIV_CATEGORY_PROMPT + description
                        
            # 调用Qwen模型分类
            response = call_gemini(full_prompt)
            
            if not response:
                logger.warning(f"第 {idx} 行调用Qwen失败，分类设为空")
                result_df.at[idx, 'category'] = ''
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
                    
                    # 提取分类
                    category = result.get('category', '')
                    
                    # 验证分类是否有效
                    if category in valid_categories:
                        result_df.at[idx, 'category'] = category
                        logger.info(f"第 {idx} 行分类为: {category}")
                    else:
                        logger.warning(f"第 {idx} 行分类无效: {category}，设为空")
                        result_df.at[idx, 'category'] = ''
                else:
                    logger.warning(f"第 {idx} 行响应中未找到有效JSON，分类设为空")
                    result_df.at[idx, 'category'] = ''
                    
            except json.JSONDecodeError as e:
                logger.warning(f"第 {idx} 行JSON解析失败: {str(e)}，响应内容: {response[:100]}")
                result_df.at[idx, 'category'] = ''
                continue
                
        except Exception as e:
            logger.error(f"处理第 {idx} 行时发生错误: {str(e)}")
            result_df.at[idx, 'category'] = ''
            continue
    
    # 统计分类结果
    category_counts = result_df['category'].value_counts()
    logger.info(f"分类完成，各类别数量: {category_counts.to_dict()}")
    
    return result_df


def translate_title_description(df: pd.DataFrame) -> pd.DataFrame:
    """
    翻译标题和摘要：使用Qwen模型将论文标题和摘要翻译成中文
    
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
            
            # 拼接提示词和论文内容
            full_prompt = f"{ARXIV_TRANSLATE_PROMPT}\n标题：{title}\n摘要：{description}"
            
            # 调用Qwen模型翻译
            response = call_gemini(full_prompt)
            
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


def add_solution(df: pd.DataFrame) -> pd.DataFrame:
    """
    从论文摘要中提取“解决了什么问题”的一句话说明，并新增solution列
    
    输入DataFrame，读取description字段，依次将description拼接给prompt，
    交给qwen模型生成一句话概要，最终输出新增solution一列的df
    
    Args:
        df: 输入的DataFrame，必须包含description列
        
    Returns:
        pd.DataFrame: 添加了solution列的DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    if 'description' not in df.columns:
        logger.error("DataFrame中缺少description列")
        return pd.DataFrame()
    
    # 复制DataFrame，避免修改原数据
    result_df = df.copy()
    
    # 初始化solution列
    result_df['solution'] = ''
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        try:
            description = str(row['description']) if pd.notna(row['description']) else ''
            
            if not description:
                logger.warning(f"第 {idx} 行description为空，solution设为空")
                result_df.at[idx, 'solution'] = ''
                continue
            
            # 拼接提示词和论文摘要
            full_prompt = f"{ARXIV_SOLUTION_PROMPT}\n{description}"
            
            # 调用Qwen模型生成解决问题的一句话
            response = call_gemini(full_prompt)
            
            if not response:
                logger.warning(f"第 {idx} 行调用Qwen失败，solution设为空")
                result_df.at[idx, 'solution'] = ''
                continue
            
            # 直接使用模型返回的文本，做适当清洗和截断
            solution_text = str(response).strip()
            
            if not solution_text:
                logger.warning(f"第 {idx} 行Qwen返回内容为空，solution设为空")
                result_df.at[idx, 'solution'] = ''
                continue
            
            # 为安全起见，截断到50个字符（模型已被提示不超过50字）
            solution_text = solution_text[:50]
            
            # 更新DataFrame
            result_df.at[idx, 'solution'] = solution_text
            logger.info(f"第 {idx} 行solution生成完成")
        
        except Exception as e:
            logger.error(f"处理第 {idx} 行solution时发生错误: {str(e)}")
            result_df.at[idx, 'solution'] = ''
            continue
    
    # 统计生成结果
    success_count = len(result_df[result_df['solution'] != ''])
    logger.info(f"solution生成完成，成功生成 {success_count}/{len(result_df)} 条数据")
    
    return result_df
