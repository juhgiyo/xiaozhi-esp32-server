"""A whole turn with OpenAI: search, one of our own functions, then the answer."""
import asyncio
import threading
from types import SimpleNamespace

import pytest

from core import connection as connection_module
from core.connection import ConnectionHandler
from plugins_func.register import Action, ActionResponse
from tests.core.providers.llm.test_openai_responses import FUNCTION, done, make_provider, text
from tests.core.test_connection_abort_race import _make_conn, _sent_texts


@pytest.fixture
def loop():
    loop = asyncio.new_event_loop()
    thread = threading.Thread(target=loop.run_forever, daemon=True)
    thread.start()
    yield loop
    loop.call_soon_threadsafe(loop.stop)
    thread.join()
    loop.close()


def make_conn(provider, loop, monkeypatch, **llm):
    monkeypatch.setattr(connection_module, "enqueue_tool_report", lambda *a, **k: None)
    conn = _make_conn([])
    conn.loop = loop
    conn.llm = provider
    conn.intent_type = "function_call"
    conn.config = {
        "selected_module": {"LLM": "Main"},
        "LLM": {"Main": {"type": "openai", "base_url": "https://api.openai.com/v1", **llm}},
        "location": {"city": "Seoul", "timezone": "Mars/Base"},
    }

    async def call(conn, data, speaker=None):
        return ActionResponse(action=Action.REQLLM, result="Now playing")

    conn.func_handler = SimpleNamespace(get_functions=lambda: [FUNCTION], handle_llm_function_call=call)
    return conn


def test_search_then_function_then_answer(loop, monkeypatch):
    provider, requests = make_provider(
        [
            done(type="reasoning", id="rs_1", summary=[], encrypted_content="x"),
            done(type="function_call", call_id="c1", name="play_music", arguments='{"song": "a"}'),
        ],
        [text("Playing it ([a](https://a.com))"), text(". Enjoy!")],
    )
    conn = make_conn(provider, loop, monkeypatch)
    ConnectionHandler.chat(conn, "play a", current_sentence_id="turn-1")

    assert "".join(_sent_texts(conn)) == "Playing it. Enjoy!"
    # No direct_answer, and the unknown time zone is left out
    assert requests[0]["tools"][0]["name"] == "play_music"
    assert requests[0]["tools"][1:] == [
        {"type": "web_search", "user_location": {"type": "approximate", "city": "Seoul"}}
    ]
    assert requests[1]["input"][-3:] == [
        {"type": "reasoning", "summary": [], "encrypted_content": "x"},
        {"type": "function_call", "call_id": "c1", "name": "play_music", "arguments": '{"song": "a"}'},
        {"type": "function_call_output", "call_id": "c1", "output": "Now playing"},
    ]


def test_search_turned_off(loop, monkeypatch):
    provider, requests = make_provider([text("Hi")])
    conn = make_conn(provider, loop, monkeypatch, web_search=False)
    ConnectionHandler.chat(conn, "hello", current_sentence_id="turn-1")
    assert [tool["name"] for tool in requests[0]["tools"]] == ["play_music"]
