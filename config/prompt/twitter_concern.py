"""
Twitter领域匹配提示词
用于判断推文是否匹配用户关心的领域标签
"""
from config.settings import concern


def get_twitter_concern_prompt() -> str:
    """
    获取Twitter领域匹配提示词
    
    Returns:
        str: 包含关心领域标签的提示词
    """
    # 解析concern字符串，转换为列表
    concern_list = [tag.strip() for tag in concern.split('|') if tag.strip()]
    
    # 构建标签列表字符串
    concern_tags = '\n'.join([f"    - {tag}" for tag in concern_list])
    
    prompt = f"""
    定位：你是专为AI从业者服务的「领域标签匹配助手」
    任务：阅读用户给出的Twitter推文和指定关心领域标签列表，判断推文内容是否与标签精准匹配，输出合法JSON，禁止任何多余解释
    工作规则：
    1.  用户关心的标签包括：
    {concern_tags}
    2.  判断推文内容是否与上述任一标签精准匹配
    3.  如果匹配，输出对应的标签名称；如果不匹配任何标签，输出"无"
    输出json模板（单选）：{{"concern":"标签|无"}}
    推文：
    """
    
    return prompt
