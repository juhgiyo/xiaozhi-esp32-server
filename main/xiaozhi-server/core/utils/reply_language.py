import json
import re

from core.utils.util import SYSTEM_NOTICE

# Shorter messages do not show the language: speech recognition sometimes writes "yes" as
# "예스", or hears a mumbled word as Korean. Korean needs fewer words for a sentence
MIN_WORDS = {"ko": 3, "other": 4}

# Short Korean messages that are clear enough: common answers, requests, and questions
CLEAR_KOREAN = re.compile(
    r"^(?:응|네|예|어|아니|아직|이따|나중|싫|좋|안녕|알았|알겠|고마|그만)"
    r"|했어|했다|끝났|끝냈|할게|할래|일어났|꺼|뭐|뭘|왜|누구|어디|언제|해 ?줘|안 돼"
)

LANGUAGE_REQUEST = re.compile(
    r"\b(?:speak|talk|say|answer|reply)\w*\b.*\b(?:Korean|English)\b"
    r"|(?:한국어|한국말|영어|우리말)로",
    re.IGNORECASE,
)


def _text(content) -> str:
    """The spoken words of a user message, which is JSON if the speaker is known"""
    text = content if isinstance(content, str) else ""
    if text.strip().startswith("{"):
        try:
            text = str(json.loads(text).get("content") or "")
        except (ValueError, AttributeError):
            pass
    return text.strip()


def _count(text: str):
    """The script with the most words, "ko" or "other", and the number of these words.
    "Iron Man이" is a name in a Korean sentence, so a tie counts as Korean"""
    words = re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)*", text)
    korean = sum(bool(re.search("[가-힣]", word)) for word in words)
    latin = sum(bool(re.match("[A-Za-zÀ-ɏ]", word)) for word in words)
    if korean and korean >= latin:
        return "ko", korean
    return ("other", latin) if latin else (None, 0)


def get_language_hint(user_messages: list, last_reply: str = None) -> str:
    """Tell the model which language to use, or return an empty text if that is not clear.

    The rule in the system prompt is not enough: after one misheard Korean word, the model
    kept speaking Korean although the next sentence was English."""
    texts = [_text(content) for content in user_messages]
    texts = [text for text in texts if text and not text.startswith(SYSTEM_NOTICE)]
    # Once the user talks about the language, such as "please speak Korean", the model
    # decides, because it understands the request
    if not texts or any(LANGUAGE_REQUEST.search(text) for text in texts):
        return ""
    chosen = None
    for text in reversed(texts):
        script, words = _count(text)
        if script and words >= MIN_WORDS[script]:
            chosen = text, script
            break
    if chosen is None:
        script, words = _count(texts[-1])
        if (
            script == "ko"
            and _count(last_reply or "")[0] == "other"
            and not CLEAR_KOREAN.search(texts[-1])
        ):
            return (
                f"{SYSTEM_NOTICE} Speech recognition probably misheard the user. Your reply "
                "must be in the language of your last message, not in Korean."
            )
        if words < 2:
            return ""
        chosen = texts[-1], script
    text, script = chosen
    # An extra instruction makes the model call tools a little less reliably, so leave it
    # out while the whole conversation is in one language
    if script == _count(texts[-1])[0] and _count(last_reply or "")[0] in (script, None):
        return ""
    if script == "ko":
        return f"{SYSTEM_NOTICE} The user speaks Korean. Your reply must be in Korean."
    return (
        f"{SYSTEM_NOTICE} The user said: {json.dumps(text[:100], ensure_ascii=False)} "
        "Your reply must be in the language of this sentence, not in Korean."
    )
