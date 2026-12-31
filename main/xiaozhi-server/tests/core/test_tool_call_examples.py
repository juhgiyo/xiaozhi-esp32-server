"""The examples of tool calls must only show tools that the model gets."""
from types import SimpleNamespace

import pytest

from core.connection import ConnectionHandler
from core.utils.dialogue import Dialogue


@pytest.mark.parametrize(
    "answers_directly, expected",
    [(True, ["handle_exit_intent"]), (False, ["direct_answer", "handle_exit_intent"])],
)
def test_examples_match_the_tools(answers_directly, expected):
    conn = ConnectionHandler.__new__(ConnectionHandler)
    conn.intent_type = "function_call"
    conn.llm = SimpleNamespace(answers_directly=answers_directly)
    conn.dialogue = Dialogue()
    conn.func_handler = SimpleNamespace(
        get_functions=lambda: [{"type": "function", "function": {"name": "handle_exit_intent"}}]
    )
    conn.logger = SimpleNamespace(bind=lambda **_: SimpleNamespace(debug=lambda *_: None))

    conn._inject_tool_call_fewshot()

    messages = conn.dialogue.get_llm_dialogue_with_memory()
    calls = [call["function"]["name"] for m in messages for call in m.get("tool_calls", [])]
    assert calls == expected
    assert messages[0] == {"role": "user", "content": "Tell me a story" if not answers_directly else "Bye"}
