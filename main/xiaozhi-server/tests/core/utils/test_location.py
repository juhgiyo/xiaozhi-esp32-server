"""Location of the devices, and which agents may look it up from the IP address."""
from datetime import datetime
from pathlib import Path

import pytest
from freezegun import freeze_time

from core.utils import current_time, util
from core.utils.cache.manager import CacheType, cache_manager
from core.utils.dialogue import Dialogue, Message
from core.utils.prompt_manager import PromptManager
from core.utils.util import get_location_setting, is_openai_api
from plugins_func.functions import get_weather as weather_module

OPENAI = "https://api.openai.com/v1"
OTHER = "https://open.bigmodel.cn/api/paas/v4/"
IP = "203.0.113.7"


def make_config(base_url=OPENAI, **location):
    return {
        "selected_module": {"LLM": "Main", "TTS": "Voice"},
        "LLM": {"Main": {"type": "openai", "base_url": base_url}},
        "TTS": {"Voice": {}},
        "location": location,
        "plugins": {"get_weather": {"api_key": "key", "api_host": "host"}},
        "prompt_template": str(Path(__file__).parents[3] / "agent-base-prompt.txt"),
    }


class FakeConn:
    device_id = None
    client_ip = IP

    def __init__(self, config):
        self.config = config


@pytest.fixture(autouse=True)
def lookups(monkeypatch):
    """Record IP and weather lookups instead of sending them."""
    for cache_type in (CacheType.LOCATION, CacheType.WEATHER, CacheType.IP_INFO, CacheType.DEVICE_PROMPT):
        cache_manager.clear(cache_type)
    calls = []

    def fake_ip_info(ip, logger):
        calls.append(("ip", ip))
        return {"city": "Lisbon"}

    def fake_weather(self, conn, location):
        calls.append(("weather", location))
        self.cache_manager.set(CacheType.WEATHER, location, "Sunny all week")

    monkeypatch.setattr(util, "get_ip_info", fake_ip_info)
    monkeypatch.setattr(weather_module, "get_ip_info", fake_ip_info)
    monkeypatch.setattr(PromptManager, "_get_weather_info", fake_weather)
    return calls


def build_prompt(config):
    manager = PromptManager(config)
    manager.update_context_info(FakeConn(config), IP)
    return manager.build_enhanced_prompt("You are a helper", "device", IP)


@pytest.mark.parametrize(
    "llm, expected",
    [
        ({"type": "openai", "base_url": OPENAI}, True),
        ({"type": "openai", "base_url": "https://eu.api.openai.com/v1"}, True),
        ({"type": "openai", "url": OPENAI}, True),
        ({"type": "openai"}, True),
        ({"type": "openai", "base_url": OTHER}, False),
        ({"type": "openai", "base_url": "https://api.openai.com.example.com/v1"}, False),
        ({"type": "ollama"}, False),
        (None, False),
    ],
)
def test_openai_is_recognized_by_its_address(llm, expected):
    assert is_openai_api({"selected_module": {"LLM": "Main"}, "LLM": {"Main": llm}}) is expected


@pytest.mark.parametrize("value", ["", None, "null", " NULL "])
def test_empty_settings(value):
    assert get_location_setting({"location": {"city": value}}, "city") == ""
    assert get_location_setting({}, "city") == ""


def test_openai_looks_nothing_up(lookups):
    # An agent on another LLM has looked this address up before
    cache_manager.set(CacheType.LOCATION, IP, "Lisbon")
    cache_manager.set(CacheType.WEATHER, "Lisbon", "Sunny all week")

    prompt = build_prompt(make_config())

    assert lookups == []
    assert "Lisbon" not in prompt
    assert "Device location" not in prompt
    assert "7-day forecast" not in prompt
    assert "ask which city" in prompt


def test_openai_uses_the_configured_city(lookups):
    prompt = build_prompt(make_config(city="Seoul"))

    assert lookups == []
    assert "Device location: Seoul" in prompt


def test_other_llms_look_up_the_location_and_weather(lookups):
    prompt = build_prompt(make_config(OTHER))

    assert lookups == [("ip", IP), ("weather", "Lisbon")]
    assert "Device location: Lisbon" in prompt
    assert "Local upcoming weather: Sunny all week" in prompt
    assert "7-day forecast" in prompt


def test_configured_city_replaces_the_ip_lookup_of_other_llms(lookups):
    prompt = build_prompt(make_config(OTHER, city="Seoul"))

    assert lookups == [("weather", "Seoul")]
    assert "Device location: Seoul" in prompt


def test_prompt_is_rebuilt_when_the_llm_changes(lookups):
    assert "Lisbon" in build_prompt(make_config(OTHER))
    assert "Lisbon" not in build_prompt(make_config())


@pytest.mark.parametrize(
    "config, city, ip_calls",
    [
        (make_config(), "Guangzhou", []),
        (make_config(city="Seoul"), "Seoul", []),
        (make_config(OTHER), "Lisbon", [("ip", IP)]),
    ],
)
async def test_weather_plugin_location(monkeypatch, lookups, config, city, ip_calls):
    asked = []

    async def fake_city(location, api_key, api_host):
        asked.append(location)

    monkeypatch.setattr(weather_module, "fetch_city_info", fake_city)

    await weather_module.get_weather(FakeConn(config))

    assert asked == [city]
    assert lookups == ip_calls


@freeze_time("2026-12-26 20:30:00")
def test_time_zone_moves_time_and_date():
    assert current_time.get_current_time("Asia/Seoul") == "05:30"
    assert current_time.get_current_date("Asia/Seoul") == "2026-12-27"
    assert current_time.get_current_weekday("Asia/Seoul") == "Sunday"


@freeze_time("2026-12-26 20:30:00")
@pytest.mark.parametrize("timezone", ["", "Mars/Olympus", "../etc/passwd"])
def test_missing_or_unknown_time_zone_uses_server_time(timezone):
    assert current_time.get_now(timezone) == datetime(2026, 12, 26, 20, 30)


@freeze_time("2026-12-26 20:30:00")
def test_dialogue_uses_the_time_zone():
    dialogue = Dialogue("Asia/Seoul")
    dialogue.put(Message(role="system", content="Now: {{current_time}}"))

    assert dialogue.get_llm_dialogue_with_memory()[0]["content"].startswith("Now: 05:30")
