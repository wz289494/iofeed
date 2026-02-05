import os

import pytest

from core.youtube_core import run_youtube_core


@pytest.mark.integration
def test_youtube_crawler_full_chain() -> None:
    """
    跑 YouTube 全链路（与调度器一致）：
    init db -> crawl -> parse -> augment(LLM) -> validate -> save -> end

    依赖外部服务/配置：
    - MySQL（youtube库）
    - RSSHub（YouTube）
    - DashScope/Qwen API Key（增强阶段）
    - （可选）字幕服务：YOUTUBE_SUBTITLE_SERVICE_URL
    """
    assert os.getenv("RSSHUB_IP_YOUTUBE", "").strip(), "缺少环境变量 RSSHUB_IP_YOUTUBE"
    assert os.getenv("QWEN_API_KEY", "").strip(), "缺少环境变量 QWEN_API_KEY"

    ok = run_youtube_core()
    assert ok is True

