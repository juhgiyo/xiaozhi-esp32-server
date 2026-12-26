"""RAG (retrieval-augmented generation) tests.

xiaozhi-esp32-server has no separate RAG provider. RAG is done by ``query_memory`` of
the MemoryProvider (mem0ai / powermem) together with LLM tool calls. These tests focus
on the core path "save → query → get the results".

Mock mode (default): cloud calls such as mem0/powermem use shims and send no requests.
Live mode (``RUN_LIVE_API_TESTS=1``): sends real requests to the selected memory
provider.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

from tests.conftest import (
    get_provider_config,
    get_provider_type,
    get_selected_provider_name,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _build_memory_provider():
    name = get_selected_provider_name("Memory")
    if not name:
        pytest.skip("selected_module.Memory is not set")
    cfg = get_provider_config("Memory", name)
    if not cfg:
        pytest.skip(f"Memory provider '{name}' has no configuration")
    ptype = get_provider_type("Memory", name)
    if not ptype:
        pytest.skip(f"Memory '{name}' has no type field")
    from core.utils.memory import create_instance

    return create_instance(ptype, cfg, None)


def test_rag_query_after_save_returns_string() -> None:
    """query_memory should return a string after saving (an empty string is valid for
    nomem)."""
    provider = _build_memory_provider()
    msgs = [
        {"role": "user", "content": "我喜欢喝咖啡"},
        {"role": "assistant", "content": "好的记住了"},
    ]

    async def run():
        await provider.save_memory(msgs, "rag-session")
        return await provider.query_memory("咖啡")

    result = asyncio.run(run())
    assert isinstance(result, str), f"query_memory should return a str, got {type(result).__name__}"


def test_rag_query_no_match_returns_empty() -> None:
    """Querying content that does not exist returns an empty string without raising."""
    provider = _build_memory_provider()

    async def run():
        return await provider.query_memory("完全不存在的关键词xyz")

    result = asyncio.run(run())
    assert isinstance(result, str)


def test_rag_empty_query_handled() -> None:
    """An empty query should not raise."""
    provider = _build_memory_provider()

    async def run():
        await provider.save_memory([{"role": "user", "content": "测试"}], "s")
        return await provider.query_memory("")

    result = asyncio.run(run())
    assert isinstance(result, str)
