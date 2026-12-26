"""Detects configuration values that still hold the example text from config.yaml."""
import re

# "your-api-key", "ws://your-ip-or-domain:port/...", "(optional) your-hotword-file-name"
_ENGLISH_PLACEHOLDER = re.compile(r"(?<![A-Za-z0-9])your-")

# Used in config.yaml before it was translated. Existing user configs still contain
# values such as "你的api_key", so keep detecting them.
_CHINESE_PLACEHOLDER = "你"


def is_placeholder(value) -> bool:
    """Return True if value is an example that the user has not replaced.

    None and empty strings return False: whether a missing value is an error
    depends on the setting, so callers check for that themselves.
    """
    if value is None:
        return False
    text = str(value)
    return _CHINESE_PLACEHOLDER in text or bool(_ENGLISH_PLACEHOLDER.search(text))
