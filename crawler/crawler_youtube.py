"""
YouTube爬虫模块
通过YouTube Data API v3获取YouTube频道的数据
"""
from typing import Optional, Dict, Any, List, Tuple
import googleapiclient.discovery
import googleapiclient.errors

from config.settings import youtube_api_key
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('crawler_youtube')


def get_youtube_service(api_key: str):
    """
    创建并返回 YouTube Data API 服务对象
    
    Args:
        api_key: YouTube Data API 密钥
        
    Returns:
        YouTube API 服务对象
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


def get_channel_id_by_username(youtube, username: str) -> Tuple[Optional[str], Optional[str]]:
    """
    通过频道用户名/Handle获取频道ID
    支持多种查找方式：
    1. 首先尝试 forHandle（YouTube的新handle系统，@username）
    2. 如果失败，尝试 forUsername（旧系统）
    3. 如果还是失败，尝试通过搜索API查找
    
    Args:
        youtube: YouTube API 服务对象
        username: 频道用户名或handle（可以包含@符号）
        
    Returns:
        tuple: (频道ID, 错误信息)，如果失败则返回 (None, 错误信息)
    """
    # 移除@符号（如果存在）
    username_clean = username.lstrip('@')
    handle = username_clean  # handle不需要@符号
    
    try:
        # 方法1: 尝试使用 forHandle（YouTube的新handle系统）
        try:
            request = youtube.channels().list(
                part="id",
                forHandle=handle
            )
            response = request.execute()
            
            if response.get('items'):
                channel_id = response['items'][0]['id']
                logger.info(f"通过 handle '{handle}' 找到频道ID: {channel_id}")
                return channel_id, None
        except googleapiclient.errors.HttpError as e:
            # forHandle可能不支持，继续尝试其他方法
            logger.debug(f"forHandle方法失败: {e}，尝试其他方法")
        except Exception as e:
            logger.debug(f"forHandle方法异常: {e}，尝试其他方法")
        
        # 方法2: 尝试使用 forUsername（旧系统）
        try:
            request = youtube.channels().list(
                part="id",
                forUsername=username_clean
            )
            response = request.execute()
            
            if response.get('items'):
                channel_id = response['items'][0]['id']
                logger.info(f"通过用户名 '{username_clean}' 找到频道ID: {channel_id}")
                return channel_id, None
        except googleapiclient.errors.HttpError as e:
            logger.debug(f"forUsername方法失败: {e}，尝试搜索方法")
        except Exception as e:
            logger.debug(f"forUsername方法异常: {e}，尝试搜索方法")
        
        # 方法3: 通过搜索API查找（使用handle作为搜索词）
        try:
            # 构建搜索查询：使用 @handle 格式
            search_query = f"@{handle}"
            request = youtube.search().list(
                part="snippet",
                q=search_query,
                type="channel",
                maxResults=1
            )
            response = request.execute()
            
            if response.get('items'):
                channel_id = response['items'][0]['id']['channelId']
                # 验证找到的频道是否正确（通过检查snippet中的customUrl或title）
                snippet = response['items'][0]['snippet']
                found_title = snippet.get('title', '').lower()
                found_custom_url = snippet.get('customUrl', '').lower()
                
                # 检查是否匹配（允许部分匹配）
                if (handle.lower() in found_title or 
                    handle.lower() in found_custom_url or
                    f"@{handle.lower()}" in found_custom_url):
                    logger.info(f"通过搜索找到频道ID: {channel_id} (标题: {found_title})")
                    return channel_id, None
                else:
                    logger.warning(f"搜索到频道但名称不匹配: {found_title}, 期望: {handle}")
        except googleapiclient.errors.HttpError as e:
            logger.debug(f"搜索方法失败: {e}")
        except Exception as e:
            logger.debug(f"搜索方法异常: {e}")
        
        # 所有方法都失败
        return None, f"未找到用户名/Handle '{username}' 对应的频道（已尝试 forHandle、forUsername 和搜索方法）"
        
    except Exception as e:
        error_msg = f"未知错误: {str(e)}"
        logger.error(error_msg)
        return None, error_msg


def get_channel_videos(youtube, channel_id: str, max_results: int = 5) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    """
    获取频道的最新视频列表
    
    Args:
        youtube: YouTube API 服务对象
        channel_id: 频道ID
        max_results: 最大返回视频数量
        
    Returns:
        tuple: (视频列表, 错误信息)，如果失败则返回 (None, 错误信息)
    """
    try:
        # 首先获取上传视频的播放列表ID
        request = youtube.channels().list(
            part="contentDetails",
            id=channel_id
        )
        response = request.execute()
        
        if not response.get('items'):
            return None, "未找到该频道"
        
        upload_playlist_id = response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        
        # 获取播放列表中的视频
        videos = []
        next_page_token = None
        
        while len(videos) < max_results:
            request = youtube.playlistItems().list(
                part="snippet,contentDetails",
                playlistId=upload_playlist_id,
                maxResults=min(50, max_results - len(videos)),
                pageToken=next_page_token
            )
            response = request.execute()
            
            for item in response.get('items', []):
                video = {
                    'video_id': item['contentDetails']['videoId'],
                    'title': item['snippet']['title'],
                    'description': item['snippet'].get('description', ''),
                    'published_at': item['contentDetails'].get('videoPublishedAt', item['snippet'].get('publishedAt', '')),
                    'channel_title': item['snippet'].get('channelTitle', '')
                }
                videos.append(video)
            
            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break
        
        return videos, None
        
    except googleapiclient.errors.HttpError as e:
        error_msg = f"API 请求错误: {e}"
        logger.error(error_msg)
        return None, error_msg
    except Exception as e:
        error_msg = f"未知错误: {str(e)}"
        logger.error(error_msg)
        return None, error_msg


def _is_channel_id(identifier: str) -> bool:
    """
    判断给定的字符串是否是频道ID
    
    YouTube频道ID的标准格式：
    - 以 UC 开头的24个字符（最常见）
    - 以 HC 开头的24个字符（某些特殊频道）
    - 其他已知前缀的24个字符
    
    Args:
        identifier: 待判断的字符串
        
    Returns:
        bool: 如果是频道ID格式则返回True
    """
    if not identifier:
        return False
    
    # YouTube频道ID必须是24个字符
    if len(identifier) != 24:
        return False
    
    # 必须是字母数字组合
    if not identifier.isalnum():
        return False
    
    # 通常以 UC 或 HC 开头（最常见）
    # 但为了兼容性，只要符合24个字符的字母数字组合就认为是频道ID
    # 这样可以支持其他可能的频道ID格式
    
    # 额外检查：如果包含小写字母，很可能是用户名而不是频道ID
    # 频道ID通常都是大写字母和数字
    if identifier.islower():
        return False
    
    # 如果以已知的频道ID前缀开头，肯定是频道ID
    known_prefixes = ['UC', 'HC', 'PL']  # UC=频道, HC=频道(旧格式), PL=播放列表
    if any(identifier.startswith(prefix) for prefix in known_prefixes):
        return True
    
    # 如果全是数字或包含数字，且长度是24，可能是频道ID
    # 但为了安全，只接受以大写字母开头的
    if identifier[0].isupper() and any(c.isdigit() for c in identifier):
        return True
    
    # 其他情况：如果全是数字，可能是频道ID（虽然不常见）
    if identifier.isdigit():
        return True
    
    return False


def crawl_youtube_user(
    username: str,
    max_results: int = 5
) -> Optional[Dict[str, Any]]:
    """
    爬取指定YouTube用户/频道的数据
    
    Args:
        username: YouTube用户名、handle或频道ID（可以包含@符号，函数会自动处理）
        max_results: 最大返回视频数量
        
    Returns:
        dict: 形如 {"channel_title": str, "videos": [...]} 的字典，如果失败则返回None
    """
    if not youtube_api_key:
        logger.error("YouTube API Key未配置，请在.env文件中设置YOUTUBE_API_KEY")
        return None
    
    try:
        # 创建YouTube服务
        youtube = get_youtube_service(youtube_api_key)
        if not youtube:
            return None
        
        # 移除@符号
        identifier = username.lstrip('@')
        
        # 判断是否是频道ID
        if _is_channel_id(identifier):
            # 直接使用频道ID
            channel_id = identifier
            logger.info(f"检测到频道ID格式，直接使用: {channel_id}")
        else:
            # 尝试通过用户名/handle获取频道ID
            channel_id, error = get_channel_id_by_username(youtube, username)
            if error:
                logger.warning(f"获取频道ID失败: {error}")
                return None
        
        # 获取频道视频
        videos, error = get_channel_videos(youtube, channel_id, max_results)
        if error:
            logger.warning(f"获取视频列表失败: {error}")
            return None
        
        if not videos:
            logger.info(f"用户 {username} 最近没有视频")
            return None
        
        # 获取频道标题（从第一个视频中获取）
        channel_title = videos[0].get('channel_title', username.lstrip('@')) if videos else username.lstrip('@')
        
        return {
            "channel_title": channel_title,
            "videos": videos
        }
        
    except Exception as e:
        logger.error(f"请求YouTube用户 {username} 时发生异常: {str(e)}")
        return None
