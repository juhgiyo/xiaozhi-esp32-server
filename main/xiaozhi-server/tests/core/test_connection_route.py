"""Message routing: hello must not be blocked by the binding check, while other messages
still are"""

import asyncio
import json

from core.connection import ConnectionHandler


class _FakeLogger:
    def bind(self, **_kwargs):
        return self

    def info(self, *_args, **_kwargs):
        pass

    def warning(self, *_args, **_kwargs):
        pass

    def error(self, *_args, **_kwargs):
        pass


def _conn(monkeypatch):
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.logger = _FakeLogger()
    conn.bind_completed_event = asyncio.Event()  # Not set: simulates that the private configuration has not arrived yet
    conn.need_bind = False
    conn.audio_format = "opus"
    conn.discarded = []
    conn.handled = []

    async def fake_discard():
        conn.discarded.append(True)

    async def fake_handler(conn_arg, message):
        conn.handled.append(message)

    monkeypatch.setattr(conn, "_discard_message_with_bind_prompt", fake_discard)
    monkeypatch.setattr("core.connection.handleTextMessage", fake_handler)
    return conn


def test_hello_bypasses_bind_gate(monkeypatch):
    """A device hello that arrives before the private configuration must be answered
    too, or the device waits the full 10s and reports a timeout"""
    conn = _conn(monkeypatch)
    hello = json.dumps({"type": "hello", "audio_params": {"format": "opus"}})

    asyncio.run(conn._route_message(hello))

    assert conn.handled == [hello]
    assert conn.discarded == []


def test_other_text_still_waits_for_bind_state(monkeypatch):
    conn = _conn(monkeypatch)

    asyncio.run(conn._route_message(json.dumps({"type": "listen", "state": "start"})))

    assert conn.handled == []
    assert conn.discarded == [True]
