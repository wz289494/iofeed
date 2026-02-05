from __future__ import annotations

import time
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from apis.app import app
from config.settings import api_signature_secret
from utils.signature import generate_signature


def _signature_headers(secret: str) -> dict[str, str]:
    ts = int(time.time())
    sig = generate_signature(ts, secret)
    return {
        "X-Timestamp": str(ts),
        "X-Signature": sig,
        "Content-Type": "application/json",
    }


@pytest.mark.integration
def test_data_api_home_returns_payload() -> None:
    """
    模拟前端请求 /home，校验能返回数据结构（即使为空数组也算通过）。
    注意：该接口默认走签名中间件与限流中间件。
    """
    client = TestClient(app)
    headers = _signature_headers(api_signature_secret)

    resp = client.get("/home", headers=headers)
    assert resp.status_code == 200

    payload = resp.json()
    # /home 返回的是“直接数据格式”：{twitter:[], youtube:[], arxiv:[]}
    assert isinstance(payload, dict)
    assert "twitter" in payload
    assert "youtube" in payload
    assert "arxiv" in payload


@pytest.mark.integration
def test_data_api_getdata_returns_wrapped_payload() -> None:
    """
    模拟前端请求 /getdata?date=MMDD，校验能返回包装格式：
    { code, msg, data: { twitter, youtube, arxiv } }
    """
    client = TestClient(app)
    headers = _signature_headers(api_signature_secret)
    mmdd = datetime.now().strftime("%m%d")

    resp = client.get(f"/getdata?date={mmdd}", headers=headers)
    # 如果数据库没数据，也应该是 200（返回空数组）
    assert resp.status_code == 200

    payload = resp.json()
    assert isinstance(payload, dict)
    assert payload.get("code") == 200
    assert "data" in payload and isinstance(payload["data"], dict)
    assert "twitter" in payload["data"]
    assert "youtube" in payload["data"]
    assert "arxiv" in payload["data"]

