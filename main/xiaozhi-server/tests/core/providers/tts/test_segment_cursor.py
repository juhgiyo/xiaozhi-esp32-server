"""After the last segment is flushed, processed_chars must stop at the end of the
buffered text, or the start of the next segment is skipped."""
import pytest

from core.providers.tts.base import TTSProviderBase


class _TTS(TTSProviderBase):
    """Minimal stub: only satisfies the abstract methods. object.__new__ bypasses
    __init__."""

    async def text_to_speak(self, text, output_file):
        return None


def _make_tts():
    tts = object.__new__(_TTS)
    tts.punctuations = ("。", "？", "?", "！", "!", "；", ";", "：")
    tts.first_sentence_punctuations = ("，", "~", "、", ",") + tts.punctuations
    tts.tts_text_buff = []
    tts.processed_chars = 0
    tts.is_first_sentence = False
    tts.spoken = []
    # Skip real synthesis and only record the text sent
    tts.to_tts_stream = lambda text, opus_handler=None: tts.spoken.append(text)
    return tts


def test_cursor_lands_at_end_of_buffered_text_after_flush():
    """After the last segment is flushed, the cursor must equal the total length of the
    buffered text."""
    tts = _make_tts()
    tts.tts_text_buff.append("第一句结束了。")
    assert tts._get_segment_text() == "第一句结束了"

    tts.tts_text_buff.append("这是没有标点的末段")
    tts._process_remaining_text_stream()

    assert tts.spoken == ["这是没有标点的末段"]
    assert tts.processed_chars == len("".join(tts.tts_text_buff))


def test_next_segment_is_not_skipped_after_flush():
    """Core regression: after the last segment is flushed, the start of the next text
    must not be lost."""
    tts = _make_tts()
    tts.tts_text_buff.append("第一句结束了。")
    tts._get_segment_text()

    tts.tts_text_buff.append("这是没有标点的末段")
    tts._process_remaining_text_stream()

    # The next text arrives and must be split off completely
    tts.tts_text_buff.append("下一句应该完整播报。")
    assert tts._get_segment_text() == "下一句应该完整播报"


def test_cursor_never_exceeds_buffered_length():
    """Over several flushes in a row, the cursor always equals the length of the
    buffered text."""
    tts = _make_tts()
    for chunk in ("喂。", "在吗", "听得到吗", "好的"):
        tts.tts_text_buff.append(chunk)
        tts._process_remaining_text_stream()
        assert tts.processed_chars == len("".join(tts.tts_text_buff))


def test_flush_of_empty_buffer_leaves_cursor_untouched():
    """The cursor should not move when there is no remaining text."""
    tts = _make_tts()
    assert tts._process_remaining_text_stream() is False
    assert tts.processed_chars == 0
    assert tts.spoken == []


@pytest.mark.parametrize(
    "module_name",
    [
        "core.providers.tts.index_stream",
        "core.providers.tts.minimax_httpstream",
    ],
)
def test_single_stream_providers_use_the_same_cursor_semantics(module_name):
    """Single stream TTS overrides _process_remaining_text_stream. The cursor must
    behave the same as in the base class."""
    module = pytest.importorskip(module_name)
    provider_cls = getattr(module, "TTSProvider")

    tts = object.__new__(provider_cls)
    tts.punctuations = ("。", "？", "?", "！", "!", "；", ";", "：")
    tts.first_sentence_punctuations = ("，", "~", "、", ",") + tts.punctuations
    tts.tts_text_buff = []
    tts.processed_chars = 0
    tts.is_first_sentence = False
    tts.spoken = []
    tts.to_tts_single_stream = lambda text, is_last=False: tts.spoken.append(text)
    tts._process_before_stop_play_files = lambda: None

    tts.tts_text_buff.append("第一句结束了。")
    # Split off the first sentence so the cursor is > 0. Otherwise both versions give
    # the same result and the overrun goes unnoticed
    assert tts._get_segment_text() == "第一句结束了"

    tts.tts_text_buff.append("这是没有标点的末段")
    tts._process_remaining_text_stream()

    assert tts.spoken == ["这是没有标点的末段"]
    assert tts.processed_chars == len("".join(tts.tts_text_buff))

    # The next text arrives and its start must not be lost
    tts.tts_text_buff.append("下一句应该完整播报。")
    assert tts.processed_chars == len("第一句结束了。这是没有标点的末段")
    assert tts._get_segment_text() == "下一句应该完整播报"
