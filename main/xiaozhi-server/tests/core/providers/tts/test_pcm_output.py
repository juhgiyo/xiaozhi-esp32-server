"""TTS frame output: how the PCM framer behaves, and the encoder following the result of
the hello negotiation"""

import asyncio
from types import SimpleNamespace

import pytest

from core.providers.tts.base import TTSProviderBase
from core.utils.opus_encoder_utils import OpusEncoderUtils
from core.utils.pcm_encoder_utils import PcmFrameEncoder


class _StubTTS(TTSProviderBase):
    """Keeps only the encoder logic, without network or threads"""

    def __init__(self):
        super().__init__({"output_dir": "."}, False)
        self.voice = "stub"

    async def text_to_speak(self, text, output_file):  # pragma: no cover
        return b""

    def tts_text_priority_thread(self):  # pragma: no cover
        pass

    def _audio_play_priority_thread(self):  # pragma: no cover
        pass


def _open(tts, **conn_attrs):
    conn = SimpleNamespace(**conn_attrs)
    asyncio.run(tts.open_audio_channels(conn))
    return conn


@pytest.mark.parametrize(
    "kwargs",
    [
        {"sample_rate": 0},  # frame_bytes <= 0 would make the framing while loop never advance
        {"sample_rate": 24000, "frame_size_ms": 0},
        {"sample_rate": 24000, "channels": 0},
    ],
)
def test_invalid_frame_params_raise(kwargs):
    with pytest.raises(ValueError):
        PcmFrameEncoder(**kwargs)


def test_framing_is_fixed_60ms():
    encoder = PcmFrameEncoder(sample_rate=24000)
    assert encoder.frame_bytes == 2880

    frames = []
    encoder.encode_pcm_to_opus_stream(b"\x01\x02" * 2880, callback=frames.append)
    assert [len(f) for f in frames] == [2880, 2880]

    # A remainder shorter than one frame stays in the buffer and is not sent early. At
    # the end of the sentence it is padded with silence and sent
    frames.clear()
    encoder.encode_pcm_to_opus_stream(b"\x03\x04" * 100, callback=frames.append)
    assert frames == []
    assert len(encoder.buffer) == 200

    encoder.encode_pcm_to_opus_stream(b"", end_of_stream=True, callback=frames.append)
    assert len(frames) == 1
    assert frames[0][:200] == b"\x03\x04" * 100
    assert frames[0][200:] == b"\x00" * (2880 - 200)

    # reset_state / close only clear the remainder and can be called repeatedly
    encoder.encode_pcm_to_opus_stream(b"\x05\x06" * 100)
    encoder.reset_state()
    encoder.close()
    assert encoder.buffer == bytearray()


def test_encoder_switches_with_format():
    """open_audio_channels runs before hello: rebuilt after the format changes, with the
    sample rate always from conn.sample_rate"""
    tts = _StubTTS()
    conn = _open(tts, audio_format="opus", sample_rate=24000)
    assert isinstance(tts.opus_encoder, OpusEncoderUtils)

    # Format unchanged: not rebuilt
    before = tts.opus_encoder
    tts.ensure_encoder()
    assert tts.opus_encoder is before

    # Switched to PCM: replaced by the pass-through framer
    conn.audio_format = "pcm"
    tts.ensure_encoder()
    assert isinstance(tts.opus_encoder, PcmFrameEncoder)
    assert tts.opus_encoder.frame_bytes == 2880

    # Switched back to opus: still rebuilt at the configured sample rate
    conn.audio_format = "opus"
    tts.ensure_encoder()
    assert isinstance(tts.opus_encoder, OpusEncoderUtils)
    assert tts.opus_encoder.sample_rate == 24000


def test_encoder_rate_follows_conn():
    """The sample rate has only one source: conn.sample_rate (the configured value)"""
    tts = _StubTTS()
    _open(tts, audio_format="pcm", sample_rate=16000)
    assert tts.opus_encoder.sample_rate == 16000
    assert tts.opus_encoder.frame_bytes == 1920


def test_encoder_exists_right_after_open():
    """The Volcano Engine/Alibaba/iFlytek bidirectional streams use self.opus_encoder
    directly in their own threads"""
    tts = _StubTTS()
    _open(tts, audio_format="pcm", sample_rate=24000)
    assert tts.opus_encoder is not None
