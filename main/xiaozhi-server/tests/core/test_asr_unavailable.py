"""When ASR is not ready (out of memory), connection initialization must not stop the
other components."""
import asyncio
import json

from core import connection as connection_module
from core.connection import ConnectionHandler
from core.providers.asr.dto.dto import InterfaceType


class _Logger:
    def bind(self, **kwargs):
        return self

    def error(self, msg):
        self.error_msg = msg

    def info(self, msg):
        pass

    def debug(self, msg):
        pass

    def warning(self, msg):
        self.warning_msg = msg


class _Tts:
    async def open_audio_channels(self, conn):
        pass


def _conn():
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.asr = None
    conn.tts = _Tts()
    conn.need_bind = False
    conn.config = {"selected_module": {}}
    conn.vad = None
    conn._vad = object()
    conn._asr_ready = False
    conn._asr_load_failed = False
    conn.loop = asyncio.new_event_loop()
    for name in (
        "_initialize_memory",
        "_initialize_intent",
        "_init_report_threads",
        "_init_prompt_enhancement",
        "_inject_tool_call_fewshot",
    ):
        setattr(conn, name, lambda n=name: calls.append(n))
    conn._initialize_asr = lambda: None
    conn._initialize_voiceprint = lambda: calls.append("_initialize_voiceprint")
    return conn


calls = []


def test_asr_unavailable_keeps_other_components(monkeypatch):
    """If ASR cannot be created, skip the recognition steps and still initialize
    memory/intent/reporting"""
    calls.clear()
    conn = _conn()
    monkeypatch.setattr(connection_module, "build_module_string", lambda *a: "")
    monkeypatch.setattr(connection_module, "create_connection_logger", lambda *a: _Logger())
    monkeypatch.setattr(
        connection_module.asyncio,
        "run_coroutine_threadsafe",
        lambda coro, loop: coro.close(),
    )

    conn._initialize_components()

    assert conn.asr is None
    assert conn._asr_ready is False
    assert conn._asr_load_failed is True
    assert "ASR is not ready" in conn.logger.error_msg
    assert "_initialize_voiceprint" not in calls
    assert "_initialize_memory" in calls
    assert "_init_report_threads" in calls
    conn.loop.close()


def test_asr_init_exception_marks_failed(monkeypatch):
    """An exception while creating ASR (such as a wrong type) also counts as
    unavailable. The connection must not go silent"""
    calls.clear()
    conn = _conn()

    def _boom():
        raise ValueError("Unsupported ASR type: fun_locl")

    conn._initialize_asr = _boom
    monkeypatch.setattr(connection_module, "build_module_string", lambda *a: "")
    monkeypatch.setattr(connection_module, "create_connection_logger", lambda *a: _Logger())
    monkeypatch.setattr(
        connection_module.asyncio,
        "run_coroutine_threadsafe",
        lambda coro, loop: coro.close(),
    )

    conn._initialize_components()

    assert conn.asr is None
    assert conn._asr_ready is False
    assert conn._asr_load_failed is True
    assert "ASR is not ready" in conn.logger.error_msg
    assert "_initialize_memory" in calls
    conn.loop.close()


def test_ready_is_set_after_consumer_channel_opened(monkeypatch):
    """ready must be set after the consumer thread is scheduled, or the queue accepts
    frames without a limit first"""
    order = []

    class _Asr:
        interface_type = InterfaceType.LOCAL

        async def prepare(self):
            pass

        async def open_audio_channels(self, conn):
            pass

    class _Future:
        def result(self, timeout=None):
            return None

    conn = _conn()
    conn._initialize_asr = lambda: _Asr()
    conn._initialize_voiceprint = lambda: order.append("voiceprint")
    conn._mark_asr_ready = lambda: order.append("ready")
    monkeypatch.setattr(connection_module, "build_module_string", lambda *a: "")
    monkeypatch.setattr(connection_module, "create_connection_logger", lambda *a: _Logger())

    def _schedule(coro, loop):
        if "open_audio_channels" in coro.__qualname__:
            order.append("channels")
        coro.close()
        return _Future()

    monkeypatch.setattr(connection_module.asyncio, "run_coroutine_threadsafe", _schedule)

    conn._initialize_components()

    assert order.index("channels") < order.index("ready")
    conn.loop.close()


class _Ws:
    def __init__(self):
        self.sent = []

    async def send(self, payload):
        self.sent.append(json.loads(payload))


def test_notice_asr_unavailable_reaches_device():
    """When ASR is unavailable, send one assistant text without triggering tts
    start/stop (or push-to-talk devices clear the screen when they return to Idle)"""
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.websocket = _Ws()
    conn.session_id = "sid"
    conn.config = {}
    conn.logger = _Logger()
    conn.sentence_id = 0
    conn.client_is_speaking = False
    conn.audio_rate_controller = None

    asyncio.run(conn._notice_asr_unavailable())

    msgs = conn.websocket.sent
    assert len(msgs) == 1
    assert msgs[0]["type"] == "tts"
    assert msgs[0]["state"] == "sentence_start"
    assert "Speech recognition is not available" in msgs[0]["text"]


def _pending_conn(failed):
    """Build a connection where ASR is None. failed tells a known failure from one that
    is still loading."""
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.websocket = _Ws()
    conn.session_id = "sid"
    conn.config = {}
    conn.logger = _Logger()
    conn.sentence_id = 0
    conn.client_is_speaking = False
    conn.audio_rate_controller = None
    conn.asr = None
    conn._pending_voice_stop = False
    conn._asr_load_failed = failed
    return conn


def test_pending_stop_notice_sent_after_device_idle():
    """The device is already Idle when the button is released, so a message sent then is
    not cleared from the screen"""
    from core.handle.textHandler.listenMessageHandler import ListenTextMessageHandler

    conn = _pending_conn(failed=True)
    asyncio.run(ListenTextMessageHandler().handle(conn, {"state": "stop"}))

    assert conn._pending_voice_stop is True
    msgs = conn.websocket.sent
    assert len(msgs) == 1
    assert msgs[0]["state"] == "sentence_start"
    assert "Speech recognition is not available" in msgs[0]["text"]


def test_loading_asr_keeps_stop_without_notice():
    """While still loading, only record pending: recognition may succeed later, so do
    not say "unavailable" yet"""
    from core.handle.textHandler.listenMessageHandler import ListenTextMessageHandler

    conn = _pending_conn(failed=False)
    asyncio.run(ListenTextMessageHandler().handle(conn, {"state": "stop"}))

    assert conn._pending_voice_stop is True
    assert conn.websocket.sent == []
