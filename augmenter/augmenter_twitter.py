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
from utils.llm import call_gemini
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
    
    # 加载历史噪音ID（仅保留最近7天内记录）
    historical_noise_ids = load_noise_ids()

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
            
            # 拼接提示词和推文内容
            full_prompt = TWITTER_NOISE_PROMPT + description
                        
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
        update_noise_ids(current_noise_ids)
    except Exception as e:
        logger.warning(f"更新噪音ID记录失败: {str(e)}")
    
    # 根据索引筛选非噪音数据
    if non_noise_indices:
        filtered_df = df.loc[non_noise_indices].copy()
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
                        
            # 调用Qwen模型打分
            response = call_gemini(full_prompt)
            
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
                        
            # 调用Qwen模型判断
            response = call_gemini(full_prompt)
            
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
    return result_df


def _check_title_summary(author: str, description: str, category: str, title_cn: str, summary_cn: str) -> tuple[bool, str]:
    """校验生成的标题和摘要是否存在问题"""
    # 统一格式化字段（空值转"（空）"）
    fmt = lambda x: str(x) if (x and not pd.isna(x)) else "（空）"
    fields = {
        "author": fmt(author),
        "description": fmt(description),
        "category": fmt(category),
        "title_cn": fmt(title_cn),
        "summary_cn": fmt(summary_cn)
    }

    # 【修正后的替换逻辑】精准匹配模板中的字段行
    check_prompt = TWITTER_TITLE_SUMMARY_CHECK_PROMPT
    for key, val in fields.items():
        # 匹配 "字段名：\n" 并替换为 "字段名：值\n"
        target_str = f"{key}：\n"
        replace_str = f"{key}：{val}\n"
        check_prompt = check_prompt.replace(target_str, replace_str)

    # 调用模型并解析结果
    response = call_gemini(check_prompt)
    if not response:
        logger.warning("校验调用Qwen失败")
        return False, "校验失败"

    # 内联JSON解析逻辑
    try:
        resp_clean = response.strip()
        json_start, json_end = resp_clean.find('{'), resp_clean.rfind('}') + 1
        if json_start >= 0 and json_end > json_start:
            result = json.loads(resp_clean[json_start:json_end])
            return result.get('is_valid', False), result.get('problems', '未知问题')
        logger.warning("校验响应无有效JSON")
        return False, "JSON解析失败"
    except (json.JSONDecodeError, Exception) as e:
        logger.warning(f"校验解析失败: {str(e)}")
        return False, "JSON解析失败"

def add_title_summary(df: pd.DataFrame) -> pd.DataFrame:
    """添加标题和摘要：生成+校验，最多3轮重试"""
    # 输入校验
    if df is None or df.empty:
        logger.warning("输入DataFrame为空")
        return pd.DataFrame()

    required_cols = ['author', 'description', 'category']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        logger.error(f"缺少必要列: {missing_cols}")
        print(f"[augmenter_twitter] 缺少必要列: {missing_cols}")
        return pd.DataFrame()

    # 初始化结果
    result_df = df.copy()
    result_df[['title_cn', 'summary_cn']] = ''
    total = len(result_df)

    # 遍历处理每行
    for row_idx, (idx, row) in enumerate(result_df.iterrows(), 1):
        author, desc, cate = str(row['author']) if pd.notna(row['author']) else '', \
                             str(row['description']) if pd.notna(row['description']) else '', \
                             str(row['category']) if pd.notna(row['category']) else ''
        
        if not desc:
            logger.warning(f"第 {idx} 行描述为空，跳过")
            continue

        title, summary, is_valid, problems = '', '', False, ''

        # 最多3轮生成校验
        for round_num in range(1, 4):
            try:
                # 构建生成提示词
                base_prompt = f"{TWITTER_TITLE_SUMMARY_PROMPT}\n推文：{desc}\n分类：{cate}\n发布账号：{author}"
                if round_num > 1 and problems:
                    prev_info = f"\n【此前结果】\ntitle_cn：{title}\nsummary_cn：{summary}\n"
                    fix_info = f"\n【出现的问题及修改意见】{problems}\n严格按照反馈意见进行修改"
                    full_prompt = base_prompt + prev_info + fix_info
                else:
                    full_prompt = base_prompt

                # 调用模型生成
                resp = call_gemini(full_prompt)
                if not resp:
                    logger.warning(f"第 {idx} 行第 {round_num} 轮调用失败")
                    continue

                # 解析生成结果
                try:
                    resp_clean = resp.strip()
                    j_start, j_end = resp_clean.find('{'), resp_clean.rfind('}') + 1
                    if j_start >= 0 and j_end > j_start:
                        gen_res = json.loads(resp_clean[j_start:j_end])
                        title, summary = gen_res.get('title_cn', ''), gen_res.get('summary_cn', '')
                    else:
                        logger.warning(f"第 {idx} 行第 {round_num} 轮无有效JSON")
                        continue
                except json.JSONDecodeError as e:
                    logger.warning(f"第 {idx} 行第 {round_num} 轮解析失败: {str(e)}")
                    continue

                if not title or not summary:
                    logger.warning(f"第 {idx} 行第 {round_num} 轮内容不完整")
                    continue

                # 校验生成结果
                is_valid, problems = _check_title_summary(author, desc, cate, title, summary)
                if is_valid:
                    result_df.at[idx, 'title_cn'], result_df.at[idx, 'summary_cn'] = title, summary
                    logger.info(f"第 {idx} 行第 {round_num} 轮校验通过")
                    break
                else:
                    logger.warning(f"第 {idx} 行第 {round_num} 轮校验失败：{problems}")
                    # 最后一轮失败则保存当前结果
                    if round_num == 3:
                        result_df.at[idx, 'title_cn'], result_df.at[idx, 'summary_cn'] = title, summary

            except Exception as e:
                logger.error(f"第 {idx} 行第 {round_num} 轮异常: {str(e)}")
                continue

    # 统计结果
    success = len(result_df[(result_df['title_cn'] != '') & (result_df['summary_cn'] != '')])
    return result_df