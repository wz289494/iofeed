import os

import pytest

from core.arxiv_core import run_arxiv_core


@pytest.mark.integration
def test_arxiv_crawler_full_chain() -> None:
    """
    跑 arXiv 全链路（与调度器一致）：
    init db -> crawl -> parse -> augment(LLM) -> validate -> save -> end

    依赖外部服务/配置：
    - MySQL（arxiv库）
    - DashScope/Qwen API Key（增强阶段）
    """
    assert os.getenv("QWEN_API_KEY", "").strip(), "缺少环境变量 QWEN_API_KEY"

    ok = run_arxiv_core()
    assert ok is True

