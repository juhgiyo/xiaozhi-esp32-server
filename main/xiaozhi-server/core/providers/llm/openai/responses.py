"""OpenAI Responses API, used only for OpenAI itself. Other OpenAI-compatible services
stay on Chat Completions (see openai.py).

The rest of the server keeps using the Chat Completions message and tool formats. This
module converts between the two.
"""

from types import SimpleNamespace

import openai

from config.logger import setup_logging

TAG = __name__
logger = setup_logging()

# Smallest max_output_tokens that the API accepts
MIN_OUTPUT_TOKENS = 16

# Parameters that some models, such as reasoning models, reject. They are left out if
# the API says so
OPTIONAL_PARAMS = ("temperature", "top_p")

_SCHEMES = ("https://", "http://")
_MAX_LABEL = 300
_MAX_URL = 2000


def to_input(dialogue) -> list:
    """Convert Chat Completions messages into Responses input items."""
    items = []
    calls = set()
    for msg in dialogue:
        role = msg.get("role")
        content = msg.get("content")
        if role == "tool":
            # The API rejects a result without its call
            if msg.get("tool_call_id") in calls:
                items.append(
                    {
                        "type": "function_call_output",
                        "call_id": msg["tool_call_id"],
                        "output": content or "",
                    }
                )
            continue
        if content or not msg.get("tool_calls"):
            items.append({"role": role, "content": content or ""})
        for call in msg.get("tool_calls") or []:
            function = call["function"]
            items.extend(call.get("prior_items") or [])
            items.append(
                {
                    "type": "function_call",
                    "call_id": call["id"],
                    "name": function["name"],
                    "arguments": function.get("arguments") or "{}",
                }
            )
            calls.add(call["id"])
    return items


def to_tools(functions) -> list:
    """Convert Chat Completions function tools into Responses function tools."""
    tools = []
    for item in functions or []:
        function = item["function"]
        tools.append(
            {
                "type": "function",
                "name": function["name"],
                "description": function.get("description") or "",
                "parameters": function.get("parameters")
                or {"type": "object", "properties": {}},
                # The default would turn optional parameters into required ones
                "strict": False,
            }
        )
    return tools


def web_search_tool(city="", timezone="") -> dict:
    """Return OpenAI's built-in web search tool, with the location if it is known."""
    tool = {"type": "web_search"}
    location = {k: v for k, v in (("city", city), ("timezone", timezone)) if v}
    if location:
        tool["user_location"] = {"type": "approximate", **location}
    return tool


class _NeedMore(Exception):
    """The text ends before it is clear whether it is a link."""


def _char(s, i) -> str:
    if i >= len(s):
        raise _NeedMore
    return s[i]


def _url_end(s, i):
    """Return the end of the web address at i, or None."""
    for scheme in _SCHEMES:
        chunk = s[i:i + len(scheme)]
        if chunk == scheme:
            break
        if scheme.startswith(chunk):
            raise _NeedMore
    else:
        return None
    end = i + len(scheme)
    depth = 0
    while "!" <= (c := _char(s, end)) <= "~":
        if c == "(":
            depth += 1
        elif c == ")":
            if depth == 0:
                break
            depth -= 1
        end += 1
        if end - i > _MAX_URL:
            return None
    return end


def _link(s, i):
    """Return (end, label) of the Markdown link at i, or None."""
    end = i + 1
    depth = 1
    while True:
        c = _char(s, end)
        if c == "\n" or end - i > _MAX_LABEL:
            return None
        depth += (c == "[") - (c == "]")
        end += 1
        if depth == 0:
            break
    label = s[i + 1:end - 1]
    if _char(s, end) != "(":
        return None
    end = _url_end(s, end + 1)
    if end is None or _char(s, end) != ")":
        return None
    return end + 1, label


def _citation_end(s, i):
    """Return the end of brackets at i that contain only links, or None."""
    end = i + 1
    found = False
    while True:
        c = _char(s, end)
        if c in " ,;":
            end += 1
            continue
        if c == ")":
            return end + 1 if found else None
        if c == "[":
            link = _link(s, end)
            end = link[0] if link else None
        else:
            end = _url_end(s, end)
        if end is None:
            return None
        found = True


class LinkFilter:
    """Removes links from streamed text, because the text is read aloud.

    "([site](url))" and bare addresses are removed, and "[text](url)" becomes "text".
    """

    def __init__(self):
        self._held = ""

    def feed(self, text) -> str:
        self._held += text
        out, self._held = self._filter(self._held)
        return out

    def flush(self) -> str:
        # A line break ends every link, so nothing is held back
        out, _ = self._filter(self._held + "\n")
        self._held = ""
        return out[:-1]

    @staticmethod
    def _filter(s):
        """Return the filtered text and the rest that needs more text to decide."""
        out = []
        pos = 0
        while pos < len(s):
            start = pos
            try:
                while _char(s, pos) == " ":  # Removed together with a citation
                    pos += 1
                end, text = pos + 1, s[pos]
                if text == "(":
                    citation_end = _citation_end(s, pos)
                    if citation_end:
                        end, text = citation_end, ""
                elif text == "[":
                    end, text = _link(s, pos) or (end, text)
                elif text == "h":
                    url_end = _url_end(s, pos)
                    if url_end:
                        end, text = url_end, ""
                        while s[end - 1] in ".,!?;:":
                            end -= 1
            except _NeedMore:
                return "".join(out), s[start:]
            if text:
                out.append(s[start:pos] + text)
            pos = end
        return "".join(out), ""


def _error_message(error) -> str:
    return getattr(error, "message", None) or "unknown error"


class ResponsesClient:
    """Sends conversations to OpenAI and streams the reply."""

    def __init__(self, client, model_name):
        self.client = client
        self.model_name = model_name
        self._rejected_params = set()
        self._search_rejected = False

    def _create(self, params, tools, web_search):
        """Start the stream, without the settings that this model rejects."""
        while True:
            request = {
                k: v for k, v in params.items() if k not in self._rejected_params
            }
            search = bool(web_search) and not self._search_rejected
            request_tools = tools + ([web_search] if search else [])
            if request_tools:
                request["tools"] = request_tools
            try:
                return self.client.responses.create(**request)
            except openai.BadRequestError as e:
                param = getattr(e, "param", None)
                if param in OPTIONAL_PARAMS and param in request:
                    self._rejected_params.add(param)
                    logger.bind(tag=TAG).warning(
                        f"Model {self.model_name} does not support {param}, so it is not sent"
                    )
                elif search and "web_search" in str(e):
                    self._search_rejected = True
                    logger.bind(tag=TAG).warning(
                        f"Model {self.model_name} rejected web search, so it cannot look "
                        f"things up. Use another model, or set web_search to false to "
                        f"use the plugins: {_error_message(e)}"
                    )
                else:
                    raise

    def stream(
        self,
        dialogue,
        functions=None,
        web_search=None,
        max_tokens=None,
        temperature=None,
        top_p=None,
        effort=None,
        cancel_check=lambda: False,
    ):
        """Yield (text, tool_calls). Tool calls look like those of Chat Completions."""
        params = {
            "model": self.model_name,
            "input": to_input(dialogue),
            "stream": True,
            "store": False,
        }
        if max_tokens is not None:
            params["max_output_tokens"] = max(max_tokens, MIN_OUTPUT_TOKENS)
        if temperature is not None:
            params["temperature"] = temperature
        if top_p is not None:
            params["top_p"] = top_p
        if effort:
            params["reasoning"] = {"effort": effort}

        stream = self._create(params, to_tools(functions), web_search)
        links = LinkFilter()
        prior_items = []  # Reasoning and searches that led to the next tool call
        call_count = 0
        try:
            for event in stream:
                if cancel_check():
                    return
                if event.type in ("response.output_text.delta", "response.refusal.delta"):
                    text = links.feed(event.delta)
                    if text:
                        yield text, None
                elif event.type == "response.output_item.done":
                    item = event.item
                    if item.type == "function_call":
                        text = links.flush()
                        if text:
                            yield text, None
                        yield None, [
                            SimpleNamespace(
                                index=call_count,
                                id=item.call_id,
                                type="function",
                                function=SimpleNamespace(
                                    name=item.name, arguments=item.arguments
                                ),
                                prior_items=prior_items,
                            )
                        ]
                        call_count += 1
                        prior_items = []
                    elif item.type in ("reasoning", "web_search_call"):
                        prior_items.append(self._replayable(item))
                elif event.type in ("response.completed", "response.incomplete"):
                    self._log_end(event.response)
                elif event.type == "response.failed":
                    raise RuntimeError(
                        f"OpenAI reply failed: {_error_message(event.response.error)}"
                    )
                elif event.type == "error":
                    raise RuntimeError(f"OpenAI reply failed: {_error_message(event)}")
            text = links.flush()
            if text:
                yield text, None
        finally:
            stream.close()

    @staticmethod
    def _replayable(item) -> dict:
        """Return an output item to send back with the tool results.

        IDs are left out because nothing is stored, so OpenAI cannot look them up.
        """
        data = item.model_dump(exclude_none=True)
        data.pop("id", None)
        if data["type"] == "reasoning":
            data.pop("status", None)
        return data

    @staticmethod
    def _log_end(response):
        details = getattr(response, "incomplete_details", None)
        if details:
            logger.bind(tag=TAG).warning(f"OpenAI reply was cut off: {details.reason}")
        usage = getattr(response, "usage", None)
        if usage:
            logger.bind(tag=TAG).info(
                f"Token usage: input {usage.input_tokens}, output {usage.output_tokens}, "
                f"total {usage.total_tokens}"
            )
