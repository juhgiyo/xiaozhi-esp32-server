"""Gemini requests and replies, without contacting Google."""
import json
from types import SimpleNamespace

import httpx
import pytest

from core.providers.llm.gemini.gemini import LLMProvider, to_contents

MUSIC = {
    "type": "function",
    "function": {
        "name": "play_music",
        "description": "Play a song",
        "parameters": {"type": "object", "properties": {"song": {"type": "string"}}, "required": ["song"]},
    },
}


@pytest.fixture
def google(monkeypatch):
    """Stands in for Google: records requests and streams the chunks in replies."""
    fake = SimpleNamespace(requests=[], replies=[])

    def send(client, request, **kwargs):
        fake.requests.append((str(request.url), json.loads(request.content)))
        chunks = [
            {"candidates": [{"content": {"role": "model", "parts": parts}, **extra}]}
            for parts, extra in fake.replies
        ]
        body = "".join(f"data: {json.dumps(chunk)}\r\n\r\n" for chunk in chunks)
        return httpx.Response(
            200, headers={"Content-Type": "text/event-stream"}, content=body.encode(), request=request
        )

    monkeypatch.setattr(httpx.Client, "send", send)
    return fake


def provider(google, **config):
    return LLMProvider({"api_key": "key", **config})


def test_text_reply(google):
    google.replies = [
        ([{"text": "hidden", "thought": True}, {"text": "Hel"}], {}),
        ([{"text": "lo"}], {}),
        ([{"text": "", "thoughtSignature": "c2ln"}], {"finishReason": "STOP"}),
    ]
    llm = provider(google, thinking="off", max_tokens="300", temperature="")
    assert "".join(llm.response("s", [
        {"role": "system", "content": "Be kind"}, {"role": "user", "content": "Hi"}
    ])) == "Hello"

    path, body = google.requests[0]
    assert "/models/gemini-3.5-flash-lite:streamGenerateContent" in path
    assert body["systemInstruction"]["parts"] == [{"text": "Be kind"}]
    assert body["contents"] == [{"role": "user", "parts": [{"text": "Hi"}]}]
    assert body["generationConfig"] == {
        "maxOutputTokens": 300, "thinkingConfig": {"thinking_level": "MINIMAL"}
    }
    assert "tools" not in body


def test_parallel_calls_and_their_results(google):
    google.replies = [
        ([{"functionCall": {"id": "a", "name": "play_music", "args": {"song": "아리랑"}}, "thoughtSignature": "c2ln-_8="}], {}),
        ([{"functionCall": {"id": "b", "name": "play_music", "args": {"song": "B"}}}], {"finishReason": "STOP"}),
    ]
    llm = provider(google)
    question = [{"role": "user", "content": "Play two songs"}]
    calls = [c[0] for _, c in llm.response_with_functions("s", question, [MUSIC]) if c]
    assert [(c.index, c.id, c.function.name) for c in calls] == [(0, "a", "play_music"), (1, "b", "play_music")]
    assert json.loads(calls[0].function.arguments) == {"song": "아리랑"}
    declaration = google.requests[0][1]["tools"][0]["functionDeclarations"][0]
    assert declaration["parameters_json_schema"] == MUSIC["function"]["parameters"]

    # The way connection.py stores the calls
    history = question + [
        {"role": "assistant", "tool_calls": [
            {"id": c.id, "function": {"name": c.function.name, "arguments": c.function.arguments},
             **({"prior_items": c.prior_items} if c.prior_items else {})}
            for c in calls
        ]},
        {"role": "tool", "tool_call_id": "b", "content": "played B"},
        {"role": "tool", "tool_call_id": "a", "content": "played A"},
    ]
    list(llm.response_with_functions("s", history, [MUSIC]))
    _, model, results = google.requests[1][1]["contents"]
    assert model["role"] == "model"
    # The signature comes back unchanged, and only with the first call
    assert [p.get("thoughtSignature") for p in model["parts"]] == ["c2ln-_8=", None]
    assert results["role"] == "user"
    assert [(p["functionResponse"]["id"], p["functionResponse"]["response"]) for p in results["parts"]] == [
        ("a", {"result": "played A"}), ("b", {"result": "played B"})
    ]


def test_calls_that_gemini_did_not_make(google):
    def call(name, arguments):
        return {"role": "assistant", "tool_calls": [{"id": name, "function": {"name": name, "arguments": arguments}}]}

    list(provider(google).response("s", [
        {"role": "user", "content": "Tell me a story"},
        call("direct_answer", '{"response": "Which one?"}'),
        {"role": "tool", "tool_call_id": "direct_answer", "content": "Replied directly"},
        {"role": "user", "content": "Bye"},
        call("handle_exit_intent", ""),
        {"role": "tool", "tool_call_id": "handle_exit_intent", "content": "done"},
        {"role": "assistant", "content": "Goodbye"},
        {"role": "user", "content": ""},
        {"role": "user", "content": "Hi"},
    ]))
    contents = google.requests[0][1]["contents"]
    assert [c["role"] for c in contents] == ["user", "model", "user", "model", "user", "model", "user"]
    assert contents[1]["parts"] == [{"text": "Which one?"}]
    assert contents[3]["parts"][0]["thoughtSignature"] == "skip_thought_signature_validator"
    assert contents[6]["parts"] == [{"text": "Hi"}]


def test_a_result_without_its_call_is_left_out():
    _, contents = to_contents([
        {"role": "user", "content": "Hi"}, {"role": "tool", "tool_call_id": "x", "content": "lost"}
    ])
    assert len(contents) == 1


def test_interruption_stops_the_reply(google):
    google.replies = [([{"text": t}], {}) for t in "abc"]
    heard = []
    for text in provider(google).response(
        "s", [{"role": "user", "content": "Hi"}], cancel_check=lambda: len(heard) >= 1
    ):
        heard.append(text)
    assert heard == ["a"]


def test_blocked_reply_is_empty(google):
    google.replies = [([], {"finishReason": "SAFETY"})]
    assert list(provider(google).response("s", [{"role": "user", "content": "Hi"}])) == []


def test_starts_without_a_key():
    LLMProvider({"api_key": "", "http_proxy": "", "https_proxy": "http://127.0.0.1:9"})
