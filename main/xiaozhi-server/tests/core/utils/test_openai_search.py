"""Which agents use OpenAI's web search instead of the plugins."""
from pathlib import Path

import pytest

import plugins_func.functions.get_news_from_chinanews  # noqa: F401
import plugins_func.functions.get_news_from_newsnow  # noqa: F401
import plugins_func.functions.get_weather  # noqa: F401
import plugins_func.functions.play_music  # noqa: F401
import plugins_func.functions.web_search  # noqa: F401
from core.providers.tools.server_plugins.plugin_executor import SEARCH_PLUGINS, ServerPluginExecutor
from core.utils.current_time import get_valid_timezone
from core.utils.prompt_manager import PromptManager
from core.utils.util import avoids_third_parties, uses_openai_search

OPENAI = "https://api.openai.com/v1"
OTHER = "https://open.bigmodel.cn/api/paas/v4/"


def make_config(base_url=OPENAI, **llm):
    return {
        "selected_module": {"LLM": "Main", "Intent": "Call", "TTS": "Voice"},
        "LLM": {"Main": {"type": "openai", "base_url": base_url, **llm}},
        "Intent": {"Call": {"functions": [*SEARCH_PLUGINS, "play_music"]}},
        "TTS": {"Voice": {}},
        "plugins": {},
        "prompt_template": str(Path(__file__).parents[3] / "agent-base-prompt.txt"),
    }


class FakeConn:
    def __init__(self, config):
        self.config = config


@pytest.mark.parametrize(
    "config, expected",
    [
        (make_config(), True),
        (make_config(web_search=""), True),
        (make_config(web_search="true"), True),
        (make_config(web_search=False), False),
        (make_config(web_search=" False "), False),
        (make_config(OTHER), False),
        (make_config(OTHER, web_search=True), False),
        ({}, False),
    ],
)
def test_uses_openai_search(config, expected):
    assert uses_openai_search(config) is expected


@pytest.mark.parametrize("config, offered", [(make_config(), False), (make_config(web_search=False), True), (make_config(OTHER), True)])
def test_plugins_offered_to_the_model(config, offered):
    tools = set(ServerPluginExecutor(FakeConn(config)).get_tools())
    assert "play_music" in tools
    assert (SEARCH_PLUGINS & tools) == (SEARCH_PLUGINS if offered else set())


@pytest.mark.parametrize("config, expected", [(make_config(), True), (make_config(web_search="false"), False), (make_config(OTHER), False)])
def test_prompt_mentions_web_search_only_when_available(config, expected):
    prompt = PromptManager(config).build_enhanced_prompt("You are a helper", "device")
    assert ("You can search the web" in prompt) is expected
    assert ("check news → web search" in prompt) is expected


@pytest.mark.parametrize("city, expected", [("", True), ("Seoul", False)])
def test_prompt_asks_for_the_city_only_if_unknown(city, expected):
    config = {**make_config(), "location": {"city": city}}
    prompt = PromptManager(config).build_enhanced_prompt("You are a helper", "device")
    assert ("You do not know where the user is" in prompt) is expected


def test_get_valid_timezone():
    assert get_valid_timezone("Asia/Seoul") == "Asia/Seoul"
    assert get_valid_timezone("Mars/Base") == ""
    assert get_valid_timezone("") == ""


GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/"


@pytest.mark.parametrize("config", [make_config("", type="gemini"), make_config(GEMINI)])
def test_gemini_uses_no_third_parties(config):
    assert avoids_third_parties(config)
    assert not uses_openai_search(config)
    tools = set(ServerPluginExecutor(FakeConn(config)).get_tools())
    assert "play_music" in tools and not SEARCH_PLUGINS & tools
    manager = PromptManager(config)
    assert manager._get_location_info("8.8.8.8") == ""
    prompt = manager.build_enhanced_prompt("You are a helper", "device")
    assert "You cannot search the web" in prompt
    assert "check news" not in prompt


def test_other_llms_keep_the_plugins():
    assert not avoids_third_parties(make_config(OTHER))
    prompt = PromptManager(make_config(OTHER)).build_enhanced_prompt("You are a helper", "device")
    assert "check news → query tool" in prompt and "You cannot search the web" not in prompt
