"""Self-check of the default provider endpoints: catches a base_url copied from another
provider.

Background: each provider's ``base_url`` / ``url`` in ``config.yaml`` is copied from the
vendor's docs, so it is easy to paste one from the provider next to it. A real case:
``XunfeiSparkLLM`` in the ``VLLM`` section copied the Volcano Ark address of
``LLM.DoubaoLLM`` above it (ark.cn-beijing.volces.com). Choosing it as the vision model
would send the iFlytek api_key to Volcano Engine, and ``model_name: lite`` does not
exist on that endpoint.

A table of "configuration block -> endpoint host name" catches this kind of mix-up.
When you add a provider, add a line to the table.

Note: this test reads the ``config.yaml`` **shipped** in the repository, not the result
of merging the user's ``data/.config.yaml``, because the shipped defaults are what it
protects.
"""
from __future__ import annotations

from urllib.parse import urlparse

import pytest

from config.config_loader import get_project_dir, read_config
from core.utils.util import is_openai_api, uses_openai_search


# (module section, provider name, text the endpoint host name must contain)
PROVIDER_ENDPOINT_HOSTS = [
    ("LLM", "OpenAILLM", "api.openai.com"),
    ("LLM", "AliLLM", "dashscope.aliyuncs.com"),
    ("LLM", "AliAppLLM", "dashscope.aliyuncs.com"),
    ("LLM", "ChatGLMLLM", "bigmodel.cn"),
    ("LLM", "DeepSeekLLM", "deepseek.com"),
    ("LLM", "DifyLLM", "dify.ai"),
    ("LLM", "DoubaoLLM", "volces.com"),
    ("LLM", "VolcesAiGatewayLLM", "volces.com"),
    ("VLLM", "OpenAIVLLM", "api.openai.com"),
    ("VLLM", "ChatGLMVLLM", "bigmodel.cn"),
    ("VLLM", "QwenVLVLLM", "dashscope.aliyuncs.com"),
    ("VLLM", "XunfeiSparkLLM", "xf-yun.com"),
    ("ASR", "OpenaiASR", "api.openai.com"),
    ("ASR", "GroqASR", "api.groq.com"),
    ("ASR", "Qwen3ASRFlash", "dashscope.aliyuncs.com"),
    ("TTS", "OpenAITTS", "api.openai.com"),
    ("TTS", "DoubaoTTS", "bytedance.com"),
    ("TTS", "TTS302AI", "302ai.cn"),
    ("TTS", "VolcesAiGatewayTTS", "volces.com"),
]


@pytest.fixture(scope="module")
def default_config():
    """The default configuration shipped in the repository (not overridden by the user's
    data/.config.yaml)."""
    return read_config(get_project_dir() + "config.yaml")


def _endpoint_of(block: dict) -> str:
    """Get the effective endpoint from a provider's configuration block.

    Same order as at runtime: ``core/providers/vllm/openai.py`` and
    ``core/providers/llm/openai/openai.py`` both prefer ``base_url`` and fall back to
    ``url``. Some TTS providers use ``api_url``.
    """
    return block.get("base_url") or block.get("url") or block.get("api_url") or ""


@pytest.mark.parametrize(
    "module,provider,expected_host",
    PROVIDER_ENDPOINT_HOSTS,
    ids=[f"{m}.{p}" for m, p, _ in PROVIDER_ENDPOINT_HOSTS],
)
def test_provider_endpoint_matches_platform(
    default_config, module, provider, expected_host
):
    """A provider's endpoint must be on its own vendor's domain."""
    block = default_config.get(module, {}).get(provider)
    assert block is not None, f"config.yaml has no {module}.{provider} configuration block"

    endpoint = _endpoint_of(block)
    assert endpoint, f"{module}.{provider} has no base_url / url / api_url configured"

    host = urlparse(endpoint).netloc
    assert expected_host in host, (
        f"The endpoint {endpoint!r} of {module}.{provider} resolves to host {host!r}, "
        f"which does not match the platform (expected it to contain {expected_host!r}). It was probably copied from another provider"
    )


def test_default_setup_needs_only_an_openai_key(default_config):
    """A new setup sends data only to OpenAI and, for the voice, Microsoft."""
    modules = {
        module: default_config[module][name]
        for module, name in default_config["selected_module"].items()
    }
    for module in ("LLM", "VLLM"):
        assert urlparse(_endpoint_of(modules[module])).hostname == "api.openai.com"
    assert modules["ASR"]["type"] == "fun_local"
    assert modules["TTS"]["type"] == "edge"
    assert modules["Memory"]["type"] == "nomem"
    assert is_openai_api(default_config)
    assert uses_openai_search(default_config)
    # Empty means the main LLM
    assert not default_config["Intent"]["intent_llm"]["llm"]
    assert not default_config["Memory"]["mem_local_short"]["llm"]
