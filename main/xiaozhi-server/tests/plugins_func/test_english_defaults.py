"""English names in plugin arguments, with the Chinese ones still accepted."""
import pytest

from core.utils.util import get_output_language
from plugins_func.functions import change_role as role_module
from plugins_func.functions import play_music as music_module
from plugins_func.functions.get_news_from_chinanews import map_category
from plugins_func.register import Action


class FakeConn:
    prompt = None

    def change_system_prompt(self, prompt):
        self.prompt = prompt


@pytest.mark.parametrize("role", ["English teacher", "english teacher", "英语老师"])
def test_change_role_accepts_english_and_chinese_names(role):
    conn = FakeConn()

    result = role_module.change_role(conn, role, "Lily")

    assert result.response == "Role switched. I'm Lily, your English teacher"
    assert "called Lily" in conn.prompt


def test_unknown_role_changes_nothing():
    conn = FakeConn()

    result = role_module.change_role(conn, "pirate", "Jack")

    assert result.action == Action.RESPONSE
    assert result.response == "This role is not supported"
    assert conn.prompt is None


@pytest.mark.parametrize(
    "category, key",
    [
        ("World", "world_rss_url"),
        ("finance news", "finance_rss_url"),
        ("society", "society_rss_url"),
        ("国际新闻", "world_rss_url"),
        ("sports", "sports"),
        (None, None),
    ],
)
def test_news_category_names(category, key):
    assert map_category(category) == key


def test_song_name_is_matched_without_regard_to_case():
    files = ["Moonlight Sonata.mp3", "yesterday.mp3"]
    name = music_module._extract_song_name("play music YESTERDAY")

    assert name == "YESTERDAY"
    assert music_module._find_best_match(name, files) == "yesterday.mp3"
    assert music_module._extract_song_name("") is None


@pytest.mark.parametrize(
    "tts, expected",
    [({}, "English"), ({"language": ""}, "English"), ({"language": "中文"}, "中文")],
)
def test_output_language_defaults_to_english(tts, expected):
    config = {"selected_module": {"TTS": "EdgeTTS"}, "TTS": {"EdgeTTS": tts}}

    assert get_output_language(config) == expected
    assert get_output_language({}) == "English"
