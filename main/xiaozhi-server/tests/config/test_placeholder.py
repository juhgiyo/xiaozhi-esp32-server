"""Placeholder detection must recognize every example value in the shipped configs."""
from pathlib import Path

import pytest
import yaml

from config.placeholder import is_placeholder

ROOT = Path(__file__).resolve().parents[2]
CREDENTIAL_KEYS = {
    "api_key", "access_token", "token", "appid", "app_id", "appkey", "secret",
    "secret_id", "secret_key", "api_secret", "access_key_id", "access_key_secret",
    "personal_access_token", "bot_id", "user_id", "group_id",
}
# Values that are not meant to be replaced, or that have their own format
NOT_PLACEHOLDERS = {"", "none", "ollama", "lm-studio", "ragflow-xxx", "mk-xxx"}


def _strings(node, key=None):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v, key)
    elif isinstance(node, str):
        yield key, node


@pytest.mark.parametrize("name", ["config.yaml", "config_from_api.yaml"])
def test_shipped_credentials_are_placeholders(name):
    config = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    credentials = [
        value
        for key, value in _strings(config)
        if key in CREDENTIAL_KEYS and value not in NOT_PLACEHOLDERS
    ]
    assert credentials
    assert [v for v in credentials if not is_placeholder(v)] == []


def test_shipped_addresses_are_placeholders():
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    assert is_placeholder(config["server"]["websocket"])
    assert is_placeholder(config["server"]["vision_explain"])
    assert is_placeholder(config["mcp_endpoint"])


@pytest.mark.parametrize(
    "value",
    [
        "你的api_key",
        "你的server.secret值",
        "你的接入点 websocket地址",
        "ws://你的ip或者域名:端口号/xiaozhi/v1/",
        "（选填）你的热词文件名称",
    ],
)
def test_old_chinese_placeholders_still_detected(value):
    assert is_placeholder(value)


@pytest.mark.parametrize(
    "value",
    [None, "", "sk-abcdef123456", "ws://192.168.1.5:8000/xiaozhi/v1/", "wss://notyour-host.com/", 123],
)
def test_real_values_are_not_placeholders(value):
    assert not is_placeholder(value)
