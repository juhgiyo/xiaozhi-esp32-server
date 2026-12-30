"""
Continues a conversation when a device reconnects shortly after losing its connection,
for example after a restart, a lost Wi-Fi connection, or an accidental button press.

The conversations are kept in memory only, and only as long as they can be continued.
"""

import threading
import time
from typing import List

from core.utils.dialogue import Message

# The most messages that a new connection takes over
MAX_MESSAGES = 20


class _Entry:
    def __init__(self, conn):
        # Set while the connection is open. A device often reconnects before the server
        # has closed the old connection, so its messages must be available until then
        self.conn = conn
        self.messages: List[Message] = []
        self.closed_at = None


_entries = {}
_lock = threading.Lock()


def _carry_over(messages: List[Message]) -> List[Message]:
    """The last spoken messages, without prompts, examples, and tool calls"""
    spoken = [
        m
        for m in list(messages)
        if m.role in ("user", "assistant")
        and m.content
        and not m.tool_calls
        and not m.is_temporary
    ][-MAX_MESSAGES:]
    # Some models require that a conversation starts with the user
    while spoken and spoken[0].role != "user":
        spoken.pop(0)
    return [Message(role=m.role, content=m.content, is_carried_over=True) for m in spoken]


def start(conn, max_age: float) -> List[Message]:
    """
    Register a new connection of a device.
    Returns the messages of its previous conversation, or an empty list if that one ended
    with a goodbye or is older than max_age seconds.
    """
    if not conn.device_id or max_age <= 0:
        return []
    now = time.monotonic()
    with _lock:
        for device_id, entry in list(_entries.items()):
            if entry.closed_at is not None and now - entry.closed_at > max_age:
                del _entries[device_id]
        previous = _entries.get(conn.device_id)
        _entries[conn.device_id] = _Entry(conn)
        if previous is None:
            return []
        if previous.conn is None:
            return previous.messages
        if previous.conn.close_after_chat:
            return []
        return _carry_over(previous.conn.dialogue.dialogue)


def finish(conn):
    """Keep the messages of a closed connection, unless it ended with a goodbye"""
    with _lock:
        entry = _entries.get(conn.device_id)
        # The device may already have a newer connection
        if entry is None or entry.conn is not conn:
            return
        if conn.close_after_chat:
            del _entries[conn.device_id]
            return
        entry.messages = _carry_over(conn.dialogue.dialogue)
        entry.closed_at = time.monotonic()
        entry.conn = None
