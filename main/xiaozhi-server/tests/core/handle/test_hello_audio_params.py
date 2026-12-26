"""hello audio negotiation: the frame format depends only on whether format is pcm. The
sample rate and welcome always use the config values"""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.handle.helloHandle import handleHelloMessage


class _FakeLogger:
    def bind(self, **_kwargs):
        return self

    def info(self, *_args, **_kwargs):
        pass

    def warning(self, *_args, **_kwargs):
        pass

    def debug(self, *_args, **_kwargs):
        pass

    def error(self, *_args, **_kwargs):
        pass


class _FakeWebSocket:
    def __init__(self):
        self.sent = []

    async def send(self, payload):
        self.sent.append(payload)


def _make_conn(**overrides):
    conn = type("FakeConn", (), {})()
    conn.logger = _FakeLogger()
    conn.websocket = _FakeWebSocket()
    conn.audio_format = "opus"
    conn.sample_rate = 24000
    conn.tts = None
    conn.welcome_msg = {
        "type": "hello",
        "audio_params": {"format": "opus", "sample_rate": 24000},
    }
    for key, value in overrides.items():
        setattr(conn, key, value)
    return conn


def _hello(conn, audio_params):
    asyncio.run(handleHelloMessage(conn, {"type": "hello", "audio_params": audio_params}))
    return conn


@pytest.mark.parametrize(
    "declared, expected_format, encoder_synced",
    [
        ("pcm", "pcm", True),
        ("PCM", "pcm", True),  # Upper and lower case are normalized
        ("opus", "opus", False),
        ("mp3", "opus", False),  # An unknown format changes nothing and keeps the default
        (None, "opus", False),
    ],
)
def test_only_pcm_switches_format_and_syncs_encoder(declared, expected_format, encoder_synced):
    """The default is already opus (connection.__init__), so only pcm needs switching
    and updating the TTS encoder"""
    tts = Mock()
    conn = _make_conn(tts=tts)
    _hello(conn, {"format": declared})

    assert conn.audio_format == expected_format
    assert tts.ensure_encoder.called is encoder_synced


def test_config_is_single_source_of_truth():
    """hello only reads config: pcm negotiation echoes format=pcm, the sample rate is
    always the config value, and what the client declares is not stored"""
    conn = _make_conn(sample_rate=24000)
    original_audio_params = conn.welcome_msg["audio_params"]
    _hello(conn, {"format": "pcm", "sample_rate": 48000})

    sent = json.loads(conn.websocket.sent[-1])
    assert sent["audio_params"] == {"format": "pcm", "sample_rate": 24000}
    assert conn.sample_rate == 24000
    # The echo replaces only the top level and does not change nested objects of the
    # original welcome_msg
    assert original_audio_params == {"format": "opus", "sample_rate": 24000}


def test_opus_welcome_echoes_config_value():
    """With opus, welcome still echoes the original config values"""
    conn = _make_conn(sample_rate=24000)
    _hello(conn, {"format": "opus", "sample_rate": 48000})

    sent = json.loads(conn.websocket.sent[-1])
    assert sent["audio_params"] == {"format": "opus", "sample_rate": 24000}


def test_consecutive_connections_no_cross_talk():
    """Two connections, first pcm then opus: the second welcome still echoes the
    original config values (no cross-talk)"""
    shared_audio_params = {"format": "opus", "sample_rate": 24000}

    conn1 = _make_conn()
    conn1.welcome_msg = {**conn1.welcome_msg, "audio_params": shared_audio_params}
    _hello(conn1, {"format": "pcm"})
    assert json.loads(conn1.websocket.sent[-1])["audio_params"]["format"] == "pcm"
    # Top-level replacement must not change shared nested objects
    assert shared_audio_params == {"format": "opus", "sample_rate": 24000}

    conn2 = _make_conn()
    conn2.welcome_msg = {**conn2.welcome_msg, "audio_params": shared_audio_params}
    _hello(conn2, {"format": "opus"})
    sent = json.loads(conn2.websocket.sent[-1])
    assert sent["audio_params"] == {"format": "opus", "sample_rate": 24000}


@pytest.mark.parametrize(
    "tts_state, expect_sync",
    [
        (None, False),  # hello arrives before the components are initialized
        (SimpleNamespace(conn=None, ensure_encoder=Mock()), False),  # In-between state: tts is assigned but open has not run
        (Mock(), True),  # open_audio_channels has bound conn
    ],
    ids=["no-tts", "unbound-tts", "bound-tts"],
)
def test_encoder_sync_requires_bound_tts(tts_state, expect_sync):
    """The in-between state is skipped, and open_audio_channels creates the encoder in
    the negotiated format"""
    conn = _make_conn(tts=tts_state)
    _hello(conn, {"format": "pcm"})

    assert conn.audio_format == "pcm"
    if tts_state is not None:
        assert tts_state.ensure_encoder.called is expect_sync


def test_missing_audio_params_keeps_default():
    conn = _make_conn()
    _hello(conn, None)

    assert conn.audio_format == "opus"
