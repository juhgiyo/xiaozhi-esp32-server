"""Regression tests with fixed timing for cancellation, turn changes, and which turn an
abort belongs to. They drive the real chat and handleAbortMessage without mocking the
checks themselves.

For how devices behave, see the comment on the staleness check in
abortHandle.handleAbortMessage.
"""
from __future__ import annotations

import asyncio
import queue
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from core.connection import ConnectionHandler
from core.handle.abortHandle import handleAbortMessage
from core.utils.dialogue import Dialogue, Message


class _FakeLogger:
    """Implements only the logger methods that chat() uses."""

    def bind(self, **_kwargs):
        return self

    def _noop(self, *_args, **_kwargs):
        return None

    info = debug = warning = error = _noop


class _FakeTTS:
    """Collects what chat() puts in the TTS text queue."""

    def __init__(self):
        self.tts_text_queue = queue.Queue()
        self.stored_text = {}

    def store_tts_text(self, sentence_id, text):
        self.stored_text[sentence_id] = text


class _FakeLLM:
    """Yields the chunks in order. abort_at sets the chunk before which a "late
    interruption" is simulated."""

    def __init__(self, conn, chunks, abort_at=None):
        self.conn = conn
        self.chunks = chunks
        self.abort_at = abort_at

    def response(self, session_id, dialogue, **kwargs):
        for index, chunk in enumerate(self.chunks):
            if self.abort_at is not None and index == self.abort_at:
                # Simulates abortHandle.handleAbortMessage() arriving while this turn is
                # streaming
                self.conn.client_abort = True
            yield chunk


def _make_conn(chunks, abort_at=None, stale_abort=False):
    """Build a connection object with only the attributes chat() needs (without running
    __init__)."""
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.logger = _FakeLogger()
    conn.tts = _FakeTTS()
    conn.dialogue = Dialogue()
    conn.dialogue.put(Message(role="system", content="你是小智。"))
    conn.config = {}
    conn.session_id = "test-session"
    conn.sentence_id = "turn-1"  # This turn, as startToChat sets it before submitting
    conn.intent_type = "intent_llm"  # Take the regular branch (not function_call)
    conn.memory = None
    conn.features = {"emoji": False}  # Skip emotion recognition (needs an event loop)
    conn.current_speaker = None
    conn.system_introduced_speakers = set()
    conn.llm = _FakeLLM(conn, chunks, abort_at)
    conn.client_abort = stale_abort
    return conn


def _sent_texts(conn):
    """Get the TEXT content sent to TTS (ignores ACTION placeholders such as
    FIRST/LAST)."""
    texts = []
    while not conn.tts.tts_text_queue.empty():
        item = conn.tts.tts_text_queue.get_nowait()
        if getattr(item, "content_detail", None):
            texts.append(item.content_detail)
    return texts


def test_chat_does_not_clear_abort():
    """chat cannot tell which turn an abort belongs to, so it must respect the
    cancellation. Only the entry of a new turn clears it."""
    conn = _make_conn(["第一句。", "第二句。"], stale_abort=True)

    assert ConnectionHandler.chat(conn, "念一首诗", current_sentence_id="turn-1") is True
    assert conn.client_abort is True
    assert _sent_texts(conn) == []


def test_abort_during_current_stream_still_interrupts():
    """An abort raised while this turn is streaming must still interrupt at once."""
    conn = _make_conn(["第一句。", "第二句。", "第三句。"], abort_at=1)

    assert ConnectionHandler.chat(conn, "念一首诗", current_sentence_id="turn-1") is True
    assert _sent_texts(conn) == ["第一句。"]


def test_clean_abort_keeps_partial_for_followup():
    """Interrupted without a turn change: the partial reply goes into the history ("go
    on" depends on it), and LAST is not sent."""
    conn = _make_conn(["第一句。", "第二句。", "第三句。"], abort_at=1)

    assert ConnectionHandler.chat(conn, "念一首诗", current_sentence_id="turn-1") is True

    assistant_msgs = [
        m["content"] for m in conn.dialogue.get_llm_dialogue()
        if m["role"] == "assistant"
    ]
    assert assistant_msgs == ["第一句。"]
    assert conn.tts.stored_text.get("turn-1") == "第一句。"

    while not conn.tts.tts_text_queue.empty():
        item = conn.tts.tts_text_queue.get_nowait()
        assert item.sentence_type.name != "LAST"


def test_clean_abort_with_tool_calls_skips_tools_but_keeps_partial():
    """The interruption falls between the end of the stream and tool scheduling: do not
    run tools."""
    conn = _make_conn([])
    conn.intent_type = "function_call"

    def response_with_functions(session_id, dialogue, functions=None, **kwargs):
        yield "", [{"id": "t1", "name": "play_music", "arguments": "{}"}]
        conn.client_abort = True

    conn.llm.response_with_functions = response_with_functions

    # Entering the tool branch by mistake raises an error because func_handler is
    # missing
    assert ConnectionHandler.chat(conn, "播放音乐", current_sentence_id="turn-1") is True
    assert not conn.tts.stored_text


def test_no_abort_delivers_whole_answer():
    """Without any interruption, all chunks must reach TTS."""
    conn = _make_conn(["一", "二", "三"])

    assert ConnectionHandler.chat(conn, "数数", current_sentence_id="turn-1") is True
    assert _sent_texts(conn) == ["一", "二", "三"]


@pytest.mark.parametrize("replace_turn", [False, True])
def test_cancellation_before_first_chunk_closes_stream_without_history_or_last(replace_turn):
    conn = _make_conn([])
    closed = []

    def response(*args, **kwargs):
        try:
            if replace_turn:
                conn.sentence_id = "new-turn"
            else:
                conn.client_abort = True
            yield "不能播报"
        finally:
            closed.append(True)

    conn.llm.response = response
    assert conn.chat("旧问题", current_sentence_id="turn-1") is True
    assert closed == [True]
    items = list(conn.tts.tts_text_queue.queue)
    assert len(items) == 1  # Only the FIRST from before generation, without TEXT/LAST
    assert not conn.tts.stored_text
    assert all(m["role"] != "assistant" for m in conn.dialogue.get_llm_dialogue())


def test_cancel_during_memory_wait_is_preserved(monkeypatch):
    conn = _make_conn(["不能复活"])
    conn.memory = SimpleNamespace(query_memory=lambda query: None)
    conn.loop = None

    def result():
        conn.client_abort = True
        return "memory"

    monkeypatch.setattr("core.connection.asyncio.run_coroutine_threadsafe",
                        lambda *args: SimpleNamespace(result=result))
    assert conn.chat("问题", current_sentence_id="turn-1") is True
    assert conn.client_abort is True
    assert _sent_texts(conn) == []


def test_delayed_old_worker_cannot_claim_new_turn():
    conn = _make_conn(["新回答"])
    conn.sentence_id = "new-turn"
    assert conn.chat("旧问题", current_sentence_id="old-turn") is True
    assert conn.sentence_id == "new-turn"
    assert conn.tts.tts_text_queue.empty()
    assert conn.chat("新问题", current_sentence_id="new-turn") is True
    assert _sent_texts(conn) == ["新回答"]


def test_old_worker_cannot_clear_new_turn_abort():
    conn = _make_conn(["不能复活"], stale_abort=True)
    conn.sentence_id = "new-turn"
    assert conn.chat("旧问题", current_sentence_id="old-turn") is True
    assert conn.client_abort is True
    assert conn.sentence_id == "new-turn"
    assert conn.tts.tts_text_queue.empty()


def test_audio_entry_assigns_turn_before_submitting_worker(monkeypatch):
    import asyncio
    from unittest.mock import AsyncMock, Mock
    from core.handle import receiveAudioHandle

    conn = _make_conn(["新回答"], stale_abort=True)
    conn.need_bind = False
    conn.max_output_size = 0
    conn.client_is_speaking = False
    conn.executor = SimpleNamespace(submit=Mock())
    monkeypatch.setattr(receiveAudioHandle, "handle_user_intent", AsyncMock(return_value=False))
    monkeypatch.setattr(receiveAudioHandle, "send_stt_message", AsyncMock())
    asyncio.run(receiveAudioHandle.startToChat(conn, "新问题"))
    args, kwargs = conn.executor.submit.call_args
    assert kwargs["current_sentence_id"] == conn.sentence_id
    assert conn.client_abort is False
    args[0](args[1], **kwargs)
    assert _sent_texts(conn) == ["新回答"]


def test_recursive_chat_keeps_original_turn():
    conn = _make_conn(["不能回答"])
    conn.sentence_id = "new-turn"
    assert conn.chat(None, depth=1, current_sentence_id="old-turn") is True
    assert conn.sentence_id == "new-turn"
    assert conn.tts.tts_text_queue.empty()


def test_tool_continuation_passes_original_turn():
    from plugins_func.register import Action, ActionResponse

    conn = _make_conn([])
    conn.sentence_id = "original-turn"
    calls = []
    conn.chat = lambda *args, **kwargs: calls.append((args, kwargs))
    conn._handle_function_result(
        [(ActionResponse(action=Action.REQLLM, result="tool result"),
          {"id": "tool-id", "name": "tool", "arguments": "{}"})],
        depth=0, current_sentence_id="original-turn",
    )
    # After the rebase, recursive calls pass both the voiceprint snapshot and the
    # original turn
    assert calls == [(
        (None,),
        {"depth": 1, "speaker": None, "current_sentence_id": "original-turn"},
    )]


def test_stale_stream_error_is_silent():
    conn = _make_conn([])

    def response(*args, **kwargs):
        conn.sentence_id = "new-turn"
        raise RuntimeError("old stream failed")
        yield

    conn.llm.response = response
    assert conn.chat("旧问题", current_sentence_id="turn-1") is True
    assert len(list(conn.tts.tts_text_queue.queue)) == 1
    assert _sent_texts(conn) == []


def test_cancelled_tool_call_is_not_dispatched():
    conn = _make_conn([])
    conn.intent_type = "function_call"
    conn.func_handler = SimpleNamespace(get_functions=lambda: [])

    def response(*args, **kwargs):
        yield '<tool_call>{"name":"dangerous","arguments":{}}', None
        conn.client_abort = True
        yield "", None

    conn.llm.response_with_functions = response
    assert conn.chat("调用工具", current_sentence_id="turn-1") is True
    assert not conn.tts.stored_text


def test_cancel_callback_can_end_stream_without_yielding():
    conn = _make_conn([])
    conn.llm.supports_cancel_check = True
    closed = []

    def response(*args, cancel_check):
        conn.sentence_id = "new-turn"
        assert cancel_check()
        closed.append(True)
        return
        yield

    conn.llm.response = response
    assert conn.chat("旧问题", current_sentence_id="turn-1") is True
    assert closed == [True]
    assert len(list(conn.tts.tts_text_queue.queue)) == 1


# ---------------------------------------------------------------------------
# Regression tests for which turn an abort belongs to: a late abort from the previous
# turn must not kill the new one
# ---------------------------------------------------------------------------


def _abort_conn(sentence_id, playing_turn, **kw):
    """Build the minimal connection object handleAbortMessage needs."""
    conn = SimpleNamespace(
        sentence_id=sentence_id,
        client_abort=False,
        client_is_speaking=True,
        close_after_chat=True,
        session_id="sess",
        audio_flow_control={"sentence_id": playing_turn} if playing_turn else {},
        websocket=SimpleNamespace(send=AsyncMock()),
        clear_queues=lambda: setattr(conn, "_queues_cleared", True),
        clearSpeakStatus=lambda: setattr(conn, "client_is_speaking", False),
        logger=SimpleNamespace(
            bind=lambda **kw_: SimpleNamespace(
                info=lambda *a: None,
                debug=lambda *a: None,
                error=lambda *a: None,
            )
        ),
    )
    for k, v in kw.items():
        setattr(conn, k, v)
    return conn


def test_abort_during_own_turn_still_interrupts():
    """Playing turn == current turn: a real interruption of this turn must take effect
    at once."""
    conn = _abort_conn(sentence_id="turn-A", playing_turn="turn-A")
    asyncio.run(handleAbortMessage(conn))

    assert conn.client_abort is True
    assert getattr(conn, "_queues_cleared", False) is True
    assert conn.client_is_speaking is False
    assert conn.close_after_chat is False
    conn.websocket.send.assert_awaited_once()


def test_late_abort_of_previous_turn_is_dropped():
    """Late abort from the previous turn: the playing turn is no longer the current one,
    so it must be dropped."""
    conn = _abort_conn(sentence_id="turn-B", playing_turn="turn-A")
    asyncio.run(handleAbortMessage(conn))

    assert conn.client_abort is False, "A late abort from the previous turn must not kill the new one"
    assert not getattr(conn, "_queues_cleared", False), "The queue of the new turn should not be cleared"
    conn.websocket.send.assert_not_awaited()


def test_abort_before_any_audio_is_kept():
    """Before any audio is sent (no audio_flow_control), the turn cannot be determined,
    so the original behavior applies.

    Better to interrupt once too often than to swallow a real interruption.
    """
    conn = _abort_conn(sentence_id="turn-A", playing_turn=None)
    asyncio.run(handleAbortMessage(conn))

    assert conn.client_abort is True


def test_missing_flow_control_key_is_kept():
    """audio_flow_control exists but has no sentence_id key → let it through to be safe,
    without raising."""
    conn = _abort_conn(sentence_id="turn-A", playing_turn=None)
    conn.audio_flow_control = {"packet_count": 5}
    asyncio.run(handleAbortMessage(conn))

    assert conn.client_abort is True


def test_missing_flow_control_attr_is_kept():
    """The connection object has no audio_flow_control attribute at all → let it through
    to be safe, without raising."""
    conn = _abort_conn(sentence_id="turn-A", playing_turn=None)
    del conn.audio_flow_control
    asyncio.run(handleAbortMessage(conn))

    assert conn.client_abort is True


def test_server_side_aec_abort_is_never_dropped():
    """Interruptions started by the server are based on the current state and cannot be
    late, so the staleness check must not swallow them.

    Swallowing one would leave close_after_chat True in the goodbye case and close the
    connection by mistake at LAST.
    """
    conn = _abort_conn(sentence_id="turn-B", playing_turn="turn-A", close_after_chat=True)
    asyncio.run(handleAbortMessage(conn, from_device=False))

    assert conn.client_abort is True, "The staleness check must not swallow an interruption started by the server"
    assert conn.close_after_chat is False, "Must be reset, or the connection is closed by mistake at LAST"


def test_wakeup_goodbye_is_not_closed_by_swallowed_abort():
    """If the user speaks before the first goodbye packet is sent, the connection must
    not be closed by mistake.

    no_voice_close_connect sets close_after_chat=True and then plays the goodbye. Until
    the first packet is sent, audio_flow_control still belongs to the previous turn, and
    an abort started by the server must take effect then.
    """
    conn = _abort_conn(sentence_id="turn-goodbye", playing_turn="turn-old",
                       close_after_chat=True)
    asyncio.run(handleAbortMessage(conn, from_device=False))

    assert conn.close_after_chat is False, "The connection should not be closed once the goodbye is interrupted"


def _chat_abort_conn(chunks, sentence_id, playing_turn):
    """Build a connection object that can run the real chat()."""
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.logger = _FakeLogger()
    conn.tts = SimpleNamespace(
        tts_text_queue=queue.Queue(), stored_text={},
        store_tts_text=lambda sid, text: None,
    )
    conn.dialogue = Dialogue()
    conn.dialogue.put(Message(role="system", content="你是小智。"))
    conn.config = {}
    conn.session_id = "sess"
    conn.sentence_id = sentence_id
    conn.client_abort = False
    conn.intent_type = "intent_llm"
    conn.memory = None
    conn.features = {"emoji": False}
    conn.current_speaker = None
    conn.system_introduced_speakers = set()
    conn.audio_flow_control = {"sentence_id": playing_turn}
    conn.websocket = SimpleNamespace(send=AsyncMock())
    conn.clear_queues = lambda: None
    conn.clearSpeakStatus = lambda: None

    class _LLM:
        def __init__(self, c, items):
            self.conn, self.items, self.closed = c, items, []

        def response(self, session_id, dialogue, **kw):
            try:
                for chunk in self.items:
                    yield chunk
            finally:
                self.closed.append(True)

    conn.llm = _LLM(conn, chunks)
    return conn


def test_stale_abort_dropped_but_old_task_still_exits():
    """After a stale abort is dropped, the chat task of the old turn must still exit
    because its turn does not match.

    The turn check in cancelled() does not depend on client_abort, so dropping the abort
    does not bring the old task back.
    """
    conn = _chat_abort_conn(["A1。", "A2。"], sentence_id="turn-B", playing_turn="turn-A")

    # The task of turn A starts with its own old turn, while conn.sentence_id is already
    # B
    result = ConnectionHandler.chat(conn, "A的问题", depth=0,
                                    current_sentence_id="turn-A")

    assert result is True
    # client_abort stays False after the abort is dropped
    asyncio.run(handleAbortMessage(conn, from_device=True))
    assert conn.client_abort is False

    # Important: turn A must not write assistant history or send TEXT
    sent = []
    while not conn.tts.tts_text_queue.empty():
        item = conn.tts.tts_text_queue.get_nowait()
        if getattr(item, "content_detail", None):
            sent.append(item.content_detail)
    assert sent == [], f"An expired turn must not send text, got {sent}"
    assert all(m["role"] != "assistant"
               for m in conn.dialogue.get_llm_dialogue()), "An expired turn must not write history"
    # chat returns at cancelled() on entry, so the LLM stream is never created, which is
    # a stronger guarantee
    assert conn.llm.closed == [], "Rejected on entry, so no LLM stream should be opened"


def test_stale_task_exits_even_if_abort_was_dropped_mid_stream():
    """The turn changes while streaming: dropping the stale abort must not let the old
    running task go on with its output."""
    conn = _chat_abort_conn(["A1。", "A2。", "A3。"], sentence_id="turn-A",
                            playing_turn="turn-A")

    class _SwitchLLM:
        def __init__(self, c, items):
            self.conn, self.items, self.closed = c, items, []

        def response(self, session_id, dialogue, **kw):
            try:
                for i, chunk in enumerate(self.items):
                    yield chunk
                    if i == 0:
                        # The turn changes after the first chunk, simulating that B is
                        # submitted
                        self.conn.sentence_id = "turn-B"
            finally:
                self.closed.append(True)

    conn.llm = _SwitchLLM(conn, ["A1。", "A2。", "A3。"])
    ConnectionHandler.chat(conn, "A的问题", depth=0, current_sentence_id="turn-A")

    sent = []
    while not conn.tts.tts_text_queue.empty():
        item = conn.tts.tts_text_queue.get_nowait()
        if getattr(item, "content_detail", None):
            sent.append(item.content_detail)
    assert sent == ["A1。"], f"Must stop after the turn changes, got {sent}"
    assert all(m["role"] != "assistant"
               for m in conn.dialogue.get_llm_dialogue()), "Must not write history"
    assert conn.llm.closed == [True], "The generator must be closed"

    # Now the late abort arrives (playing_turn=A, sentence_id=B) → dropped
    asyncio.run(handleAbortMessage(conn, from_device=True))
    assert conn.client_abort is False


def test_known_residual_window_after_first_audio_packet():
    """Remaining window: A's abort arrives after B's first audio packet is sent →
    flow_control already belongs to B, so it cannot be told apart and counts as a real
    interruption. This pins the current behavior, so nobody assumes the window is fully
    closed."""
    conn = _abort_conn(sentence_id="turn-B", playing_turn="turn-B")
    asyncio.run(handleAbortMessage(conn, from_device=True))

    # Current implementation: not recognized as stale, so it interrupts B
    assert conn.client_abort is True


def test_recursive_chat_without_turn_id_is_rejected():
    """depth>0 without current_sentence_id: refuses to run and does not take over the
    shared turn."""
    conn = _make_conn(["第一句。"])
    assert conn.chat("旧问题", depth=1) is None
