"""Regression tests for making qwen3_asr_flash / vosk asynchronous: the event loop must
stay responsive during recognition.

``tests/conftest.py`` replaces ``asyncio.sleep`` with an empty function, so all waiting
uses ``loop.call_later``.
baidu is not covered: ``baidu-aip`` does not declare its ``chardet`` dependency, so
``import aip`` fails in a clean environment.
"""

import asyncio
import time
from types import SimpleNamespace

from core.providers.asr import qwen3_asr_flash as qwen3_asr
from core.providers.asr import vosk as vosk_asr

BLOCK_SEC = 0.5      # How long the stub blocks synchronously
MAX_LOOP_GAP = 0.25  # When it really blocks, gap ≈ BLOCK_SEC
HEARTBEAT_SEC = 0.01


def _delay(seconds):
    """Waits without asyncio.sleep, which conftest has emptied."""

    async def _wait():
        loop = asyncio.get_running_loop()
        fut = loop.create_future()

        def _resolve():
            if not fut.done():
                fut.set_result(None)

        loop.call_later(seconds, _resolve)
        await fut

    return _wait()


class _LoopHeartbeat:
    """Measures the longest stall of the event loop."""

    def __init__(self, interval=HEARTBEAT_SEC):
        self._interval = interval
        self._loop = asyncio.get_running_loop()
        self.max_gap = 0.0
        self._last = time.monotonic()
        self._handle = self._loop.call_later(interval, self._tick)

    def _tick(self):
        now = time.monotonic()
        self.max_gap = max(self.max_gap, now - self._last)
        self._last = now
        self._handle = self._loop.call_later(self._interval, self._tick)

    def stop(self):
        self._handle.cancel()


async def _run_and_measure(coro):
    """Run coro and return (result, longest event loop stall). Yields one more round at
    the end, or the blocking would not be recorded."""
    hb = _LoopHeartbeat()
    try:
        result = await coro
        await _delay(HEARTBEAT_SEC * 3)
    finally:
        hb.stop()
    return result, hb.max_gap


# ------------------------------------------------------ qwen3_asr_flash


class _StubAioMultiModalConversation:
    """Stand-in: returns an async generator that simulates a streaming response."""

    calls = []

    @staticmethod
    async def call(**kwargs):
        _StubAioMultiModalConversation.calls.append(kwargs)

        async def stream():
            for _ in range(3):
                await _delay(BLOCK_SEC / 3)
                yield {
                    "output": {
                        "choices": [
                            {"message": SimpleNamespace(content=[{"text": "你好"}])}
                        ]
                    }
                }

        return stream()


async def test_qwen3_asr_request_non_blocking(tmp_path, monkeypatch):
    import dashscope

    monkeypatch.setattr(
        dashscope, "AioMultiModalConversation", _StubAioMultiModalConversation
    )
    _StubAioMultiModalConversation.calls = []

    provider = qwen3_asr.ASRProvider(
        dict(api_key="secret-key", output_dir=str(tmp_path)), True
    )
    artifacts = SimpleNamespace(
        temp_path=str(tmp_path / "a.wav"), file_path=str(tmp_path / "a.wav")
    )

    (text, _), gap = await _run_and_measure(
        provider.speech_to_text([b""], "session", artifacts)
    )

    assert text == "你好"
    assert gap < MAX_LOOP_GAP, "qwen3 ASR blocked the event loop (%.3fs)" % gap
    assert _StubAioMultiModalConversation.calls[0]["stream"] is True
    assert _StubAioMultiModalConversation.calls[0]["api_key"] == "secret-key"


async def test_qwen3_asr_does_not_write_global_api_key(tmp_path, monkeypatch):
    """Must not write the module-level dashscope.api_key."""
    import dashscope

    monkeypatch.setattr(
        dashscope, "AioMultiModalConversation", _StubAioMultiModalConversation
    )
    monkeypatch.setattr(dashscope, "api_key", "sentinel", raising=False)
    _StubAioMultiModalConversation.calls = []

    provider = qwen3_asr.ASRProvider(
        dict(api_key="secret-key", output_dir=str(tmp_path)), True
    )
    artifacts = SimpleNamespace(
        temp_path=str(tmp_path / "a.wav"), file_path=str(tmp_path / "a.wav")
    )
    await provider.speech_to_text([b""], "session", artifacts)

    assert dashscope.api_key == "sentinel"


async def test_qwen3_asr_total_timeout(tmp_path, monkeypatch):
    """Timeout for the total duration of one recognition."""
    import dashscope

    monkeypatch.setattr(
        dashscope, "AioMultiModalConversation", _StubAioMultiModalConversation
    )
    monkeypatch.setattr(qwen3_asr, "RECOGNIZE_TIMEOUT", 0.2)
    _StubAioMultiModalConversation.calls = []

    provider = qwen3_asr.ASRProvider(
        dict(api_key="secret-key", output_dir=str(tmp_path)), True
    )
    artifacts = SimpleNamespace(
        temp_path=str(tmp_path / "a.wav"), file_path=str(tmp_path / "a.wav")
    )

    started = time.monotonic()
    (text, _), _gap = await _run_and_measure(
        provider.speech_to_text([b""], "session", artifacts)
    )
    elapsed = time.monotonic() - started

    assert text == ""
    assert elapsed < BLOCK_SEC, "The total timeout did not take effect (took %.3fs)" % elapsed


# ----------------------------------------------------------------- vosk


async def test_vosk_recognition_non_blocking(tmp_path):
    class FakeRecognizer:
        def AcceptWaveform(self, chunk):
            time.sleep(BLOCK_SEC / 4)
            return True

        def Result(self):
            return '{"text": "你好"}'

        def FinalResult(self):
            return '{"text": ""}'

    # Bypass the model loading in __init__
    provider = vosk_asr.ASRProvider.__new__(vosk_asr.ASRProvider)
    provider.model = object()
    provider.recognizer = FakeRecognizer()
    provider.output_dir = str(tmp_path)

    artifacts = SimpleNamespace(
        pcm_bytes=b"\x00" * 8000, file_path=str(tmp_path / "a.pcm")
    )

    (text, _), gap = await _run_and_measure(
        provider.speech_to_text([b""], "session", artifacts)
    )

    assert "你好" in text
    assert gap < MAX_LOOP_GAP, "vosk recognition blocked the event loop (%.3fs)" % gap
