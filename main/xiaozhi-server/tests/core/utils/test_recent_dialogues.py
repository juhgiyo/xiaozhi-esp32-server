"""A device that was cut off continues its conversation"""

from types import SimpleNamespace

import pytest

from core.utils import recent_dialogues
from core.utils.dialogue import Dialogue, Message


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    now = SimpleNamespace(value=1000.0)
    monkeypatch.setattr(recent_dialogues.time, "monotonic", lambda: now.value)
    recent_dialogues._entries.clear()
    yield now
    recent_dialogues._entries.clear()


def _conn(*messages, device_id="bear"):
    dialogue = Dialogue()
    for role, content in messages:
        dialogue.put(Message(role=role, content=content))
    return SimpleNamespace(device_id=device_id, dialogue=dialogue, close_after_chat=False)


def _start(conn, max_age=300):
    return [(m.role, m.content) for m in recent_dialogues.start(conn, max_age)]


CELLS = [("user", "Why do cells die?"), ("assistant", "Shall I tell you why cells get old?")]


def test_continues_after_the_connection_closed(clock):
    old = _conn(*CELLS)
    assert _start(old) == []
    recent_dialogues.finish(old)
    clock.value += 299
    assert _start(_conn()) == CELLS


def test_continues_while_the_old_connection_is_still_closing():
    old = _conn(*CELLS)
    _start(old)
    new = _conn()
    assert _start(new) == CELLS
    # The late end of the old connection must not replace the new one
    recent_dialogues.finish(old)
    new.dialogue.put(Message(role="user", content="Yes"))
    recent_dialogues.finish(new)
    assert _start(_conn()) == [("user", "Yes")]


def test_starts_new_when_too_old(clock):
    old = _conn(*CELLS)
    _start(old)
    recent_dialogues.finish(old)
    clock.value += 301
    assert _start(_conn()) == []


@pytest.mark.parametrize("closed_first", [True, False])
def test_starts_new_after_a_goodbye(closed_first):
    old = _conn(*CELLS)
    _start(old)
    old.close_after_chat = True
    if closed_first:
        recent_dialogues.finish(old)
    assert _start(_conn()) == []


def test_devices_do_not_share_conversations():
    old = _conn(*CELLS)
    _start(old)
    recent_dialogues.finish(old)
    assert _start(_conn(device_id="cat")) == []


def test_can_be_turned_off_and_needs_a_device_id():
    old = _conn(*CELLS)
    _start(old)
    recent_dialogues.finish(old)
    assert _start(_conn(), max_age=0) == []
    nameless = _conn(*CELLS, device_id=None)
    assert _start(nameless) == []
    recent_dialogues.finish(nameless)
    assert _start(_conn(device_id=None)) == []


def test_carries_over_only_spoken_messages():
    old = _conn(("system", "prompt"))
    old.dialogue.put(Message(role="user", content="example", is_temporary=True))
    old.dialogue.put(Message(role="assistant", tool_calls=[{"id": "1"}]))
    old.dialogue.put(Message(role="tool", content="result", tool_call_id="1"))
    for role, content in CELLS:
        old.dialogue.put(Message(role=role, content=content))
    _start(old)
    messages = recent_dialogues.start(_conn(), 300)
    assert [(m.role, m.content) for m in messages] == CELLS
    assert all(m.is_carried_over for m in messages)


def test_limits_the_length_and_starts_with_the_user():
    old = _conn(*[(r, str(i)) for i in range(30) for r in ("user", "assistant")], ("user", "last"))
    _start(old)
    result = _start(_conn())
    assert len(result) <= recent_dialogues.MAX_MESSAGES
    assert result[0][0] == "user"
    assert result[-1] == ("user", "last")
