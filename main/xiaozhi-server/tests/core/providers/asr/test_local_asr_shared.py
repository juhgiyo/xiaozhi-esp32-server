"""Shared instance behavior of local ASR: capturing stdout, fun_local concurrency, and
sherpa decoding off the event loop.

All tests use stub models and load no real weights.
"""
import asyncio
import sys
import threading
import time
import types
from types import SimpleNamespace

import pytest

from core.providers.asr import utils as asr_utils
from core.providers.asr.utils import CaptureOutput


def _ensure_modelscope_stub():
    """If modelscope is not installed in the test environment, provide an empty version
    so the provider module can be imported."""
    try:
        import modelscope.hub.file_download  # noqa: F401
    except Exception:
        modelscope = types.ModuleType("modelscope")
        hub = types.ModuleType("modelscope.hub")
        file_download = types.ModuleType("modelscope.hub.file_download")
        file_download.model_file_download = lambda **kwargs: None
        modelscope.hub = hub
        hub.file_download = file_download
        sys.modules["modelscope"] = modelscope
        sys.modules["modelscope.hub"] = hub
        sys.modules["modelscope.hub.file_download"] = file_download


_ensure_modelscope_stub()

from core.providers.asr import executor as asr_executor  # noqa: E402
from core.providers.asr import fun_local  # noqa: E402
from core.providers.asr import sherpa_onnx_local as sherpa  # noqa: E402


# ---------------------------------------------------------------- CaptureOutput


def test_capture_is_per_thread():
    """Two threads capture separately: they do not block each other or mix output"""
    real_stdout = sys.stdout
    barrier = threading.Barrier(2)
    outputs = {}

    def worker(name):
        with CaptureOutput() as cap:
            print(f"{name}-head")
            # Running one after the other would make the barrier time out
            barrier.wait(timeout=5)
            print(f"{name}-tail")
        outputs[name] = cap.output

    threads = [
        threading.Thread(target=worker, args=(n,), daemon=True) for n in ("a", "b")
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5)
        assert not t.is_alive(), "A thread is stuck in CaptureOutput"

    assert sys.stdout is real_stdout, "sys.stdout was not restored to the object from before"
    assert not getattr(sys.stdout, "closed", False), "sys.stdout points to a closed stream"
    assert "a-head" in outputs["a"] and "b-tail" not in outputs["a"]
    assert "b-head" in outputs["b"] and "a-tail" not in outputs["b"]
    print("after-capture")  # Raises ValueError if it was not restored


def test_capture_restores_stdout_on_exception():
    """stdout must also be restored if the with body raises, or all later builds hang."""
    real_stdout = sys.stdout
    with pytest.raises(RuntimeError):
        with CaptureOutput():
            print("boom")
            raise RuntimeError("stub: build failed")

    assert sys.stdout is real_stdout
    print("after-exception")


def test_nested_capture_collects_into_innermost():
    """Nested in the same thread: the inner one gets only its own output, and the outer
    one still sees everything"""
    real_stdout = sys.stdout
    with CaptureOutput() as outer:
        print("outer-1")
        with CaptureOutput() as inner:
            print("inner")
        print("outer-2")

    assert "inner" in inner.output and "outer-1" not in inner.output
    assert "inner" in outer.output and "outer-1" in outer.output
    assert sys.stdout is real_stdout


def test_capture_logs_under_caller_tag(monkeypatch):
    """Build output must be logged under the caller's module name, so it can be found
    when filtering logs by tag."""
    tags = []

    class _Recorder:
        def bind(self, **kwargs):
            tags.append(kwargs.get("tag"))
            return self

        def info(self, _msg):
            return None

    monkeypatch.setattr(asr_utils, "logger", _Recorder())

    with CaptureOutput("core.providers.asr.fun_local"):
        print("build noise")

    assert tags == ["core.providers.asr.fun_local"]


# ------------------------------------------------------------------- fun_local


class _StubModel:
    def __init__(self, delay=0.2, fail_times=0, barrier_size=None):
        self.delay = delay
        self.fail_times = fail_times
        self.calls = 0
        self.active = 0
        self.max_active = 0
        self._lock = threading.Lock()
        # Uses a barrier instead of total time: running one after the other times out
        self._barrier = threading.Barrier(barrier_size) if barrier_size else None

    def generate(self, **kwargs):
        with self._lock:
            self.calls += 1
            failing = self.fail_times > 0
            if failing:
                self.fail_times -= 1
        if failing:
            raise OSError("stub: simulated read failure")
        with self._lock:
            self.active += 1
            self.max_active = max(self.max_active, self.active)
        try:
            if self._barrier is not None:
                self._barrier.wait(timeout=5)
            else:
                time.sleep(self.delay)
        finally:
            with self._lock:
                self.active -= 1
        return [{"text": "你好"}]


def _make_fun_provider(delay=0.2, fail_times=0, barrier_size=None):
    provider = fun_local.ASRProvider.__new__(fun_local.ASRProvider)
    provider.model = _StubModel(delay, fail_times, barrier_size)
    provider.language = "auto"
    return provider


def _artifacts(cls):
    return cls.AudioArtifacts(
        pcm_frames=[b"\x00" * 320],
        pcm_bytes=b"\x00" * 320,
        file_path=None,
        temp_path=None,
    )


async def test_shared_instance_inference_runs_concurrently():
    """Shared instances are not serialized: inference should run on as many threads as
    the CPU pool has, without queueing"""
    concurrency = min(5, asr_executor.CPU_MAX_WORKERS)
    if concurrency < 2:
        pytest.skip("The CPU pool has only 1 thread, so concurrency cannot be verified")

    provider = _make_fun_provider(barrier_size=concurrency)
    artifacts = _artifacts(fun_local.ASRProvider)

    results = await asyncio.gather(
        *[
            provider.speech_to_text(None, f"session-{i}", artifacts)
            for i in range(concurrency)
        ]
    )

    assert provider.model.calls == concurrency
    assert provider.model.max_active == concurrency, "Inference was serialized (concurrency did not reach the CPU pool limit)"
    assert not provider.model._barrier.broken
    assert all(text["content"] == "你好" for text, _ in results)


async def test_retry_awaits_asyncio_sleep(monkeypatch):
    """Waiting to retry must use asyncio.sleep (conftest has replaced it with an empty
    version, so only the call can be observed)"""
    delays = []

    async def _spy_sleep(seconds):
        delays.append(seconds)

    monkeypatch.setattr(fun_local.asyncio, "sleep", _spy_sleep)

    provider = _make_fun_provider(delay=0, fail_times=1)
    text, _ = await provider.speech_to_text(None, "session-0", _artifacts(fun_local.ASRProvider))

    assert provider.model.calls == 2, "Should retry once after one failure"
    assert text["content"] == "你好"
    assert delays == [fun_local.RETRY_DELAY], "The retry delay did not use asyncio.sleep"


# ------------------------------------------------------------ sherpa_onnx_local


def _make_sherpa_provider(decode_delay=0.3, text="你好"):
    provider = sherpa.ASRProvider.__new__(sherpa.ASRProvider)

    def _slow_decode(file_path: str) -> str:
        time.sleep(decode_delay)
        return text

    provider._decode = _slow_decode
    return provider


def test_decode_does_not_block_event_loop():
    # Decoding takes 0.6s and the timer 0.1s: with a blocking implementation the timer
    # fires only at 0.6s, which leaves room for slow runs
    provider = _make_sherpa_provider(decode_delay=0.6)
    artifacts = SimpleNamespace(file_path="tmp/fake.wav")

    async def run():
        loop = asyncio.get_running_loop()
        fired = []
        t0 = time.monotonic()
        # conftest replaced asyncio.sleep with an empty version, so a timer is used to
        # observe the event loop
        timer = loop.call_later(0.1, lambda: fired.append(time.monotonic() - t0))
        try:
            result = await provider.speech_to_text(None, "session-0", artifacts)
        finally:
            timer.cancel()
        return result, fired

    (text, file_path), fired = asyncio.run(run())

    assert text == "你好"
    assert file_path == "tmp/fake.wav"
    assert fired, "The 0.1s timer did not fire before decoding finished, so decoding blocked the event loop"
    assert fired[0] < 0.4, f"Decoding blocked the event loop, the timer fired only after {fired[0]:.2f}s"


def test_decode_error_returns_empty_text():
    provider = sherpa.ASRProvider.__new__(sherpa.ASRProvider)

    def _boom(file_path: str) -> str:
        raise OSError("stub: failed to read the file")

    provider._decode = _boom
    artifacts = SimpleNamespace(file_path="tmp/fake.wav")

    text, file_path = asyncio.run(provider.speech_to_text(None, "session-0", artifacts))
    assert text == ""
    assert file_path == "tmp/fake.wav"
