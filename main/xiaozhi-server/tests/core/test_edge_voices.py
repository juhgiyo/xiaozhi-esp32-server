"""The Edge voice follows the language of each phrase."""
import pytest

from core.providers.tts.edge import TTSProvider

KO, EN, AVA = "ko-KR-SunHiNeural", "en-US-JennyNeural", "en-US-AvaMultilingualNeural"


def provider(voice):
    return TTSProvider({"voice": AVA, "private_voice": voice}, True)


@pytest.mark.parametrize(
    "text, voice",
    [
        ("안개는 물방울이야", KO),
        ("Hello there", EN),
        ("오늘은 pizza 먹자", KO),
        ("ㅋㅋㅋ", KO),
        ("你好", AVA),
        ("こんにちは", AVA),
        ("Привет", AVA),
    ],
)
def test_voice_follows_language(text, voice):
    assert provider(f"{KO}, {EN}").voice_for(text) == voice


def test_text_without_letters_keeps_the_voice():
    tts = provider(f"{KO},{EN}")
    assert tts.voice_for("123") == KO
    tts.voice_for("Count with me")
    assert tts.voice_for("1, 2, 3!") == EN


def test_single_voice_speaks_everything():
    tts = provider(AVA)
    assert {tts.voice_for(t) for t in ("안녕", "Hello", "你好")} == {AVA}


def test_two_voices_in_the_config_file_fall_back_to_ava():
    tts = TTSProvider({"voice": f"{KO},{EN}"}, True)
    assert tts.voice_for("Hello") == EN
    assert tts.voice_for("你好") == AVA
