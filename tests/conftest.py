import os
from typing import Final

import pytest


INTEGRATION_ENV_FLAG: Final[str] = "RUN_INTEGRATION"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--integration",
        action="store_true",
        default=False,
        help="Run integration tests that require external services (MySQL/Redis/RSSHub/LLM).",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "integration: marks tests as integration (deselect by default)")


def _integration_enabled(config: pytest.Config) -> bool:
    if config.getoption("--integration"):
        return True
    return os.getenv(INTEGRATION_ENV_FLAG, "").strip() in {"1", "true", "True", "YES", "yes"}


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """
    默认跳过 integration 测试，避免开发机没配外部服务时跑挂。
    启用方式：
    - 设置环境变量 RUN_INTEGRATION=1
    - 或 pytest --integration
    """
    if _integration_enabled(config):
        return

    skip_integration = pytest.mark.skip(
        reason="integration test skipped (set RUN_INTEGRATION=1 or run pytest --integration)"
    )
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip_integration)

