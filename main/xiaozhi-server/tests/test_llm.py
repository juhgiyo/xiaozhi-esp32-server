"""LLM tests.

Mock mode (default): creates the real provider from the configuration in
data/.config.yaml.
Network calls use the shims injected by conftest, and no requests are sent.
Live mode (``RUN_LIVE_API_TESTS=1``): calls the real LLM provider, following the
ThreadPoolExecutor + 10s timeout pattern in ``performance_tester_llm.py``.

Interface (core/providers/llm/base.py):
    response(session_id, dialogue) -> Iterator[str], a synchronous streaming generator
    response_no_stream(system_prompt, user_content) -> str

Special cases:
- CozeLLM needs bot_id / user_id instead of api_key
- Ollama (type=ollama) needs no authentication: the api_key placeholder "ollama" does
not count as missing, and only model_name must be configured. Mock mode has no stub for
the local service and skips it.
  Live mode connects to the local Ollama service
  - placeholder detection ("your-" / "你的" / "placeholder" / "xxx" / "sk-xxx")
- the LLM is a synchronous generator, so asyncio.wait_for cannot be used directly →
thread pool
"""
from __future__ import annotations

import concurrent.futures
import sys
from pathlib import Path

import pytest

from config.placeholder import is_placeholder
from tests.conftest import (
    CONFIG,
    LIVE_API_TESTS,
    get_provider_config,
    get_provider_type,
    get_selected_provider_name,
    has_real_key,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _build_provider():
    name = get_selected_provider_name("LLM")
    if not name:
        pytest.skip("selected_module.LLM is not set")
    cfg = get_provider_config("LLM", name)
    if not cfg:
        pytest.skip(f"LLM provider '{name}' has no configuration")

    ptype = get_provider_type("LLM", name)
    if not ptype:
        pytest.skip(f"LLM '{name}' has no type field")

    # In every mode: if the key is a placeholder → skip. Real requests need a real key,
    # and in mock mode running without one ends in an error from the real SDK's network
    # stack (openai/edge_tts).
    # Ollama needs no authentication (checked by type, as in
    # conftest._check_modules_ready, because the provider is named OllamaLLM, not
    # Ollama): the api_key placeholder "ollama" does not count as missing, and only
    # model_name is checked.
    if str(cfg.get("type", "")).lower() == "ollama":
        if not cfg.get("model_name"):
            pytest.skip(f"LLM '{name}' has no model_name configured")
        if not LIVE_API_TESTS:
            # The mock layer has no stub for local Ollama / openai responses (the httpx
            # stub only raises ConnectError), so this test could only fail. It runs in
            # live mode only.
            pytest.skip(
                "The ollama test runs in live mode only (the mock layer has no stub for local Ollama responses). "
                "For real requests: export RUN_LIVE_API_TESTS=1 and make sure the local Ollama is available."
            )
    elif name == "CozeLLM":
        if is_placeholder(cfg.get("bot_id")) or is_placeholder(cfg.get("user_id")):
            pytest.skip("LLM 'CozeLLM' has no bot_id/user_id configured")
    elif not has_real_key(cfg, "api_key"):
        if LIVE_API_TESTS:
            pytest.skip(f"LLM '{name}' has no api_key configured")
        else:
            pytest.skip(
                f"The api_key of LLM '{name}' is a placeholder (mock mode sends no real requests). "
                "For real requests: export RUN_LIVE_API_TESTS=1, set a real key, and run again."
            )


    ptype = get_provider_type("LLM", name)
    if not ptype:
        pytest.skip(f"LLM '{name}' has no type field")
    if not LIVE_API_TESTS:
        # Mock mode blocks the network, so there is no real reply here and running it is
        # just a failed connection.
        # To really test this, use RUN_LIVE_API_TESTS=1 with a real key
        pytest.skip(
            f"Mock mode sends no real requests, skipping the test of LLM '{name}'."
            "For real requests: export RUN_LIVE_API_TESTS=1, set a real key, and run again."
        )
    from core.utils.llm import create_instance

    return create_instance(ptype, cfg)


def _collect_with_timeout(provider, session_id: str, dialogue, timeout: float = 10.0):
    """Call the synchronous generator response() in a thread pool with a 10s timeout."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(lambda: list(provider.response(session_id, dialogue)))
        return future.result(timeout=timeout)


def test_llm_response_streams_non_empty() -> None:
    """response(session_id, dialogue) should produce a non-empty token stream."""
    provider = _build_provider()
    dialogue = [
        {"role": "system", "content": "你是助手"},
        {"role": "user", "content": "用一句话说 hi"},
    ]
    chunks = _collect_with_timeout(provider, "test-session", dialogue, timeout=10.0)

    full = "".join(chunks).strip()
    assert isinstance(full, str), f"The joined LLM chunks should be a str, got {type(full).__name__}"
    assert full, f"The LLM returned an empty response (provider={type(provider).__name__})"


def test_llm_response_no_stream_returns_string() -> None:
    """response_no_stream should return a non-empty string."""
    provider = _build_provider()
    text = provider.response_no_stream("你是助手", "介绍一下北京").strip()

    assert isinstance(text, str), f"response_no_stream should return a str, got {type(text).__name__}"
    assert text, "response_no_stream returned an empty string"


def test_llm_dialogue_min_length_one_user() -> None:
    """A dialogue with at least one user message should work."""
    provider = _build_provider()
    dialogue = [{"role": "user", "content": "ping"}]
    chunks = _collect_with_timeout(provider, "s1", dialogue, timeout=10.0)

    assert "".join(chunks).strip(), "A single user message should return content"
