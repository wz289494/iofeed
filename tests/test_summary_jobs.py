import os

import pytest

from summary.summary import run_daily_summaries


@pytest.mark.integration
def test_summary_jobs_run_daily_summaries() -> None:
    """
    跑每日总结任务（Twitter / YouTube / arXiv），验证整体流程可执行。
    
    依赖外部服务/配置：
    - MySQL（twitter / youtube / arxiv 库）
    - DashScope/Qwen API Key（摘要阶段）
    """
    assert os.getenv("QWEN_API_KEY", "").strip(), "缺少环境变量 QWEN_API_KEY"

    ok = run_daily_summaries()
    assert ok is True

