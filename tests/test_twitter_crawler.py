import os

import pytest

from core.twitter_core import run_twitter_core


@pytest.mark.integration
def test_twitter_crawler_full_chain() -> None:
    """
    跑 Twitter 全链路（与调度器一致）：
    init db -> crawl -> parse -> augment(LLM) -> validate -> save -> end

    依赖外部服务/配置：
    - MySQL（twitter库）
    - RSSHub（Twitter）
    - DashScope/Qwen API Key（增强阶段）
    """
    # 明确提示：如果用户只想跑“爬虫+解析”，应另写更轻量的单元测试
    assert os.getenv("RSSHUB_IP_TWITTER", "").strip(), "缺少环境变量 RSSHUB_IP_TWITTER"
    assert os.getenv("QWEN_API_KEY", "").strip(), "缺少环境变量 QWEN_API_KEY"

    ok = run_twitter_core()
    assert ok is True

