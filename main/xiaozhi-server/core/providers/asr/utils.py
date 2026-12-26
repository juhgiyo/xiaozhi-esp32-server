"""Tools shared by ASR providers: capturing stdout during construction, parsing FunASR
results, and refreshing Alibaba Cloud tokens."""

import io
import re
import sys
import threading
import time
from datetime import datetime

from config.logger import setup_logging
from core.providers.asr.http_client import TOKEN_TIMEOUT
from core.utils.aliyun_token import AccessToken

TAG = __name__
logger = setup_logging()

# sys.stdout is global to the process, and concurrent replacements would override each
# other, so dispatch by thread
_STDOUT_STATE_LOCK = threading.Lock()
_THREAD_CAPTURE = threading.local()
_STDOUT_PROXY = None
_STDOUT_REAL = None
_CAPTURE_DEPTH = 0


class _ThreadRoutedStdout:
    def __init__(self, real):
        self._real = real

    def write(self, text):
        stack = getattr(_THREAD_CAPTURE, "stack", None)
        if not stack:
            return self._real.write(text)
        for buffer in stack:  # When nested, the outer capture must also see the inner output
            buffer.write(text)
        return len(text)

    def flush(self):
        return self._real.flush()

    def __getattr__(self, name):
        return getattr(self._real, name)


class CaptureOutput:
    """Capture stdout during construction (C libraries print directly). tag is the log
    tag."""

    def __init__(self, tag: str = TAG):
        self._tag = tag
        self.output = ""

    def __enter__(self):
        global _STDOUT_PROXY, _STDOUT_REAL, _CAPTURE_DEPTH
        with _STDOUT_STATE_LOCK:
            if _STDOUT_PROXY is None:
                _STDOUT_REAL = sys.stdout
                _STDOUT_PROXY = _ThreadRoutedStdout(_STDOUT_REAL)
                sys.stdout = _STDOUT_PROXY
            _CAPTURE_DEPTH += 1
        stack = getattr(_THREAD_CAPTURE, "stack", None)
        if stack is None:
            stack = _THREAD_CAPTURE.stack = []
        self._buffer = io.StringIO()
        stack.append(self._buffer)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        global _STDOUT_PROXY, _STDOUT_REAL, _CAPTURE_DEPTH
        stack = getattr(_THREAD_CAPTURE, "stack", [])
        if stack and stack[-1] is self._buffer:
            stack.pop()
        with _STDOUT_STATE_LOCK:
            _CAPTURE_DEPTH -= 1
            if _CAPTURE_DEPTH <= 0 and _STDOUT_PROXY is not None:
                # Only restore the proxy we installed. Leave it if something else
                # replaced it meanwhile
                if sys.stdout is _STDOUT_PROXY:
                    sys.stdout = _STDOUT_REAL
                _STDOUT_PROXY = None
                _STDOUT_REAL = None
        self.output = self._buffer.getvalue()
        self._buffer.close()
        if self.output:
            logger.bind(tag=self._tag).info(self.output.strip())


EMOTION_EMOJI_MAP = {
    "HAPPY": "🙂",
    "SAD": "😔",
    "ANGRY": "😡",
    "NEUTRAL": "😶",
    "FEARFUL": "😰",
    "DISGUSTED": "🤢",
    "SURPRISED": "😲",
    "EMO_UNKNOWN": "😶",  # Unknown emotions use the neutral emoji by default
}
# EVENT_EMOJI_MAP = {
#     "<|BGM|>": "🎼",
#     "<|Speech|>": "",
#     "<|Applause|>": "👏",
#     "<|Laughter|>": "😀",
#     "<|Cry|>": "😭",
#     "<|Sneeze|>": "🤧",
#     "<|Breath|>": "",
#     "<|Cough|>": "🤧",
# }

def lang_tag_filter(text: str) -> dict:
    """
    Parse a FunASR result and extract the tags and plain text in order

    Args:
        text: raw text recognized by ASR, which may contain several tags

    Returns:
        dict: {"language": "zh", "emotion": "SAD", "emoji": "😔", "content": "你好"} if there are tags,
              {"content": "plain text"} if there are none

    Examples:
        FunASR output format: <|language|><|emotion|><|event|><|other options|>text
        >>> lang_tag_filter("<|zh|><|SAD|><|Speech|><|withitn|>你好啊，测试测试。")
        {"language": "zh", "emotion": "SAD", "emoji": "😔", "content": "你好啊，测试测试。"}
        >>> lang_tag_filter("<|en|><|HAPPY|><|Speech|><|withitn|>Hello hello.")
        {"language": "en", "emotion": "HAPPY", "emoji": "🙂", "content": "Hello hello."}
        >>> lang_tag_filter("plain text")
        {"content": "plain text"}
    """
    # Extract all tags (in order)
    tag_pattern = r"<\|([^|]+)\|>"
    all_tags = re.findall(tag_pattern, text)

    # Remove all <|...|> tags to get the plain text
    clean_text = re.sub(tag_pattern, "", text).strip()
    # SenseVoice sometimes puts spaces between words in Japanese and similar languages
    # (such as 「今日 の こと を」), so remove spaces between Chinese and Japanese characters.
    # Spaces between Korean and English words are kept
    clean_text = re.sub(
        r"(?<=[\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60])\s+"
        r"(?=[\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uff01-\uff60])",
        "",
        clean_text,
    )

    # Keep the return structure consistent, so callers do not treat plain text as a
    # dictionary.
    if not all_tags:
        return {"content": clean_text}

    # Extract the tags in FunASR's fixed order and return a dict
    language = all_tags[0] if len(all_tags) > 0 else "zh"
    emotion = all_tags[1] if len(all_tags) > 1 else "NEUTRAL"
    # event = all_tags[2] if len(all_tags) > 2 else "Speech"  # Event tag not used yet

    result = {
        "content": clean_text,
        "language": language,
        "emotion": emotion,
        # "event": event,
    }

    # Add the emoji mapping
    if emotion in EMOTION_EMOJI_MAP:
        result["emotion"] = EMOTION_EMOJI_MAP[emotion]
    # Event tag not used yet
    # if event in EVENT_EMOJI_MAP:
    #     result["event"] = EVENT_EMOJI_MAP[event]

    return result


class AliyunTokenMixin:
    async def _refresh_token(self):
        """Refresh the token and record its expiry time"""
        url = AccessToken.build_token_url(self.access_key_id, self.access_key_secret)
        client = await self._get_http_client()
        response = await client.get(url, timeout=TOKEN_TIMEOUT)
        if not response.is_success:
            raise ValueError(
                f"Failed to get a token: HTTP {response.status_code} {response.text[:200]}"
            )
        token_info = response.json()["Token"]
        expire_str = str(token_info["ExpireTime"]).strip()
        if expire_str.isdigit():
            expire_time = datetime.fromtimestamp(int(expire_str))
        else:
            expire_time = datetime.strptime(expire_str, "%Y-%m-%dT%H:%M:%SZ")
        # Write everything at once after parsing succeeds, so a failure does not leave a
        # token without an expiry time
        self.token = token_info["Id"]
        self.expire_time = expire_time.timestamp() - 60

    async def prepare(self):
        """Get the token in advance during connection initialization, so credential
        errors show up early"""
        if self.access_key_id and self.access_key_secret and (
            not self.token or self._is_token_expired()
        ):
            await self._refresh_token()

    def _is_token_expired(self):
        """Check whether the token has expired. Long-term tokens without an expiry time
        are not refreshed"""
        return bool(self.expire_time and time.time() > self.expire_time)
