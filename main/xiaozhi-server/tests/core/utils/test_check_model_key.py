"""Requirements for the behavior of check_model_key.

Background: the configuration sent by the console may not have an api_key field, and
local LLM setups often leave it empty.
The original code was ``"你" in modelKey``, which raises
``TypeError: argument of type 'NoneType' is not iterable``，
when modelKey is None. That turned a simple "not configured" error into a crash while
creating the provider, and the message the caller wanted to see, saying that the API key
is not set, was never printed.
"""
import pytest

from core.utils.util import check_model_key


@pytest.mark.parametrize("model_key", [None, ""])
def test_missing_key_reports_error_instead_of_crashing(model_key):
    """Returns a message if the key is not configured (None / empty string), and must
    not raise a TypeError."""
    msg = check_model_key("LLM", model_key)
    assert msg is not None, "Should return a message when api_key is missing"
    assert "is not set" in msg


@pytest.mark.parametrize("model_key", ["your-api-key", "你的api_key"])
def test_placeholder_key_reports_error_with_current_value(model_key):
    """The shipped placeholder is still reported as before, with the current value, so
    the user can compare and change it."""
    msg = check_model_key("LLM", model_key)
    assert msg is not None
    assert "is not set" in msg
    assert model_key in msg


def test_real_key_passes():
    """A real key should not be blocked."""
    assert check_model_key("LLM", "sk-abcdef123456") is None


def test_model_type_is_mentioned_in_the_message():
    """The message must say which module has the problem."""
    msg = check_model_key("VLLM", None)
    assert "VLLM" in msg
