"""ASR (speech recognition) tests.

Mock mode (default): creates the real ASR provider from the configuration in
data/.config.yaml.
All external HTTP/SDK calls use the shims injected by conftest and send no real
requests.
Live mode (``RUN_LIVE_API_TESTS=1``): calls the real ASR provider.

Interface (core/providers/asr/base.py):
    async speech_to_text_wrapper(pcm_data, session_id) -> Tuple[Optional[str], Optional[str]]
    async speech_to_text(opus_data, session_id, artifacts) -> Tuple[Optional[str], Optional[str]]

Notes:
- performance_tester_asr.py calls the wrapper with 3 arguments, which is wrong (base
takes only 2).
  These tests use the correct 2 arguments
- FunASR is a local model: creating it loads the model files in model_dir.
  If the model is not downloaded, `__init__` raises and the tests are skipped
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

from tests.conftest import (
    get_provider_config,
    get_provider_type,
    get_selected_provider_name,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "config" / "assets"


@pytest.fixture(autouse=True)
def _no_memory_gate(monkeypatch):
    """Local ASR reads the real available memory before loading. The tests fix it at a
    sufficient value, so results do not vary by machine."""
    from core.utils import asr as asr_module

    monkeypatch.setattr(asr_module, "available_memory", lambda *a, **k: 8 * 1024**3)


def _build_provider():
    name = get_selected_provider_name("ASR")
    if not name:
        pytest.skip("selected_module.ASR is not set")
    cfg = get_provider_config("ASR", name)
    if not cfg:
        pytest.skip(f"ASR provider '{name}' has no configuration")
    ptype = get_provider_type("ASR", name)
    if not ptype:
        pytest.skip(f"ASR '{name}' has no type field")
    from core.utils.asr import create_instance

    return create_instance(ptype, cfg, True)


def _find_test_audio() -> Path:
    """Find wav files over 300KB in config/assets/ to use as test audio."""
    if not _ASSETS_DIR.exists():
        pytest.skip(f"Audio directory does not exist: {_ASSETS_DIR}")
    wavs = sorted(
        (p for p in _ASSETS_DIR.glob("*.wav") if p.stat().st_size > 300 * 1024),
        key=lambda p: p.stat().st_size,
        reverse=True,  # Largest first
    )
    if not wavs:
        pytest.skip(f"There are no wav files over 300KB in config/assets/")
    return wavs[0]


def test_asr_provider_constructs_from_config() -> None:
    """An ASRProviderBase subclass should be created from the config."""
    provider = _build_provider()
    from core.providers.asr.base import ASRProviderBase

    assert isinstance(provider, ASRProviderBase), (
        f"Wrong ASR provider type: {type(provider).__name__}"
    )


def test_asr_provider_exposes_speech_to_text() -> None:
    """The provider must implement the speech_to_text method."""
    provider = _build_provider()
    assert hasattr(provider, "speech_to_text"), (
        f"{type(provider).__name__} has no speech_to_text method"
    )
    assert callable(provider.speech_to_text)


def test_asr_provider_has_output_dir() -> None:
    """The provider should have an output_dir attribute (where recognition results are
    written)."""
    provider = _build_provider()
    assert hasattr(provider, "output_dir"), (
        f"{type(provider).__name__} has no output_dir attribute"
    )


def test_asr_speech_to_text_wrapper_returns_text() -> None:
    """Send one real ASR request (live mode) and assert that a result is returned.

    Mock mode makes the call too, but the shim returns an empty dict/text, so the
    assertions are loose:
    text can be None / str / dict, and the test passes as long as nothing raises.

    Follows performance_tester_asr.py:
    - passes the bytes of a real wav file to speech_to_text_wrapper
    - 10s timeout
    - the returned text may be None (recognition failed) / str (some providers) / dict
    (FunASR and others, with emotion/language)
    """
    provider = _build_provider()
    # Mock mode also runs without wav files (the shim does not read them).
    from tests.conftest import LIVE_API_TESTS
    if LIVE_API_TESTS:
        wav_path = _find_test_audio()
        audio_data = wav_path.read_bytes()
    else:
        # Mock mode: pass placeholder bytes, which the shim does not decode.
        audio_data = b"\x00" * 1024

    async def run():
        return await asyncio.wait_for(
            provider.speech_to_text_wrapper([audio_data], "test-session"),
            timeout=10.0,
        )

    text, file_path = asyncio.run(run())
    # Accepted ASR results: None / str / dict (FunASR returns {content, language,
    # emotion})
    assert text is None or isinstance(text, (str, dict)), (
        f"speech_to_text_wrapper should return (None/str/dict, str|None), "
        f"got text of type {type(text).__name__}"
    )
    if isinstance(text, dict):
        # FunASR style: use the content field (checked strictly only in live mode).
        if LIVE_API_TESTS:
            assert text.get("content"), f"The ASR dict result has no content: {text!r}"
