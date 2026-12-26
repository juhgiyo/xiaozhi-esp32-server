"""Buffering uplink ASR audio and trimming the preroll: no lost start while not ready,
no unlimited buildup, and the preroll is measured in bytes instead of frames."""
import asyncio
import queue
import threading
import time

from core.connection import ConnectionHandler, PENDING_AUDIO_MAX_BYTES
from core.providers.asr.dto.dto import InterfaceType
from core.utils.util import tail_bytes


def _conn():
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.asr_audio_queue = queue.Queue()
    conn._asr_ready = False
    conn._pending_audio_bytes = 0
    conn._pending_audio_lock = threading.Lock()
    return conn


def test_frames_are_kept_before_ready():
    """Frames received during initialization stay in the queue until the consumer thread
    starts"""
    conn = _conn()
    frames = [b"\x01" * 1920 for _ in range(10)]
    for frame in frames:
        conn._enqueue_audio_frame(frame)
    assert conn.asr_audio_queue.qsize() == 10
    assert conn._pending_audio_bytes == 10 * 1920


def test_oldest_frames_dropped_over_limit():
    """Drop the oldest frames above the limit: the total stays within it and the newest
    frame is still there"""
    conn = _conn()
    total = PENDING_AUDIO_MAX_BYTES // 1920 + 40
    for i in range(total):
        conn._enqueue_audio_frame(bytes([i % 256]) * 1920)

    assert conn.asr_audio_queue.qsize() <= PENDING_AUDIO_MAX_BYTES // 1920
    assert conn._pending_audio_bytes <= PENDING_AUDIO_MAX_BYTES

    tail = []
    while not conn.asr_audio_queue.empty():
        tail.append(conn.asr_audio_queue.get_nowait())
    assert tail[-1] == bytes([(total - 1) % 256]) * 1920


def test_no_limit_after_ready():
    """Once ready there is no limit, so the normal path is not affected"""
    conn = _conn()
    conn._mark_asr_ready()
    frame = b"\x03" * 1920
    total = PENDING_AUDIO_MAX_BYTES // 1920 + 100
    for _ in range(total):
        conn._enqueue_audio_frame(frame)
    assert conn.asr_audio_queue.qsize() == total
    assert conn._pending_audio_bytes == 0


def test_mark_ready_resets_counter():
    conn = _conn()
    conn._enqueue_audio_frame(b"\x04" * 1920)
    conn._mark_asr_ready()
    assert conn._asr_ready is True
    assert conn._pending_audio_bytes == 0
    # Frames already queued are not cleared and go to the consumer thread
    assert conn.asr_audio_queue.qsize() == 1


def test_empty_queue_does_not_loop():
    """If the limit is smaller than one frame, it must also exit when the queue is empty"""
    conn = _conn()
    big = b"\x05" * (PENDING_AUDIO_MAX_BYTES + 1024)
    conn._enqueue_audio_frame(big)
    assert conn.asr_audio_queue.qsize() == 1


def test_discard_queued_audio_clears_buffer():
    """Clear leftover frames from before the wake-up when a new recording turn starts"""
    conn = _conn()
    for _ in range(5):
        conn._enqueue_audio_frame(b"\x06" * 1920)
    conn.discard_queued_audio()
    assert conn.asr_audio_queue.empty()
    assert conn._pending_audio_bytes == 0


class _StubLogger:
    def bind(self, **kwargs):
        return self

    def warning(self, *args, **kwargs):
        pass

    def debug(self, *args, **kwargs):
        pass


class _LoopThread:
    """Simulates the consumer thread, with the event loop in a separate thread."""

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(timeout=2)
        self.loop.close()


def _conn_with_asr(interface_type=InterfaceType.LOCAL):
    conn = _conn()
    conn._pending_voice_stop = False
    conn.asr_audio = []
    conn.vad = object()  # VAD is available by default
    conn.logger = _StubLogger()
    conn.reset_audio_states = lambda: conn.asr_audio.clear()
    conn.asr = _FakeASR(interface_type)
    return conn


class _FakeASR:
    def __init__(self, interface_type):
        self.interface_type = interface_type
        self.stopped = []
        self.stop_requests = 0
        self.done = threading.Event()

    async def handle_voice_stop(self, conn, audio):
        self.stopped.append(list(audio))
        self.done.set()

    async def _send_stop_request(self):
        self.stop_requests += 1
        self.done.set()


def test_pending_stop_flushed_after_buffer_drained():
    """A stop received while not ready triggers one recognition after the buffer is
    drained"""
    rt = _LoopThread()
    try:
        conn = _conn_with_asr()
        conn.loop = rt.loop
        frames = [b"\x08" * 1920 for _ in range(3)]
        conn.asr_audio.extend(frames)

        conn.mark_pending_voice_stop()
        conn.flush_pending_voice_stop()

        assert conn.asr.done.wait(2)
        assert conn.asr.stopped == [frames]
        assert conn._pending_voice_stop is False
        assert conn.asr_audio == []
    finally:
        rt.close()


def test_pending_stop_waits_for_non_empty_queue():
    """Must not recognize early while frames are still in the buffer, or the end of the
    speech is lost"""
    conn = _conn_with_asr()
    conn.loop = None
    conn._enqueue_audio_frame(b"\x09" * 1920)

    conn.mark_pending_voice_stop()
    conn.flush_pending_voice_stop()

    assert conn._pending_voice_stop is True
    assert conn.asr.stopped == []


def test_pending_stop_is_single_shot():
    """The delayed recognition runs only once, and later frames do not trigger it again"""
    rt = _LoopThread()
    try:
        conn = _conn_with_asr()
        conn.loop = rt.loop
        conn.asr_audio.extend([b"\x0a" * 1920])

        conn.mark_pending_voice_stop()
        conn.flush_pending_voice_stop()
        conn.flush_pending_voice_stop()

        assert conn.asr.done.wait(2)
        assert len(conn.asr.stopped) == 1
    finally:
        rt.close()


def test_stream_pending_stop_sends_stop_request():
    """Streaming interfaces send the end request instead of calling handle_voice_stop"""
    rt = _LoopThread()
    try:
        conn = _conn_with_asr(InterfaceType.STREAM)
        conn.loop = rt.loop

        conn.mark_pending_voice_stop()
        conn.flush_pending_voice_stop()

        assert conn.asr.done.wait(2)
        assert conn.asr.stop_requests == 1
        assert conn.asr.stopped == []
    finally:
        rt.close()


def test_discard_clears_pending_stop():
    """When a new recording turn starts, the pending stop of the previous turn is
    dropped too"""
    conn = _conn_with_asr()
    conn.mark_pending_voice_stop()
    conn.discard_queued_audio()
    assert conn._pending_voice_stop is False


def test_consumer_discards_frames_when_vad_missing(monkeypatch):
    """Drop whole frames when VAD is not loaded, or handleAudioMessage raises an
    AttributeError for every frame"""
    from core.providers.asr import base as asr_base

    processed = []

    async def _fake_handle(conn, message):
        processed.append(message)

    monkeypatch.setattr(asr_base, "handleAudioMessage", _fake_handle)

    rt = _LoopThread()
    conn = _conn_with_asr()
    conn.loop = rt.loop
    conn.stop_event = threading.Event()
    conn.vad = None
    for index in range(3):
        conn.asr_audio_queue.put(bytes([index]) * 1920)

    thread = threading.Thread(
        target=asr_base.ASRProviderBase.asr_text_priority_thread,
        args=(None, conn),
        daemon=True,
    )
    try:
        thread.start()
        deadline = time.monotonic() + 5
        while not conn.asr_audio_queue.empty() and time.monotonic() < deadline:
            time.sleep(0.01)
        assert conn.asr_audio_queue.empty(), "Frames were not consumed when there was no VAD"
        assert processed == []
        assert thread.is_alive()
    finally:
        conn.stop_event.set()
        thread.join(timeout=2)
        rt.close()


def test_consumer_thread_survives_flush_error(monkeypatch):
    """An exception in the delayed recognition affects only this turn. The consumer
    thread must go on consuming later frames"""
    from core.providers.asr import base as asr_base

    processed = []
    all_done = threading.Event()

    async def _fake_handle(conn, message):
        processed.append(message)
        if len(processed) >= 3:
            all_done.set()

    monkeypatch.setattr(asr_base, "handleAudioMessage", _fake_handle)

    rt = _LoopThread()
    conn = _conn_with_asr()
    conn.loop = rt.loop
    conn.stop_event = threading.Event()

    attempts = []

    def _boom():
        attempts.append(1)
        raise RuntimeError("stub: delayed recognition failed")

    conn.flush_pending_voice_stop = _boom
    for index in range(3):
        conn.asr_audio_queue.put(bytes([index]) * 1920)

    # The method uses only conn, so no real provider instance is needed
    thread = threading.Thread(
        target=asr_base.ASRProviderBase.asr_text_priority_thread,
        args=(None, conn),
        daemon=True,
    )
    try:
        thread.start()
        assert all_done.wait(5), f"Not all frames were consumed: {len(processed)}/3"
        assert attempts, "flush was not called, so the test does not cover the wiring"
        assert thread.is_alive(), "The consumer thread exited after flush raised an exception"
    finally:
        conn.stop_event.set()
        thread.join(timeout=2)
        rt.close()


def test_preroll_trims_by_bytes_and_keeps_frame_granularity():
    """Uplink packets can have any length: trimming by frame count would make the
    preroll duration drift. After trimming, frames for streaming ASR are still 60ms"""
    frames = [b"\x01\x02" * 2000 for _ in range(10)]  # 10 packets × 4000B
    kept = tail_bytes(frames)  # 600ms by default
    assert sum(len(f) for f in kept) == 19200
    assert [len(f) for f in kept] == [1920] * 10

    assert sum(len(f) for f in tail_bytes(frames, preroll_ms=120)) == 3840
    assert tail_bytes([]) == []
    small = [b"\x07\x08" * 10]
    assert tail_bytes(small) == small
