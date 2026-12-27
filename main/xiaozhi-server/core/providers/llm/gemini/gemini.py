"""Google Gemini through the google-genai library.

The rest of the server uses the Chat Completions message and tool formats. This module
converts between the two.
"""

import base64
import json
import uuid
from types import SimpleNamespace

from google import genai
from google.genai import types

from config.logger import setup_logging
from core.providers.llm.base import LLMProviderBase
from core.utils.util import check_model_key

TAG = __name__
logger = setup_logging()

DEFAULT_MODEL = "gemini-3.5-flash-lite"

# Gemini signs its function calls and rejects a call that comes back without the
# signature. This documented value replaces it for calls that Gemini did not make, such
# as the examples in the conversation
NO_SIGNATURE = "skip_thought_signature_validator"

# Finish reasons of a normal reply
NORMAL_ENDS = (None, types.FinishReason.STOP, types.FinishReason.FINISH_REASON_UNSPECIFIED)

# Thinking cannot be turned off completely
THINKING_LEVELS = {
    **dict.fromkeys(("off", "disabled", "none", "disable", "minimal"), "MINIMAL"),
    "low": "LOW",
    "medium": "MEDIUM",
    "high": "HIGH",
}


def _load_object(text) -> dict:
    """Return the JSON object in text, or {} if there is none."""
    try:
        value = json.loads(text or "{}")
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def _call_part(call, first) -> types.Part:
    """Convert a tool call. Only the first of several calls needs a signature."""
    signature = next(
        (
            item["thought_signature"]
            for item in call.get("prior_items") or []
            if "thought_signature" in item
        ),
        NO_SIGNATURE if first else None,
    )
    function = call["function"]
    return types.Part(
        function_call=types.FunctionCall(
            id=call["id"],
            name=function["name"],
            args=_load_object(function.get("arguments")),
        ),
        thought_signature=base64.urlsafe_b64decode(signature) if signature else None,
    )


def to_contents(dialogue):
    """Convert Chat Completions messages into (system instruction, contents)."""
    system = []
    contents = []
    results = {
        m["tool_call_id"]: m.get("content") or ""
        for m in dialogue
        if m.get("role") == "tool" and m.get("tool_call_id")
    }

    def add(role, parts):
        if not parts:
            return
        # Gemini expects the roles to alternate
        if contents and contents[-1].role == role:
            contents[-1].parts.extend(parts)
        else:
            contents.append(types.Content(role=role, parts=parts))

    for msg in dialogue:
        role = msg.get("role")
        text = msg.get("content")
        if role == "tool":
            continue  # Added right after its call, as Gemini requires
        if role == "system":
            if text:
                system.append(text)
            continue
        add("model" if role == "assistant" else "user", [types.Part(text=text)] if text else [])

        calls = []
        for call in msg.get("tool_calls") or []:
            if call["function"]["name"] == "direct_answer":
                # Not a real function. Gemini answers with text instead
                answer = _load_object(call["function"].get("arguments")).get("response")
                add("model", [types.Part(text=answer)] if answer else [])
            else:
                calls.append(call)
        add("model", [_call_part(call, i == 0) for i, call in enumerate(calls)])
        add(
            "user",
            [
                types.Part(
                    function_response=types.FunctionResponse(
                        id=call["id"],
                        name=call["function"]["name"],
                        response={"result": results.get(call["id"], "")},
                    )
                )
                for call in calls
            ],
        )
    return "\n\n".join(system) or None, contents


def to_tools(functions):
    """Convert Chat Completions function tools into Gemini tools."""
    declarations = [
        types.FunctionDeclaration(
            name=item["function"]["name"],
            description=item["function"].get("description") or "",
            parameters_json_schema=item["function"].get("parameters")
            or {"type": "object", "properties": {}},
        )
        for item in functions or []
    ]
    return [types.Tool(function_declarations=declarations)] if declarations else None


def _number(value, convert):
    """Convert a setting. The console saves numbers as text, and "" if never set."""
    try:
        return convert(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


class LLMProvider(LLMProviderBase):
    supports_cancel_check = True
    answers_directly = True

    def __init__(self, config):
        self.model_name = config.get("model_name") or DEFAULT_MODEL
        self.api_key = config.get("api_key")
        self.max_tokens = _number(config.get("max_tokens"), int)
        self.temperature = _number(config.get("temperature"), float)
        self.top_p = _number(config.get("top_p"), float)
        # Empty = default of the model
        self.thinking_level = THINKING_LEVELS.get(
            str(config.get("thinking") or "").strip().lower()
        )

        model_key_msg = check_model_key("LLM", self.api_key)
        if model_key_msg:
            logger.bind(tag=TAG).error(model_key_msg)

        # The addresses of Gemini all use HTTPS, so http_proxy matters only as a fallback
        proxy = config.get("https_proxy") or config.get("http_proxy")
        timeout = _number(config.get("timeout"), float) or 120
        self.client = genai.Client(
            # The library refuses to start without a key
            api_key=self.api_key or "not-set",
            vertexai=False,
            http_options=types.HttpOptions(
                base_url=config.get("base_url") or None,
                timeout=int(timeout * 1000),
                client_args={"proxy": proxy} if proxy else None,
            ),
        )

    def response(self, session_id, dialogue, **kwargs):
        for text, _ in self._stream(dialogue, None, **kwargs):
            if text:
                yield text

    def response_with_functions(self, session_id, dialogue, functions=None, **kwargs):
        yield from self._stream(dialogue, functions, **kwargs)

    def _stream(self, dialogue, functions, **kwargs):
        """Yield (text, tool_calls). Tool calls look like those of Chat Completions."""
        cancel_check = kwargs.get("cancel_check", lambda: False)
        if cancel_check():
            return
        system, contents = to_contents(dialogue)
        stream = self.client.models.generate_content_stream(
            model=self.model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system,
                tools=to_tools(functions),
                max_output_tokens=kwargs.get("max_tokens", self.max_tokens),
                temperature=kwargs.get("temperature", self.temperature),
                top_p=kwargs.get("top_p", self.top_p),
                thinking_config=(
                    types.ThinkingConfig(thinking_level=self.thinking_level)
                    if self.thinking_level else None
                ),
                # The server calls the functions itself
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            ),
        )
        call_count = 0
        usage = None
        try:
            for chunk in stream:
                if cancel_check():
                    return
                usage = chunk.usage_metadata or usage
                blocked = chunk.prompt_feedback and chunk.prompt_feedback.block_reason
                if blocked:
                    logger.bind(tag=TAG).warning(f"Gemini blocked the request: {blocked}")
                candidate = chunk.candidates[0] if chunk.candidates else None
                if candidate is None:
                    continue
                for part in (candidate.content and candidate.content.parts) or []:
                    if part.function_call:
                        yield None, [self._to_tool_call(part, call_count)]
                        call_count += 1
                    elif part.text and not part.thought:
                        yield part.text, None
                if candidate.finish_reason not in NORMAL_ENDS:
                    logger.bind(tag=TAG).warning(
                        f"Gemini reply ended early: {candidate.finish_reason}"
                    )
        finally:
            stream.close()
        if usage:
            logger.bind(tag=TAG).info(
                f"Token usage: input {usage.prompt_token_count}, "
                f"total {usage.total_token_count}"
            )

    @staticmethod
    def _to_tool_call(part, index):
        call = part.function_call
        signature = part.thought_signature
        return SimpleNamespace(
            index=index,
            id=call.id or uuid.uuid4().hex,
            type="function",
            function=SimpleNamespace(
                name=call.name, arguments=json.dumps(call.args or {}, ensure_ascii=False)
            ),
            prior_items=(
                [{"thought_signature": base64.urlsafe_b64encode(signature).decode()}]
                if signature else []
            ),
        )
