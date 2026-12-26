"""TTS (speech synthesis) tests.

Mock mode (default): creates the real TTS provider from the configuration in
data/.config.yaml.
All external HTTP/SDK calls use the shims injected by conftest and send no real
requests.
Live mode (``RUN_LIVE_API_TESTS=1``): calls the real TTS provider.

Interface (core/providers/tts/base.py):
    text_to_speak(text, output_file) -> asynchronous, writes the synthesized audio to
    output_file

Notes:
- The 3 construction tests do not depend on cloud services. The fourth,
test_tts_text_to_speak_writes_nonempty_file, is the one that tests the whole path and
sends real HTTP requests.
  - In mock mode, the fourth test has loose assertions: the file only has to exist (the
  shim creates an empty one), and size > 0 is not required. Live mode strictly checks
  size > 0.
"""
from __future__ import annotations

import asyncio
import os
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.conftest import (
    LIVE_API_TESTS,
    get_provider_config,
    get_provider_type,
    get_selected_provider_name,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def _build_provider():
    name = get_selected_provider_name("TTS")
    if not name:
        pytest.skip("selected_module.TTS is not set")
    cfg = get_provider_config("TTS", name)
    if not cfg:
        pytest.skip(f"TTS provider '{name}' has no configuration")
    ptype = get_provider_type("TTS", name)
    if not ptype:
        pytest.skip(f"TTS '{name}' has no type field")
    from core.utils.tts import create_instance

    return create_instance(ptype, cfg, True)


def test_tts_provider_constructs_from_config() -> None:
    """A TTSProviderBase subclass should be created from the config."""
    provider = _build_provider()
    from core.providers.tts.base import TTSProviderBase

    assert isinstance(provider, TTSProviderBase), (
        f"Wrong TTS provider type: {type(provider).__name__}"
    )


def test_tts_provider_exposes_to_tts() -> None:
    """The provider must implement to_tts or to_tts_stream."""
    provider = _build_provider()
    has_sync = hasattr(provider, "to_tts") and callable(provider.to_tts)
    has_stream = hasattr(provider, "to_tts_stream") and callable(
        provider.to_tts_stream
    )
    assert has_sync or has_stream, (
        f"{type(provider).__name__} has no to_tts / to_tts_stream method"
    )


def test_tts_provider_has_output_dir() -> None:
    """The provider should have an output_file attribute (where the synthesized audio is
    written)."""
    provider = _build_provider()
    assert hasattr(provider, "output_file"), (
        f"{type(provider).__name__} has no output_file attribute"
    )
    assert isinstance(provider.output_file, str)
    assert provider.output_file, "output_file should not be empty"


def test_tts_text_to_speak_writes_file() -> None:
    """Mock mode: assert only that the file exists. Live mode: assert size > 0.

    Follows the implementation in performance_tester_tts.py:
    - mock conn（sample_rate/audio_format/stop_event/client_abort/headers）
      and opus_encoder (a SimpleNamespace stand-in is enough)
    - generate_filename() gives the output path
    - text_to_speak() calls the cloud service asynchronously and writes the file
    - 10s timeout
    - deletes the test file afterwards, so tmp/ does not fill up
    """
    provider = _build_provider()

    # Session-based streaming TTS (activate_session) needs a real long-lived connection.
    # text_to_speak only sends the session request, and an async listener task receives
    # the stream. It does not write a file synchronously, so this test does not apply.
    if getattr(provider, "activate_session", None) is not None:
        pytest.skip(
            f"Session-based streaming TTS '{type(provider).__name__}' needs a real connection, "
            "so the file test does not apply"
        )

    # Follows performance_tester_tts.py: some providers read self.conn.sample_rate and
    # similar internally
    if not hasattr(provider, "conn") or provider.conn is None:
        provider.conn = SimpleNamespace(
            sample_rate=16000,
            audio_format="pcm",
            stop_event=threading.Event(),
            client_abort=False,
            headers={},
            sentence_id="test-sentence",  # Needed by session-based TTS such as huoshan_double_stream
        )
    if not hasattr(provider, "opus_encoder") or provider.opus_encoder is None:
        provider.opus_encoder = SimpleNamespace()

    out_file = provider.generate_filename()
    try:
        async def run():
            await asyncio.wait_for(
                provider.text_to_speak("测试一下", out_file),
                timeout=10.0,
            )

        asyncio.run(run())

        assert os.path.exists(out_file), f"The output file does not exist: {out_file}"
        if LIVE_API_TESTS:
            assert os.path.getsize(out_file) > 0, f"The output file is empty: {out_file}"
    finally:
        if os.path.exists(out_file):
            try:
                os.remove(out_file)
            except OSError:
                pass
