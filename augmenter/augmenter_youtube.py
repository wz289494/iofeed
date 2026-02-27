"""
YouTube数据增强模块
提供YouTube数据的各种增强处理功能
"""
import json
import time
import re
import html
from typing import Optional, Tuple
from urllib.parse import quote, urlparse, parse_qs
import pandas as pd
import requests
import googleapiclient.discovery
import googleapiclient.errors
from supadata import Supadata, SupadataError

from config.prompt.youtube_noise import YOUTUBE_NOISE_PROMPT
from config.prompt.youtube_outline import YOUTUBE_OUTLINE_PROMPT
from config.prompt.youtube_summary import YOUTUBE_SUMMARY_PROMPT
from config.prompt.youtube_translate import YOUTUBE_TRANSLATE_PROMPT
from config.settings import supadata_api_key
from utils.llm import call_gemini
from utils.logger import get_logger
from utils.noise_manager import load_youtube_noise_ids, update_youtube_noise_ids


# 初始化日志记录器
logger = get_logger('augmenter_youtube')


def _extract_summary_from_sum_tags(raw: str) -> str:
    """
    从模型输出中提取两个 -sum 标签之间的摘要内容。

    Args:
        raw: 模型原始输出

    Returns:
        str: 提取的摘要正文，若未找到有效标签则返回空字符串
    """
    if not raw or not isinstance(raw, str):
        return ''
    tag = '-sum'
    i = raw.find(tag)
    if i == -1:
        return ''
    j = raw.find(tag, i + len(tag))
    if j == -1:
        return ''
    return raw[i + len(tag) : j].strip()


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


def _extract_video_id_from_link(link: str) -> Optional[str]:
    """
    从YouTube链接中提取视频ID
    
    Args:
        link: YouTube视频链接，例如: https://www.youtube.com/watch?v=VIDEO_ID
        
    Returns:
        str: 视频ID，如果提取失败则返回None
    """
    if not link:
        return None
    
    try:
        # 处理各种YouTube链接格式
        # https://www.youtube.com/watch?v=VIDEO_ID
        # https://youtu.be/VIDEO_ID
        # https://www.youtube.com/embed/VIDEO_ID
        
        # 方法1: 从 watch?v= 提取
        match = re.search(r'(?:watch\?v=|youtu\.be/|embed/)([a-zA-Z0-9_-]{11})', link)
        if match:
            return match.group(1)
        
        # 方法2: 使用urlparse解析
        parsed = urlparse(link)
        if parsed.hostname and ('youtube.com' in parsed.hostname or 'youtu.be' in parsed.hostname):
            if 'youtu.be' in parsed.hostname:
                # https://youtu.be/VIDEO_ID
                video_id = parsed.path.lstrip('/')
                if len(video_id) == 11:
                    return video_id
            else:
                # https://www.youtube.com/watch?v=VIDEO_ID
                query_params = parse_qs(parsed.query)
                if 'v' in query_params:
                    return query_params['v'][0]
        
        return None
    except Exception as e:
        logger.warning(f"提取视频ID失败: {link}, 错误: {str(e)}")
        return None


def _get_youtube_service(api_key: str):
    """
    创建并返回 YouTube Data API 服务对象
    
    Args:
        api_key: YouTube Data API 密钥
        
    Returns:
        YouTube API 服务对象，如果失败则返回None
    """
    try:
        youtube = googleapiclient.discovery.build(
            "youtube",
            "v3",
            developerKey=api_key,
            cache_discovery=False
        )
        return youtube
    except Exception as e:
        logger.error(f"创建YouTube服务对象失败: {str(e)}")
        return None


def _get_subtitle_with_supadata(link: str) -> Tuple[Optional[str], Optional[str]]:
    """
    使用Supadata获取YouTube视频字幕
    
    Args:
        link: YouTube视频链接
        
    Returns:
        tuple: (字幕文本, 错误信息)，如果失败则返回 (None, 错误信息)
    """
    if not supadata_api_key:
        return None, "Supadata API Key未配置，请在.env文件中设置SUPADATA_API_KEY"
    
    try:
        # 初始化Supadata客户端
        supadata = Supadata(api_key=supadata_api_key)
        
        # 获取字幕
        transcript = supadata.transcript(
            url=link,
            lang="en",  # 优先获取英语字幕
            text=True,  # 返回纯文本而不是带时间戳的块
            mode="auto"  # 自动模式：native -> auto -> generate
        )
        
        # 提取字幕内容
        if hasattr(transcript, 'content'):
            subtitle_text = transcript.content
        elif isinstance(transcript, str):
            subtitle_text = transcript
        else:
            subtitle_text = str(transcript)
        
        if not subtitle_text:
            return None, "字幕内容为空"
        
        # 解码HTML实体（可能需要多次解码，处理双重编码的情况，如 &amp;#39; -> &#39; -> '）
        # 最多解码3次，避免无限循环
        for _ in range(3):
            decoded = html.unescape(subtitle_text)
            if decoded == subtitle_text:
                break
            subtitle_text = decoded
        
        # 清理多余的空白字符（保留换行，但合并多个空格）
        subtitle_text = re.sub(r'[ \t]+', ' ', subtitle_text)  # 合并空格和制表符
        subtitle_text = re.sub(r'\n\s*\n', '\n\n', subtitle_text)  # 合并多个空行
        subtitle_text = subtitle_text.strip()
        
        return subtitle_text, None
        
    except SupadataError as e:
        return None, f"Supadata API错误: {str(e)}"
    except Exception as e:
        return None, f"获取字幕时发生错误: {str(e)}"


def add_subtitle(df: pd.DataFrame) -> pd.DataFrame:
    """
    获取英文字幕：根据 link 列使用 Supadata 获取字幕。
    每条视频最多尝试 3 次，失败后间隔 3 秒重试；每条之间间隔 3 秒；优先提取 en，无 en 则该行 subtitle 为空。

    Args:
        df: 输入的 DataFrame，必须包含 link 列

    Returns:
        pd.DataFrame: 新增 subtitle 列的 DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()

    if 'link' not in df.columns:
        logger.error("DataFrame中缺少link列")
        return pd.DataFrame()

    result_df = df.copy()
    result_df['subtitle'] = ''

    # 如果未配置Supadata API Key，则跳过字幕获取
    if not supadata_api_key:
        logger.warning("Supadata API Key未配置，请在.env文件中设置SUPADATA_API_KEY，跳过字幕获取")
        return result_df

    max_retries = 3  # 每条视频字幕最多尝试 3 次
    retry_delay = 3  # 重试间隔（秒）

    for idx, row in result_df.iterrows():
        link = row.get('link')
        if pd.isna(link) or not str(link).strip():
            logger.warning(f"第 {idx} 行 link 为空，跳过")
            time.sleep(retry_delay)
            continue

        link = str(link).strip()
        subtitle_text = None

        for attempt in range(1, max_retries + 1):
            try:
                subtitle_text, error = _get_subtitle_with_supadata(link)
                if error:
                    if attempt < max_retries:
                        logger.warning(f"第 {idx} 行获取字幕失败（第 {attempt}/{max_retries} 次）: {error}，{retry_delay} 秒后重试")
                        time.sleep(retry_delay)
                    else:
                        logger.warning(f"第 {idx} 行获取字幕失败（已重试 {max_retries} 次）: {error}")
                    continue
                if not subtitle_text:
                    if attempt < max_retries:
                        logger.warning(f"第 {idx} 行字幕内容为空（第 {attempt}/{max_retries} 次），{retry_delay} 秒后重试")
                        time.sleep(retry_delay)
                    else:
                        logger.info(f"第 {idx} 行字幕内容为空")
                    continue
                break
            except SupadataError as e:
                last_error = str(e)
                if attempt < max_retries:
                    logger.warning(f"第 {idx} 行 Supadata API 错误（第 {attempt}/{max_retries} 次）: {e}，{retry_delay} 秒后重试")
                    time.sleep(retry_delay)
                else:
                    logger.warning(f"第 {idx} 行 Supadata API 错误（已重试 {max_retries} 次）: {e}")
            except Exception as e:
                last_error = str(e)
                if attempt < max_retries:
                    logger.warning(f"第 {idx} 行获取字幕异常（第 {attempt}/{max_retries} 次）: {e}，{retry_delay} 秒后重试")
                    time.sleep(retry_delay)
                else:
                    logger.error(f"第 {idx} 行获取字幕时发生错误（已重试 {max_retries} 次）: {e}")

        if subtitle_text:
            result_df.at[idx, 'subtitle'] = subtitle_text
            logger.info(f"第 {idx} 行获取英文字幕成功，长度: {len(subtitle_text)} 字符")

        time.sleep(retry_delay)  # 每条视频之间间隔

    success_count = (result_df['subtitle'] != '').sum()
    logger.info(f"字幕获取完成，成功 {success_count}/{len(result_df)} 条")

    return result_df


def add_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    根据 subtitle 列生成大纲与完整摘要，新增 summary 列。

    流程：先按提示词生成两级大纲（### / ####），再按 outline + subtitle 生成
    结构化摘要；摘要输出包裹在两个 -sum 标签内，解析后写入 summary。

    Args:
        df: 输入的 DataFrame，必须包含 subtitle 列

    Returns:
        pd.DataFrame: 新增 summary 列的 DataFrame
    """
    if df is None or df.empty:
        logger.warning("输入的DataFrame为空")
        return pd.DataFrame()

    if 'subtitle' not in df.columns:
        logger.error("DataFrame中缺少subtitle列")
        return pd.DataFrame()

    result_df = df.copy()
    result_df['summary'] = ''

    for idx, row in result_df.iterrows():
        subtitle = row.get('subtitle')
        if pd.isna(subtitle) or not str(subtitle).strip():
            logger.warning(f"第 {idx} 行 subtitle 为空，跳过")
            continue

        subtitle = str(subtitle).strip()

        try:
            # 1. 生成大纲
            outline_prompt = YOUTUBE_OUTLINE_PROMPT + subtitle
            outline_resp = call_gemini(outline_prompt)
            if not outline_resp:
                logger.warning(f"第 {idx} 行大纲生成调用 Qwen 失败，跳过")
                continue

            outline = outline_resp.strip()
            if not outline:
                logger.warning(f"第 {idx} 行大纲为空，跳过")
                continue

            # 2. 根据 outline + subtitle 生成摘要
            summary_prompt = YOUTUBE_SUMMARY_PROMPT.format(outline=outline, text=subtitle)
            summary_resp = call_gemini(summary_prompt)
            if not summary_resp:
                logger.warning(f"第 {idx} 行摘要生成调用 Qwen 失败，跳过")
                continue

            # 3. 解析 -sum 标签内的内容
            summary_text = _extract_summary_from_sum_tags(summary_resp)
            if summary_text:
                result_df.at[idx, 'summary'] = summary_text
                logger.info(f"第 {idx} 行摘要生成成功")
            else:
                logger.warning(f"第 {idx} 行未解析到 -sum 标签内摘要，跳过")

        except Exception as e:
            logger.error(f"第 {idx} 行 add_summary 处理时发生错误: {str(e)}")
            continue

    success_count = (result_df['summary'] != '').sum()
    logger.info(f"摘要生成完成，成功 {success_count}/{len(result_df)} 条")

    return result_df
