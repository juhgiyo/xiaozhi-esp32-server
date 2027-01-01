"""Output language: a fixed language, or Auto to follow the language the user speaks."""
import asyncio
import json
from pathlib import Path

import pytest
from jinja2 import Template

from core.handle.sendAudioHandle import send_stt_message
from core.providers.intent.intent_llm.intent_llm import IntentProvider
from core.utils.prompt_manager import PromptManager
from core.utils.util import SYSTEM_NOTICE, get_end_prompt, get_output_language, is_auto_language

TEMPLATE = Path(__file__).parents[3] / "agent-base-prompt.txt"


def make_config(language, **extra):
    return {
        "selected_module": {"TTS": "EdgeTTS"},
        "TTS": {"EdgeTTS": {"language": language}},
        **extra,
    }


@pytest.mark.parametrize("language", ["Auto", "auto", " AUTO "])
def test_auto_is_recognized(language):
    config = make_config(language)

    assert is_auto_language(config)
    assert get_output_language(config) == "the language the user speaks"


@pytest.mark.parametrize("language", ["Korean", "", None])
def test_other_values_are_fixed_languages(language):
    config = make_config(language)

    assert not is_auto_language(config)
    assert get_output_language(config) == (language or "English")


def test_template_has_one_language_rule_per_mode():
    template = Template(TEMPLATE.read_text(encoding="utf-8"))

    auto = template.render(language="the language the user speaks", auto_language=True)
    fixed = template.render(language="Korean", auto_language=False)

    assert "language of the user's LATEST message" in auto
    assert "regardless of the language" not in auto
    assert SYSTEM_NOTICE in auto
    assert "a short answer of one to three words" in auto
    assert "You MUST write EVERY response in Korean" in fixed
    assert "LATEST message" not in fixed
    assert "a short answer of one to three words" not in fixed


def test_language_change_is_not_hidden_by_the_prompt_cache():
    def build(language):
        manager = PromptManager(make_config(language))
        return manager.build_enhanced_prompt("You are Xiaozhi.", "aa:bb:cc:dd:ee:ff")

    assert "EVERY response in Korean" in build("Korean")
    assert "LATEST message" in build("Auto")


def test_end_prompt_is_marked_only_for_auto():
    end_prompt = {"end_prompt": {"prompt": "Say goodbye\n"}}

    assert get_end_prompt(make_config("English", **end_prompt)) == "Say goodbye\n"
    auto = get_end_prompt(make_config("Auto", **end_prompt))
    assert auto.startswith(f"{SYSTEM_NOTICE} Say goodbye Say all of it in the language")
    assert "Time flies" in get_end_prompt({})


class FakeSocket:
    def __init__(self):
        self.sent = []

    async def send(self, data):
        self.sent.append(json.loads(data))


class FakeConn:
    session_id = "s"
    client_is_speaking = False

    def __init__(self, config):
        self.config = config
        self.websocket = FakeSocket()


@pytest.mark.parametrize("language", ["Auto", "English"])
def test_end_prompt_is_not_shown_as_user_text(language, monkeypatch):
    async def ignore(*args, **kwargs):
        pass

    monkeypatch.setattr("core.handle.sendAudioHandle.send_tts_message", ignore)
    conn = FakeConn(make_config(language, end_prompt={"prompt": "Say goodbye"}))

    asyncio.run(send_stt_message(conn, get_end_prompt(conn.config)))
    assert conn.websocket.sent == []

    asyncio.run(send_stt_message(conn, "Say goodbye to Tom"))
    assert conn.websocket.sent[0]["type"] == "stt"


def test_intent_reply_names_the_language():
    class FakeLLM:
        def response_no_stream(self, system_prompt, user_prompt):
            return user_prompt

    provider = IntentProvider({})
    provider.llm = FakeLLM()

    reply = asyncio.run(provider.replyResult("It is 3 PM", "몇 시야?", "the language the user speaks"))

    assert "Reply in the language the user speaks. The user now says: 몇 시야?" in reply
