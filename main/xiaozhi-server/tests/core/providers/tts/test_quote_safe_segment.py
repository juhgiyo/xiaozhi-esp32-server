"""TTSProviderBase._get_segment_text must not cut sentences inside quotes."""
import pytest

from core.providers.tts.base import TTSProviderBase
from core.utils import textUtils


# Minimal stub: only needs to satisfy the abstract methods for instantiation.
# object.__new__ skips the abstractmethod check, so a new abstract method in the base
# class raises no error here, as intended (the tests do not call them)
class _TTS(TTSProviderBase):
    async def text_to_speak(self, text, output_file):
        return None


def _segments(text, step, first_sentence=False):
    """Feed the text in slices of step and return the segments.

    Same as real calls: for each chunk, call _get_segment_text in a loop until nothing
    more can be split off.
    At the end, _process_remaining_text_stream sends the remaining text at once.
    """
    tts = object.__new__(_TTS)
    tts.punctuations = ("。", "？", "?", "！", "!", ".", "；", ";", "：")
    tts.first_sentence_punctuations = ("，", "~", "、", ",") + tts.punctuations
    tts.tts_text_buff, tts.processed_chars = [], 0
    tts.is_first_sentence = first_sentence
    out = []
    for i in range(0, len(text), step):
        tts.tts_text_buff.append(text[i:i + step])
        while True:
            segment = tts._get_segment_text()
            if not segment:
                break
            out.append(segment)
    # The remaining text is sent at once and not split further
    full_text = "".join(tts.tts_text_buff)
    remaining = full_text[tts.processed_chars:]
    if remaining:
        rest = textUtils.get_string_no_punctuation_or_emoji(remaining)
        if rest:
            out.append(rest)
    return out


@pytest.mark.parametrize("step", [1, 3, 7])
def test_japanese_quote_followed_by_tte_stays_whole(step):
    assert _segments("思わず「わぁ！」って声が出たんだ。きみは？", step) == [
        "思わず「わぁ！」って声が出たんだ",
        "きみは？",
    ]


@pytest.mark.parametrize("step", [1, 4])
def test_chinese_quote_followed_by_speaker_stays_whole(step):
    segments = _segments("他大声说：“好！”然后笑了。", step)
    assert not any(seg.startswith("”") for seg in segments)
    # the leading “ is stripped by textUtils, the closing ” must stay with its sentence
    assert any("好！”然后笑了" in seg for seg in segments)


@pytest.mark.parametrize("step", [1, 5])
def test_closing_quote_then_period_is_not_left_alone(step):
    assert _segments("「すごい！」。次はね、雨！", step) == ["「すごい！」", "次はね、雨"]


@pytest.mark.parametrize("step", [1, 5])
def test_text_without_quotes_is_split_as_before(step):
    assert _segments("普通の文。次の文！最後", step) == ["普通の文", "次の文", "最後"]


@pytest.mark.parametrize("step", [1, 4])
def test_ascii_quote_at_stream_end_stays_whole(step):
    # Wait for the quotation mark to close and output the whole sentence at once.
    # Punctuation at the end of the flushed segment is stripped
    assert _segments('She said, "Hi!"', step) == ['She said, "Hi']


_LQ, _RQ = "\u00ab", "\u00bb"        # « » guillemets used in French and Russian
_GOPEN, _GCLOSE = "\u201e", "\u201c"  # „ “ German low quotation marks


@pytest.mark.parametrize("step", [1, 4])
def test_guillemets_are_not_split(step):
    # The ！ is inside «», so wait for the right guillemet to close and split at the
    # punctuation at the end of the sentence
    text = "Il a dit " + _LQ + "Bonjour ! " + _RQ + " puis est parti."
    assert _segments(text, step) == [text[:-1]]


@pytest.mark.parametrize("step", [1, 4])
def test_german_low9_quotes_stay_whole(step):
    # The closing mark “ of „…“ is an opening quotation mark in Chinese: the pair (“”,
    # ””) always counts “ as an opener, so „…“ still counts as unbalanced after it
    # closes, whether or not end punctuation follows (tested).
    # German can only be flushed as a whole at stop. This is the expected conservative
    # result of the character conflict, not a bug
    text = "Er sagte " + _GOPEN + "Hallo!" + _GCLOSE + " und ging."
    assert _segments(text, step) == [text[:-1]]
    # Closing mark + Chinese full stop also flushes the whole sentence: the normal path
    # cannot be reached because “ has two meanings
    text2 = "Er sagte " + _GOPEN + "Hallo!" + _GCLOSE + "。Dann geht er。"
    assert _segments(text2, step) == [text2[:-1]]


@pytest.mark.parametrize("step", [1, 4])
def test_unterminated_quote_flushes_on_stop(step):
    # A single (unclosed) quotation mark does not hang. A " at the start of the line is
    # punctuation and is stripped on flush
    assert _segments('"Hi', step) == ["Hi"]
    assert _segments("「わぁ", step) == ["「わぁ"]


_LB, _RB = "\u3010", "\u3011"  # 【】


@pytest.mark.parametrize("step", [1, 4])
def test_brackets_with_punct_inside_are_not_split(step):
    # Must not split at the ！ inside 【】 (the first segment would then be only “他说【重要”).
    # It should wait for the right bracket to close and split at the punctuation at the
    # end of the sentence
    assert _segments("他说" + _LB + "重要！步骤" + _RB + "。然后走了。", step) == [
        "他说" + _LB + "重要！步骤",
        "然后走了",
    ]


def test_nested_mixed_quotes_stay_whole():
    # Nested quotation marks are counted separately per pair and do not affect each
    # other
    assert _segments("“他说『好』了。”然后离开。", 1) == ["他说『好』了。”然后离开"]


def test_apostrophes_do_not_block_splitting():
    # Single quotation marks are ambiguous with apostrophes (don't), so they must not be
    # included in the balance check. Punctuation at the end of the flushed segment is
    # stripped
    assert _segments("don't! It's fine.", 1) == ["don't", "It's fine"]


def test_first_sentence_still_splits_at_comma():
    assert _segments("そっか、実習で疲れたんだね。", 1, first_sentence=True)[0] == "そっか"


@pytest.mark.parametrize("step", range(1, 14))
def test_thousands_separator_is_not_a_first_sentence_break(step):
    # The first sentence is split at commas, but the comma in 1,280 / 1，280 is part of
    # the number
    assert _segments("一共1,280元，请查收。", step, first_sentence=True) == [
        "一共1,280元",
        "请查收",
    ]
    assert _segments("一共1，280元。请查收。", step, first_sentence=True) == [
        "一共1，280元",
        "请查收",
    ]


@pytest.mark.parametrize("step", range(1, 14))
def test_fullwidth_time_colon_stays_with_the_minutes(step):
    # ： is in the default set of sentence breaks. 15：30 must not be split into 「现在是15」
    # and 「30」
    assert _segments("现在是15：30。请出门。", step) == ["现在是15：30", "请出门"]


@pytest.mark.parametrize("step", range(1, 12))
def test_fullwidth_colon_after_numeric_label_still_breaks(step):
    assert _segments("提示1：请出门。现在走。", step) == [
        "提示1",
        "请出门",
        "现在走",
    ]


@pytest.mark.parametrize("step", range(1, 27))
def test_every_sentence_end_splits(step):
    # The split point is the earliest valid sentence end, so text is split at sentence
    # boundaries for any chunk size
    text = "第一句话讲完了。第二句话也讲完了。第三句话是最后一句。"
    assert _segments(text, step) == [
        "第一句话讲完了",
        "第二句话也讲完了",
        "第三句话是最后一句",
    ]


@pytest.mark.parametrize("step", range(1, 7))
def test_colon_and_period_both_split(step):
    assert _segments("他说：好的。现在走。马上到。", step) == [
        "他说",
        "好的",
        "现在走",
        "马上到",
    ]


@pytest.mark.parametrize("step", [1, 8, 20, 50, 100])
def test_long_text_does_not_accumulate_into_one_segment(step):
    # Each chunk is split in a loop until nothing more can be split off, so no overlong
    # segment builds up for any chunk size
    text = (
        "简洁明了，直接回答问题。第二条规则是：包容语音识别错误，尽量理解你的意图。"
        "第三条规则是：不要连续提问。第四条规则是：当你说再见的时候，我会礼貌地回应。"
    )
    segments = _segments(text, step)
    assert len(segments) == 7
    assert max(len(s) for s in segments) == 17


@pytest.mark.parametrize("step", [1, 4, 200])
@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Sure. It is 3.5 degrees outside. Take a coat",
            ["Sure", "It is 3.5 degrees outside", "Take a coat"],
        ),
        (
            "Dr. Smith met the U.S. team at example.com. Then he left.",
            ["Dr. Smith met the U.S. team at example.com", "Then he left"],
        ),
        ("It ended in 2024. Then it began.", ["It ended in 2024", "Then it began"]),
        ("So am I. What now?", ["So am I", "What now?"]),
        ("1. Boil water. 2. Add tea.", ["1. Boil water", "2. Add tea"]),
        ("Wait... I see. Good.", ["Wait", "I see", "Good"]),
        ('He said "Stop here. Now." Then he left.', ['He said "Stop here. Now', "Then he left"]),
    ],
)
def test_english_period_ends_a_sentence(text, expected, step):
    assert _segments(text, step) == expected
