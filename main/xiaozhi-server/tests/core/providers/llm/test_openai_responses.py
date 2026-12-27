"""OpenAI itself uses the Responses API with built-in web search."""
from types import SimpleNamespace

import httpx
import openai
import pytest

from core.providers.llm.openai.openai import LLMProvider
from core.providers.llm.openai.responses import LinkFilter, to_input, to_tools
from tests.core.providers.llm.stream_test_helper import FakeStream, fake_client, make_chunk

FUNCTION = {
    "type": "function",
    "function": {
        "name": "play_music",
        "description": "Plays music",
        "parameters": {"type": "object", "properties": {"song": {"type": "string"}}},
    },
}
USER = [{"role": "user", "content": "hi"}]


class Item(SimpleNamespace):
    def model_dump(self, exclude_none=False):
        return {k: v for k, v in vars(self).items() if v is not None or not exclude_none}


def event(kind, **fields):
    return SimpleNamespace(type=f"response.{kind}", **fields)


def text(delta):
    return event("output_text.delta", delta=delta)


def done(**item):
    return event("output_item.done", item=Item(**item))


def bad_request(message, param=None):
    response = httpx.Response(400, request=httpx.Request("POST", "https://api.openai.com"))
    return openai.BadRequestError(message, response=response, body={"param": param, "message": message})


def make_provider(*replies, **config):
    """Return a provider that gives these replies, and the list of its requests."""
    provider = LLMProvider(
        {"model_name": "gpt-test", "api_key": "sk-test", "base_url": "https://api.openai.com/v1", **config}
    )
    requests = []
    replies = list(replies)

    def create(**request):
        requests.append(request)
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, FakeStream) else FakeStream(reply)

    provider.responses.client = SimpleNamespace(responses=SimpleNamespace(create=create))
    return provider, requests


def test_only_openai_itself_uses_the_responses_api():
    config = {"model_name": "m", "api_key": "sk-test"}
    assert LLMProvider({**config, "base_url": "https://eu.api.openai.com/v1"}).uses_responses_api
    other = LLMProvider({**config, "base_url": "https://api.deepseek.com"})
    assert not other.uses_responses_api
    other.client = fake_client(FakeStream([make_chunk("hello")]))
    assert "".join(other.response("s", USER)) == "hello"


def test_request_is_not_stored_and_offers_search_and_functions():
    provider, requests = make_provider([text("Hi")], max_tokens=5, frequency_penalty=0.5)
    location = {"city": "Seoul, South Korea", "timezone": "Asia/Seoul"}
    result = list(provider.response_with_functions("s", USER, [FUNCTION], web_search=location))

    assert result == [("Hi", None)]
    (request,) = requests
    assert request["store"] is False
    assert request["max_output_tokens"] == 16
    assert "frequency_penalty" not in request
    function, search = request["tools"]
    assert function["name"] == "play_music" and function["strict"] is False
    assert search == {"type": "web_search", "user_location": {"type": "approximate", **location}}


def test_search_without_location_and_no_search_unless_asked():
    provider, requests = make_provider([text("a")], [text("b")])
    list(provider.response("s", USER, web_search={"city": "", "timezone": ""}))
    assert provider.response_no_stream("system", "user") == "b"
    assert requests[0]["tools"] == [{"type": "web_search"}]
    assert "tools" not in requests[1]


def test_tool_calls_carry_the_reasoning_and_searches_before_them():
    provider, _ = make_provider(
        [
            done(type="reasoning", id="rs_1", summary=[], encrypted_content="x", status=None),
            done(type="web_search_call", id="ws_1", status="completed", action={"type": "search", "query": "q"}),
            text("One moment."),
            done(type="function_call", call_id="c1", name="play_music", arguments='{"song": "a"}'),
            done(type="function_call", call_id="c2", name="play_music", arguments="{}"),
        ]
    )
    result = list(provider.response_with_functions("s", USER, [FUNCTION]))
    assert result[0] == ("One moment.", None)
    first, second = result[1][1][0], result[2][1][0]
    assert (first.index, first.id, first.function.arguments) == (0, "c1", '{"song": "a"}')
    assert first.prior_items == [
        {"type": "reasoning", "summary": [], "encrypted_content": "x"},
        {"type": "web_search_call", "status": "completed", "action": {"type": "search", "query": "q"}},
    ]
    assert (second.index, second.id, second.prior_items) == (1, "c2", [])


def test_history_with_tool_results():
    reasoning = {"type": "reasoning", "summary": []}
    items = to_input(
        [
            {"role": "system", "content": "rules"},
            {"role": "user", "content": "play"},
            {
                "role": "assistant",
                "tool_calls": [
                    {"id": "c1", "function": {"name": "play_music", "arguments": ""}, "prior_items": [reasoning]}
                ],
            },
            {"role": "tool", "tool_call_id": "c1", "content": "ok"},
            {"role": "tool", "tool_call_id": "unknown", "content": "dropped"},
            {"role": "assistant", "content": "Done"},
        ]
    )
    assert items == [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": "play"},
        reasoning,
        {"type": "function_call", "call_id": "c1", "name": "play_music", "arguments": "{}"},
        {"type": "function_call_output", "call_id": "c1", "output": "ok"},
        {"role": "assistant", "content": "Done"},
    ]


def test_function_without_parameters():
    (tool,) = to_tools([{"type": "function", "function": {"name": "stop"}}])
    assert tool["parameters"] == {"type": "object", "properties": {}}


def test_rejected_settings_are_left_out_from_then_on():
    provider, requests = make_provider(
        bad_request("Unsupported parameter", "temperature"),
        bad_request("Hosted tool 'web_search' is not supported with gpt-test", "tools"),
        [text("a")],
        [text("b")],
        temperature=0.7,
    )
    location = {"city": "", "timezone": ""}
    assert "".join(provider.response("s", USER, web_search=location)) == "a"
    assert "".join(provider.response("s", USER, web_search=location)) == "b"
    assert "temperature" not in requests[-1] and "tools" not in requests[-1]


def test_other_errors_are_raised():
    provider, _ = make_provider(bad_request("Bad model", "model"))
    with pytest.raises(openai.BadRequestError):
        list(provider.response("s", USER))
    failed = event("failed", response=SimpleNamespace(error=SimpleNamespace(message="overloaded")))
    provider, _ = make_provider([failed])
    with pytest.raises(RuntimeError, match="overloaded"):
        list(provider.response("s", USER))


def test_interruption_closes_the_stream():
    stream = FakeStream([text("a"), text("b"), text("c")])
    provider, _ = make_provider(stream)
    heard = []
    for part in provider.response("s", USER, cancel_check=lambda: len(heard) >= 1):
        heard.append(part)
    assert heard == ["a"] and stream.closed


@pytest.mark.parametrize(
    "raw, spoken",
    [
        ("It is sunny ([weather.com](https://weather.com/?utm_source=openai)). Bye", "It is sunny. Bye"),
        ("Rain ([a](https://a.com), [b](https://b.com/x_(y))) today", "Rain today"),
        ("According to [Reuters](https://reuters.com/a), yes", "According to Reuters, yes"),
        ("Look at https://example.com/a?b=c. Now", "Look at. Now"),
        ("See (https://example.com)", "See"),
        ("맑아요 https://example.com 그래요", "맑아요 그래요"),
        ("Hush (hello [sighs]) the h", "Hush (hello [sighs]) the h"),
        ("a  b (", "a  b ("),
        ("line\n[one\ntwo](x) ", "line\n[one\ntwo](x) "),
    ],
)
def test_links_are_not_spoken(raw, spoken):
    for size in (1, 3, len(raw)):
        links = LinkFilter()
        parts = [links.feed(raw[i:i + size]) for i in range(0, len(raw), size)]
        assert "".join(parts) + links.flush() == spoken
