"""
LLM工具模块
提供大语言模型的调用服务
"""
from typing import Optional, Tuple
import json
import uuid
import hmac
import hashlib
import base64
import datetime
import requests

from config.llms import (
    gemini_host,
    gemini_user,
    gemini_apikey,
    gemini_model_marker
)
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('llm_utils')

# API版本
API_VERSION = "v2.03"


def _get_simple_auth(source: str, secret_id: str, secret_key: str) -> Tuple[str, str]:
    """
    生成简单的HMAC认证签名
    
    Args:
        source: 签名水印值
        secret_id: 用户ID
        secret_key: API密钥
        
    Returns:
        tuple: (签名字符串, 日期时间字符串)
    """
    date_time = datetime.datetime.utcnow().strftime('%a, %d %b %Y %H:%M:%S GMT')
    auth = f'hmac id="{secret_id}", algorithm="hmac-sha1", headers="date source", signature="'
    sign_str = f"date: {date_time}\nsource: {source}"
    sign = hmac.new(secret_key.encode(), sign_str.encode(), hashlib.sha1).digest()
    sign = base64.b64encode(sign).decode()
    sign = auth + sign + '"'
    return sign, date_time


def call_gemini(prompt: str, max_retries: int = 3) -> Optional[str]:
    """
    调用Gemini模型生成响应
    
    Args:
        prompt: 输入的提示词
        max_retries: 最大重试次数，默认为3次
        
    Returns:
        str: 模型返回的响应文本，如果失败则返回None
    """
    if not prompt:
        logger.warning("提示词为空")
        print("[llm_utils] 提示词为空")
        return None
    
    if not gemini_user or not gemini_apikey:
        logger.error("Gemini API配置未完整，请在.env文件中设置GEMINI_USER和GEMINI_APIKEY")
        print("[llm_utils] Gemini API配置未完整，请在.env文件中设置GEMINI_USER和GEMINI_APIKEY")
        return None
    
    if not gemini_host:
        logger.error("Gemini Host未配置，请在.env文件中设置GEMINI_HOST")
        print("[llm_utils] Gemini Host未配置，请在.env文件中设置GEMINI_HOST")
        return None
    
    # 构建API URL
    base_url = f"{gemini_host}/api/v1/data_eval"
    
    for attempt in range(1, max_retries + 1):
        try:
            # 生成认证头
            source = 'xxxxxxx'  # 签名水印值
            sign, date_time = _get_simple_auth(source, gemini_user, gemini_apikey)
            headers = {
                'Apiversion': API_VERSION,
                'Authorization': sign,
                'Date': date_time,
                'Source': source,
                'Content-Type': 'application/json'
            }
            
            # 构建请求数据
            data = {
                "request_id": str(uuid.uuid4()),
                "model_marker": gemini_model_marker,
                "system": "",  # 系统提示词，可根据需要配置
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "value": prompt
                            }
                        ]
                    }
                ],
                "params": {
                    "generationConfig": {
                        "thinkingConfig": {
                            "include_thoughts": False,  # 不需要推理过程
                            "thinkingBudget": 1024
                        }
                    }
                },
                "timeout": 3600,
            }
            
            # 发送请求
            response = requests.post(
                url=base_url,
                headers=headers,
                json=data,
                timeout=3600
            )
            
            # 检查响应状态
            if response.status_code == 200:
                try:
                    result = response.json()
                    
                    # 检查响应格式
                    if result.get("code") == 0 and "answer" in result:
                        # 从answer数组中提取type为"text"的内容
                        answer_list = result.get("answer", [])
                        text_parts = []
                        
                        for item in answer_list:
                            if isinstance(item, dict) and item.get("type") == "text":
                                value = item.get("value", "")
                                if value:
                                    text_parts.append(value)
                        
                        if text_parts:
                            # 合并所有文本部分
                            text = "\n".join(text_parts)
                            # logger.info(f"成功获取Gemini响应，长度: {len(text)} 字符")
                            return text
                        else:
                            logger.warning("响应中未找到type为text的内容")
                            print("[llm_utils] 响应中未找到type为text的内容")
                    else:
                        error_msg = result.get("msg", "未知错误")
                        logger.warning(f"API返回错误: code={result.get('code')}, msg={error_msg}")
                        print(f"[llm_utils] API返回错误: {error_msg}")
                        
                except json.JSONDecodeError as e:
                    logger.error(f"解析响应JSON失败: {str(e)}")
                    print(f"[llm_utils] 解析响应JSON失败: {str(e)}")
            else:
                try:
                    error_detail = response.json() if response.text else {}
                    error_msg = error_detail.get("msg", response.text or "未知错误")
                except:
                    error_msg = response.text or "未知错误"
                
                logger.warning(
                    f"API调用失败，状态码: {response.status_code}，"
                    f"错误信息: {error_msg}"
                )
                print(f"[llm_utils] API调用失败，状态码: {response.status_code}")
                
        except requests.exceptions.Timeout:
            logger.error(f"第 {attempt} 次调用Gemini API超时")
            print(f"[llm_utils] 第 {attempt} 次调用Gemini API超时")
        except requests.exceptions.RequestException as e:
            logger.error(f"第 {attempt} 次调用Gemini API时发生网络异常: {str(e)}")
            print(f"[llm_utils] 第 {attempt} 次调用Gemini API时发生网络异常: {str(e)}")
        except Exception as e:
            logger.error(f"第 {attempt} 次调用Gemini API时发生异常: {str(e)}")
            print(f"[llm_utils] 第 {attempt} 次调用Gemini API时发生异常: {str(e)}")
            
        # 如果不是最后一次尝试，继续重试
        if attempt < max_retries:
            continue
    
    # 所有重试都失败
    logger.error(f"调用Gemini模型失败，已重试 {max_retries} 次")
    print(f"[llm_utils] 调用Gemini模型失败，已重试 {max_retries} 次")
    return None

