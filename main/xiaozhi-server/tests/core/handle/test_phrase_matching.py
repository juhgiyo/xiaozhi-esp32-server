"""Exit commands and wake words must match the way speech recognition writes them."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
import yaml

from core.handle import intentHandler
from core.utils.util import matches_phrase

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config.yaml").read_text(encoding="utf-8")
)


@pytest.mark.parametrize(
    "text", ["Hello, Xiaozhi.", "hey xiaozhi", "Hi Xiao Zhi!", "你好，小智。", "小爱同学"]
)
def test_wake_words_match(text):
    assert matches_phrase(text, CONFIG["wakeup_words"])


@pytest.mark.parametrize("text", ["Hello", "Hello Xiaozhi, what time is it?", "", "Yeah", "。"])
def test_other_speech_is_not_a_wake_word(text):
    assert not matches_phrase(text, CONFIG["wakeup_words"])


def test_empty_phrases_never_match():
    assert not matches_phrase("", ["", "。"])
    assert not matches_phrase("exit", None)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "text, closes",
    [("Exit.", True), ("QUIT", True), ("退出。", True), ("关闭", True),
     ("How do I exit the app?", False), ("关闭客厅的灯", False)],
)
async def test_direct_exit(monkeypatch, text, closes):
    monkeypatch.setattr(intentHandler, "send_stt_message", AsyncMock())
    speak = MagicMock()
    monkeypatch.setattr(intentHandler, "speak_txt", speak)
    conn = SimpleNamespace(
        cmd_exit=CONFIG["exit_commands"], logger=MagicMock(), close=AsyncMock(),
        config={}, tts=object(), sentence_id="old", client_abort=True, close_after_chat=False,
    )
    assert await intentHandler.check_direct_exit(conn, text) is closes
    # The connection closes after the goodbye has played, not before
    assert conn.close.await_count == 0
    assert conn.close_after_chat is closes
    assert speak.call_count == int(closes)
    if closes:
        assert conn.sentence_id != "old" and conn.client_abort is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "overrides", [{"tts": None}, {"config": {"end_prompt": {"enable": False}}}]
)
async def test_direct_exit_without_goodbye(monkeypatch, overrides):
    monkeypatch.setattr(intentHandler, "send_stt_message", AsyncMock())
    speak = MagicMock()
    monkeypatch.setattr(intentHandler, "speak_txt", speak)
    conn = SimpleNamespace(**{
        "cmd_exit": ["exit"], "logger": MagicMock(), "close": AsyncMock(), "config": {},
        "tts": object(), **overrides,
    })
    assert await intentHandler.check_direct_exit(conn, "exit")
    assert conn.close.await_count == 1
    speak.assert_not_called()


def test_goodbye_uses_the_language_of_the_command():
    assert "안녕" in intentHandler.get_goodbye("대화 끝")
    assert "Goodbye" in intentHandler.get_goodbye("stop talking")
