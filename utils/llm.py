"""
LLM工具模块
提供大语言模型的调用服务
"""
from typing import Optional
import dashscope
from dashscope import Generation

from config.llms import qwen_model, qwen_api_key
from utils.logger import get_logger


# 初始化日志记录器
logger = get_logger('llm_utils')


def call_qwen(prompt: str, max_retries: int = 3) -> Optional[str]:
    """
    调用Qwen模型生成响应
    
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
    
    if not qwen_api_key:
        logger.error("Qwen API Key未配置，请在.env文件中设置QWEN_API_KEY")
        print("[llm_utils] Qwen API Key未配置，请在.env文件中设置QWEN_API_KEY")
        return None
    
    # 设置API Key
    dashscope.api_key = qwen_api_key
    
    logger.info(f"开始调用Qwen模型: {qwen_model}")
    print(f"[llm_utils] 开始调用Qwen模型: {qwen_model}")
    logger.info(f"提示词长度: {len(prompt)} 字符")
    print(f"[llm_utils] 提示词长度: {len(prompt)} 字符")
    
    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"第 {attempt} 次尝试调用API")
            print(f"[llm_utils] 第 {attempt} 次尝试调用API")
            
            # 调用Qwen API
            response = Generation.call(
                model=qwen_model,
                prompt=prompt
            )
            
            # 检查响应状态
            if response.status_code == 200:
                # 提取响应文本
                if hasattr(response, 'output') and response.output:
                    if hasattr(response.output, 'text'):
                        text = response.output.text
                        logger.info(f"成功获取Qwen响应，长度: {len(text)} 字符")
                        print(f"[llm_utils] 成功获取Qwen响应，长度: {len(text)} 字符")
                        return text
                    elif hasattr(response.output, 'choices') and response.output.choices:
                        # 兼容message格式
                        text = response.output.choices[0].message.content
                        logger.info(f"成功获取Qwen响应，长度: {len(text)} 字符")
                        print(f"[llm_utils] 成功获取Qwen响应，长度: {len(text)} 字符")
                        return text
                    else:
                        logger.warning("响应中未找到text或choices")
                        print("[llm_utils] 响应中未找到text或choices")
                else:
                    logger.warning("响应中未找到output")
                    print("[llm_utils] 响应中未找到output")
            else:
                logger.warning(
                    f"API调用失败，状态码: {response.status_code}，"
                    f"错误信息: {response.message if hasattr(response, 'message') else '未知错误'}"
                )
                print(f"[llm_utils] API调用失败，状态码: {response.status_code}")
                
        except Exception as e:
            logger.error(f"第 {attempt} 次调用Qwen API时发生异常: {str(e)}")
            print(f"[llm_utils] 第 {attempt} 次调用Qwen API时发生异常: {str(e)}")
            
            # 如果不是最后一次尝试，继续重试
            if attempt < max_retries:
                logger.info(f"等待后重试...")
                print(f"[llm_utils] 等待后重试...")
                continue
    
    # 所有重试都失败
    logger.error(f"调用Qwen模型失败，已重试 {max_retries} 次")
    print(f"[llm_utils] 调用Qwen模型失败，已重试 {max_retries} 次")
    return None

