"""Memory tests.

Mock mode (default): creates the real provider from the configuration in
data/.config.yaml. External SDK calls (mem0ai / powermem clients) use shims and send no
real requests.
Live mode (``RUN_LIVE_API_TESTS=1``): calls the real Memory provider.

Interface (core/providers/memory/base.py):
    async save_memory(msgs, session_id=None) -> str
    async query_memory(query: str) -> str

Default selected_module.Memory = nomem (memory off, works locally).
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


def _build_provider():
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


def test_memory_provider_constructs_from_config() -> None:
    """A MemoryProviderBase subclass should be created from the config."""
    provider = _build_provider()
    from core.providers.memory.base import MemoryProviderBase

    assert isinstance(provider, MemoryProviderBase), (
        f"Wrong Memory provider type: {type(provider).__name__}"
    )


def test_memory_provider_exposes_save_and_query() -> None:
    """The provider must implement save_memory / query_memory."""
    provider = _build_provider()
    assert hasattr(provider, "save_memory"), (
        f"{type(provider).__name__} has no save_memory method"
    )
    assert hasattr(provider, "query_memory"), (
        f"{type(provider).__name__} has no query_memory method"
    )


def test_memory_save_and_query_roundtrip() -> None:
    """query after save should not raise. For nomem, None or an empty string also
    passes."""
    provider = _build_provider()
    msgs = [{"role": "user", "content": "test message"}]

    async def run():
        mid = await provider.save_memory(msgs, "test-session")
        result = await provider.query_memory("test")
        return mid, result

    mid, result = asyncio.run(run())
    # Implementations without memory, such as nomem, may return None. A real memory
    # service should return a str ID
    assert mid is None or isinstance(mid, str), (
        f"save_memory should return a str or None, got {type(mid).__name__}"
    )
    assert isinstance(result, str), "query_memory should return a str"
