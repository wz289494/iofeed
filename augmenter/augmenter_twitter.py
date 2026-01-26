"""
Twitter数据增强模块
提供Twitter数据的各种增强处理功能
"""
import json
from typing import Optional
import pandas as pd

from config.prompt.twitter_noise import TWITTER_NOISE_PROMPT
from config.prompt.twitter_category import TWITTER_CATEGORY_PROMPT
from config.prompt.twitter_score import TWITTER_SCORE_PROMPT
from config.prompt.twitter_concern import get_twitter_concern_prompt
from config.prompt.twitter_title_summary import TWITTER_TITLE_SUMMARY_PROMPT
from config.prompt.twitter_title_summary_check import TWITTER_TITLE_SUMMARY_CHECK_PROMPT
from utils.llm import call_qwen
from utils.logger import get_logger
from utils.noise_manager import load_noise_ids, update_noise_ids


# 初始化日志记录器
logger = get_logger('augmenter_twitter')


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
    去除噪声：使用Qwen模型判断推文是否为LLM领域高质量资讯
    
    输入DataFrame，读取description字段，依次将description拼接给prompt，
    交给qwen-plus判断，最终输出非噪音的df
    
    Args:
        df: 输入的DataFrame，必须包含description列
        
    Returns:
        pd.DataFrame: 去除噪声后的DataFrame，只包含非噪音的推文
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    if 'description' not in df.columns:
        logger.error("DataFrame中缺少description列")
        return pd.DataFrame()
    
    logger.info(f"开始去除噪声处理，输入数据行数: {len(df)}")

    # 加载历史噪音ID（仅保留最近7天内记录）
    historical_noise_ids = load_noise_ids()
    if historical_noise_ids:
        logger.info(f"检测到 {len(historical_noise_ids)} 条历史噪音ID，将在本次识别前进行快速过滤")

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
                    logger.info(f"第 {idx} 行id={row_id} 命中历史噪音记录，直接标记为噪音并过滤")
                    current_noise_ids.append(row_id)
                    continue

            description = str(row['description']) if pd.notna(row['description']) else ''
            
            if not description:
                logger.warning(f"第 {idx} 行description为空，跳过")
                continue
            
            # 拼接提示词和推文内容
            full_prompt = TWITTER_NOISE_PROMPT + description
            
            logger.info(f"处理第 {row_idx}/{len(df)} 条推文")
            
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
        update_noise_ids(current_noise_ids)
    except Exception as e:
        logger.warning(f"更新噪音ID记录失败: {str(e)}")
    
    # 根据索引筛选非噪音数据
    if non_noise_indices:
        filtered_df = df.loc[non_noise_indices].copy()
        logger.info(
            f"去除噪声完成，原始数据 {len(df)} 条，过滤后 {len(filtered_df)} 条，"
            f"过滤掉 {len(df) - len(filtered_df)} 条噪音（本次新增噪音ID {len(current_noise_ids)} 条）"
        )
        return filtered_df
    else:
        logger.warning("所有数据都被判定为噪音或处理失败")
        return pd.DataFrame()


def add_category(df: pd.DataFrame) -> pd.DataFrame:
    """
    添加分类：使用Qwen模型将推文分类到6个类别之一
    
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
    
    logger.info(f"开始分类处理，输入数据行数: {len(df)}")
    
    # 复制DataFrame，避免修改原数据
    result_df = df.copy()
    
    # 初始化category列
    result_df['category'] = ''
    
    # 定义有效的分类类别
    valid_categories = ['模型更新', '应用产品', '技术报告', '资本市场', '前沿观点', '趣味分享']
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        try:
            description = str(row['description']) if pd.notna(row['description']) else ''
            
            if not description:
                logger.warning(f"第 {idx} 行description为空，分类设为空")
                result_df.at[idx, 'category'] = ''
                continue
            
            # 拼接提示词和推文内容
            full_prompt = TWITTER_CATEGORY_PROMPT + description
            
            logger.info(f"处理第 {row_idx}/{len(result_df)} 条推文")
            
            # 调用Qwen模型分类
            response = call_qwen(full_prompt)
            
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
    
    # 剔除"趣味分享"类别的数据
    before_filter_count = len(result_df)
    result_df = result_df[result_df['category'] != '趣味分享'].copy()
    filtered_count = before_filter_count - len(result_df)
    
    if filtered_count > 0:
        logger.info(f"已剔除 {filtered_count} 条趣味分享类别的数据")
    
    return result_df


def add_score(df: pd.DataFrame) -> pd.DataFrame:
    """
    添加打分：使用Qwen模型对推文进行质量评估
    
    输入DataFrame，读取author、description、category列，依次拼接给prompt，
    交给qwen-plus判断，计算总分，最终输出新增4列的df
    
    Args:
        df: 输入的DataFrame，必须包含author、description、category列
        
    Returns:
        pd.DataFrame: 添加了source_reliability、information_completeness、information_quality、score列的DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    required_columns = ['author', 'description', 'category']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        logger.error(f"DataFrame中缺少必要的列: {missing_columns}")
        print(f"[augmenter_twitter] DataFrame中缺少必要的列: {missing_columns}")
        return pd.DataFrame()
    
    logger.info(f"开始打分处理，输入数据行数: {len(df)}")
    
    # 复制DataFrame，避免修改原数据
    result_df = df.copy()
    
    # 初始化打分列
    result_df['source_reliability'] = 0
    result_df['information_completeness'] = 0
    result_df['information_quality'] = 0
    result_df['score'] = 0.0
    
    # 定义权重
    weight_reliability = 0.6
    weight_completeness = 0.3
    weight_quality = 0.4
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        try:
            author = str(row['author']) if pd.notna(row['author']) else ''
            description = str(row['description']) if pd.notna(row['description']) else ''
            category = str(row['category']) if pd.notna(row['category']) else ''
            
            if not description:
                logger.warning(f"第 {idx} 行description为空，跳过打分")
                continue
            
            # 拼接提示词和推文信息
            full_prompt = TWITTER_SCORE_PROMPT + f"\n推文作者：{author}\n推文分类：{category}\n推文内容：{description}"
            
            logger.info(f"处理第 {row_idx}/{len(result_df)} 条推文")
            
            # 调用Qwen模型打分
            response = call_qwen(full_prompt)
            
            if not response:
                logger.warning(f"第 {idx} 行调用Qwen失败，跳过打分")
                print(f"[augmenter_twitter] 第 {idx} 行调用Qwen失败，跳过打分")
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
                    
                    # 提取三个维度的分数
                    source_reliability = result.get('source_reliability', 0)
                    information_completeness = result.get('information_completeness', 0)
                    information_quality = result.get('information_quality', 0)
                    
                    # 验证分数范围（1-8）
                    source_reliability = max(1, min(8, int(source_reliability))) if isinstance(source_reliability, (int, float)) else 0
                    information_completeness = max(1, min(8, int(information_completeness))) if isinstance(information_completeness, (int, float)) else 0
                    information_quality = max(1, min(8, int(information_quality))) if isinstance(information_quality, (int, float)) else 0
                    
                    # 计算总分：权重加权
                    score = (source_reliability * weight_reliability + 
                            information_completeness * weight_completeness + 
                            information_quality * weight_quality)
                    
                    # 赋值到DataFrame
                    result_df.at[idx, 'source_reliability'] = source_reliability
                    result_df.at[idx, 'information_completeness'] = information_completeness
                    result_df.at[idx, 'information_quality'] = information_quality
                    result_df.at[idx, 'score'] = round(score, 2)
                    
                    logger.info(f"第 {idx} 行打分完成: 来源可靠性={source_reliability}, 信息完整度={information_completeness}, 信息质量={information_quality}, 总分={score:.2f}")
                else:
                    logger.warning(f"第 {idx} 行响应中未找到有效JSON，跳过打分")
                    
            except json.JSONDecodeError as e:
                logger.warning(f"第 {idx} 行JSON解析失败: {str(e)}，响应内容: {response[:100]}")
                continue
            except (ValueError, TypeError) as e:
                logger.warning(f"第 {idx} 行分数转换失败: {str(e)}")
                continue
                
        except Exception as e:
            logger.error(f"处理第 {idx} 行时发生错误: {str(e)}")
            continue
    
    # 统计打分结果
    scored_count = len(result_df[result_df['score'] > 0])
    avg_score = result_df[result_df['score'] > 0]['score'].mean() if scored_count > 0 else 0
    
    logger.info(f"打分完成，成功打分 {scored_count}/{len(result_df)} 条，平均分: {avg_score:.2f}")
    
    return result_df


def add_concern(df: pd.DataFrame) -> pd.DataFrame:
    """
    添加领域匹配：使用Qwen模型判断推文是否匹配用户关心的领域标签
    
    输入DataFrame，读取description列，依次拼接给prompt，
    交给qwen-plus判断，最终输出新增concern列的df
    
    Args:
        df: 输入的DataFrame，必须包含description列
        
    Returns:
        pd.DataFrame: 添加了concern列的DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    if 'description' not in df.columns:
        logger.error("DataFrame中缺少description列")
        return pd.DataFrame()
    
    logger.info(f"开始领域匹配处理，输入数据行数: {len(df)}")
    
    # 获取提示词（包含动态的concern标签列表）
    concern_prompt = get_twitter_concern_prompt()
    
    # 复制DataFrame，避免修改原数据
    result_df = df.copy()
    
    # 初始化concern列
    result_df['concern'] = '无'
    
    # 获取有效的concern标签列表（用于验证）
    from config.settings import concern
    valid_concerns = [tag.strip() for tag in concern.split('|') if tag.strip()]
    valid_concerns.append('无')  # 添加"无"作为有效值
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        try:
            description = str(row['description']) if pd.notna(row['description']) else ''
            
            if not description:
                logger.warning(f"第 {idx} 行description为空，concern设为'无'")
                result_df.at[idx, 'concern'] = '无'
                continue
            
            # 拼接提示词和推文内容
            full_prompt = concern_prompt + description
            
            logger.info(f"处理第 {row_idx}/{len(result_df)} 条推文")
            
            # 调用Qwen模型判断
            response = call_qwen(full_prompt)
            
            if not response:
                logger.warning(f"第 {idx} 行调用Qwen失败，concern设为'无'")
                result_df.at[idx, 'concern'] = '无'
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
                    
                    # 提取concern标签
                    concern_tag = result.get('concern', '无')
                    
                    # 验证concern是否有效
                    if concern_tag in valid_concerns:
                        result_df.at[idx, 'concern'] = concern_tag
                        logger.info(f"第 {idx} 行匹配领域: {concern_tag}")
                    else:
                        logger.warning(f"第 {idx} 行concern无效: {concern_tag}，设为'无'")
                        result_df.at[idx, 'concern'] = '无'
                else:
                    logger.warning(f"第 {idx} 行响应中未找到有效JSON，concern设为'无'")
                    result_df.at[idx, 'concern'] = '无'
                    
            except json.JSONDecodeError as e:
                logger.warning(f"第 {idx} 行JSON解析失败: {str(e)}，响应内容: {response[:100]}")
                result_df.at[idx, 'concern'] = '无'
                continue
                
        except Exception as e:
            logger.error(f"处理第 {idx} 行时发生错误: {str(e)}")
            result_df.at[idx, 'concern'] = '无'
            continue
    
    # 统计匹配结果
    concern_counts = result_df['concern'].value_counts()
    logger.info(f"领域匹配完成，各类别数量: {concern_counts.to_dict()}")
    
    return result_df


def _check_title_summary(author: str, description: str, category: str, title_cn: str, summary_cn: str) -> tuple[bool, str]:
    """
    校验生成的标题和摘要是否存在问题
    
    Args:
        author: 作者信息
        description: 推文原文描述
        category: 领域分类
        title_cn: 凝练标题
        summary_cn: 翔实摘要
        
    Returns:
        tuple: (is_valid, problems) - 是否有效和问题描述
    """
    # 构建校验提示词（根据提示词模板的格式填充）
    # 确保所有字段值都有内容，空值用"（空）"标识
    author_display = author if author else "（空）"
    description_display = description if description else "（空）"
    category_display = category if category else "（空）"
    title_display = title_cn if title_cn else "（空）"
    summary_display = summary_cn if summary_cn else "（空）"
    
    # 按顺序替换，避免重复替换问题
    check_prompt = TWITTER_TITLE_SUMMARY_CHECK_PROMPT
    # 先替换推文原文（只出现一次）
    check_prompt = check_prompt.replace("推文原文：\n", f"推文原文：{description_display}\n", 1)
    # 然后替换其他字段（按出现顺序）
    check_prompt = check_prompt.replace("author：\n", f"author：{author_display}\n", 1)
    check_prompt = check_prompt.replace("description：\n", f"description：{description_display}\n", 1)
    check_prompt = check_prompt.replace("category：\n", f"category：{category_display}\n", 1)
    check_prompt = check_prompt.replace("title_cn：\n", f"title_cn：{title_display}\n", 1)
    check_prompt = check_prompt.replace("summary_cn：\n", f"summary_cn：{summary_display}\n", 1)
    
    # 调用Qwen模型校验
    response = call_qwen(check_prompt)
    
    if not response:
        logger.warning("校验调用Qwen失败")
        return False, "校验失败"
    
    # 解析JSON响应
    try:
        response_clean = response.strip()
        json_start = response_clean.find('{')
        json_end = response_clean.rfind('}') + 1
        
        if json_start >= 0 and json_end > json_start:
            json_str = response_clean[json_start:json_end]
            result = json.loads(json_str)
            
            is_valid = result.get('is_valid', False)
            problems = result.get('problems', '未知问题')
            
            return is_valid, problems
        else:
            logger.warning("校验响应中未找到有效JSON")
            return False, "JSON解析失败"
            
    except json.JSONDecodeError as e:
        logger.warning(f"校验JSON解析失败: {str(e)}")
        return False, "JSON解析失败"
    except Exception as e:
        logger.error(f"校验过程中发生错误: {str(e)}")
        return False, f"校验错误: {str(e)}"


def add_title_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    添加标题和摘要：使用Qwen模型生成凝练标题和翔实摘要，并进行校验
    
    输入DataFrame，读取author、description、category列，依次拼接给prompt，
    交给qwen-plus生成title_cn和summary_cn，然后进行校验，如有问题则重新生成，最多3轮
    
    Args:
        df: 输入的DataFrame，必须包含author、description、category列
        
    Returns:
        pd.DataFrame: 添加了title_cn和summary_cn列的DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()
    
    required_columns = ['author', 'description', 'category']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        logger.error(f"DataFrame中缺少必要的列: {missing_columns}")
        print(f"[augmenter_twitter] DataFrame中缺少必要的列: {missing_columns}")
        return pd.DataFrame()
    
    logger.info(f"开始标题和摘要凝练处理，输入数据行数: {len(df)}")
    
    # 复制DataFrame，避免修改原数据
    result_df = df.copy()
    
    # 初始化title_cn和summary_cn列
    result_df['title_cn'] = ''
    result_df['summary_cn'] = ''
    
    # 遍历每一行数据
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        try:
            author = str(row['author']) if pd.notna(row['author']) else ''
            description = str(row['description']) if pd.notna(row['description']) else ''
            category = str(row['category']) if pd.notna(row['category']) else ''
            
            if not description:
                logger.warning(f"第 {idx} 行description为空，跳过")
                continue
            
            logger.info(f"处理第 {row_idx}/{len(result_df)} 条推文")
            
            # 最多尝试3轮生成和校验
            max_rounds = 3
            title_cn = ''
            summary_cn = ''
            is_valid = False
            
            for round_num in range(1, max_rounds + 1):
                try:
                    # 构建生成提示词
                    if round_num == 1:
                        # 第一轮：直接生成
                        full_prompt = TWITTER_TITLE_SUMMARY_PROMPT + f"\n推文：{description}\n分类：{category}\n发布账号：{author}"
                    else:
                        # 后续轮次：基于上一轮输出 + 校验问题进行精确修正
                        problems = result_df.at[idx, 'problems'] if 'problems' in result_df.columns else ''
                        
                        # 构建详细的问题说明（归一化为固定三类，方便模型理解和逐条修正）
                        problem_details = ""
                        if "表意错误" in problems:
                            problem_details += "1. 表意错误：请确保标题和摘要的含义清晰明确，与推文原文核心意思完全一致，避免歧义或曲解。\n"
                        if "事实错误" in problems:
                            problem_details += "2. 事实错误：请严格逐条对照推文原文，确保涉及的主体（企业、机构、模型名称）、数据（性能参数、时间、数值）、事件过程等与原文完全一致，不得添加或改写事实。\n"
                        if "夸张表述" in problems:
                            problem_details += "3. 夸张表述：请使用客观、克制、严谨的书面语，避免夸大其词或主观拔高事件价值，不使用“最顶级”“革命性突破”等无原文明确依据的绝对化表述。\n"

                        # 将上一轮的标题和摘要作为上下文显式提供给模型，便于精准修正
                        previous_output_block = ""
                        if title_cn or summary_cn:
                            previous_output_block = (
                                "\n【上一轮生成结果】\n"
                                f"title_cn：{title_cn if title_cn else '（空）'}\n"
                                f"summary_cn：{summary_cn if summary_cn else '（空）'}\n"
                            )

                        base_prompt = TWITTER_TITLE_SUMMARY_PROMPT + f"\n推文：{description}\n分类：{category}\n发布账号：{author}"

                        if problem_details:
                            # 有明确问题类型时，要求模型按问题清单逐条修正
                            full_prompt = (
                                f"{base_prompt}"
                                f"{previous_output_block}"
                                "\n【重要修正要求】上一轮生成的内容存在以下问题，请你逐条修正并重新生成 title_cn 和 summary_cn：\n"
                                f"{problem_details}"
                                "\n请仔细对照推文原文，确保本轮生成的内容客观、准确、无歧义，并且不再出现上述任何问题。"
                            )
                        else:
                            # 只有一段自然语言问题描述时，仍然显式给出上一轮结果，要求整体修正
                            full_prompt = (
                                f"{base_prompt}"
                                f"{previous_output_block}"
                                "\n注意：上一轮生成的内容存在以下问题描述，请根据该描述整体修正标题和摘要，重新生成 title_cn 和 summary_cn：\n"
                                f"{problems}\n"
                                "请确保本轮生成的内容严格贴合推文原文，不再出现上述问题。"
                            )
                    
                    logger.info(f"第 {idx} 行，第 {round_num} 轮生成")
                    
                    # 调用Qwen模型生成
                    response = call_qwen(full_prompt)
                    
                    if not response:
                        logger.warning(f"第 {idx} 行第 {round_num} 轮调用Qwen失败")
                        continue
                    
                    # 解析JSON响应
                    try:
                        response_clean = response.strip()
                        json_start = response_clean.find('{')
                        json_end = response_clean.rfind('}') + 1
                        
                        if json_start >= 0 and json_end > json_start:
                            json_str = response_clean[json_start:json_end]
                            result = json.loads(json_str)
                            
                            title_cn = result.get('title_cn', '')
                            summary_cn = result.get('summary_cn', '')
                            
                            if not title_cn or not summary_cn:
                                logger.warning(f"第 {idx} 行第 {round_num} 轮生成的内容不完整")
                                continue
                            
                            # 校验生成的内容
                            logger.info(f"第 {idx} 行第 {round_num} 轮开始校验")
                            
                            # 调试：记录校验前的参数值
                            logger.debug(f"校验参数 - author: {author[:50] if author else '(空)'}, description长度: {len(description) if description else 0}, category: {category}, title_cn长度: {len(title_cn) if title_cn else 0}, summary_cn长度: {len(summary_cn) if summary_cn else 0}")
                            
                            is_valid, problems = _check_title_summary(author, description, category, title_cn, summary_cn)
                            
                            if is_valid:
                                # 校验通过
                                result_df.at[idx, 'title_cn'] = title_cn
                                result_df.at[idx, 'summary_cn'] = summary_cn
                                logger.info(f"第 {idx} 行生成成功，第 {round_num} 轮通过校验")
                                break
                            else:
                                # 校验未通过，记录问题，准备下一轮
                                logger.warning(f"第 {idx} 行第 {round_num} 轮校验未通过，问题: {problems}")
                                if 'problems' not in result_df.columns:
                                    result_df['problems'] = ''
                                result_df.at[idx, 'problems'] = problems
                                
                                if round_num == max_rounds:
                                    # 最后一轮仍未通过，使用当前生成的内容（如果存在）
                                    if title_cn and summary_cn:
                                        result_df.at[idx, 'title_cn'] = title_cn
                                        result_df.at[idx, 'summary_cn'] = summary_cn
                                        logger.warning(f"第 {idx} 行经过 {max_rounds} 轮仍未完全通过校验，使用当前生成内容")
                                    else:
                                        logger.warning(f"第 {idx} 行经过 {max_rounds} 轮仍未完全通过校验，且生成内容为空")
                        else:
                            logger.warning(f"第 {idx} 行第 {round_num} 轮响应中未找到有效JSON")
                            
                    except json.JSONDecodeError as e:
                        logger.warning(f"第 {idx} 行第 {round_num} 轮JSON解析失败: {str(e)}")
                        continue
                        
                except Exception as e:
                    logger.error(f"第 {idx} 行第 {round_num} 轮生成时发生错误: {str(e)}")
                    continue
            
            if not is_valid and not title_cn:
                logger.warning(f"第 {idx} 行生成失败")
                
        except Exception as e:
            logger.error(f"处理第 {idx} 行时发生错误: {str(e)}")
            continue
    
    # 统计生成结果
    generated_count = len(result_df[(result_df['title_cn'] != '') & (result_df['summary_cn'] != '')])
    logger.info(f"标题和摘要凝练完成，成功生成 {generated_count}/{len(result_df)} 条")
    
    # 删除临时的problems列（如果存在）
    if 'problems' in result_df.columns:
        result_df = result_df.drop(columns=['problems'])
    
    return result_df

