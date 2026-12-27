import httpx
import openai
from openai.types import CompletionUsage
from config.logger import setup_logging
from core.utils.util import check_model_key, is_openai_url
from core.utils.textUtils import ThinkTagFilter, iter_answer_text
from core.providers.llm.base import LLMProviderBase
from core.providers.llm.openai.responses import ResponsesClient, web_search_tool
from urllib.parse import urlparse

TAG = __name__
logger = setup_logging()

# Platform domains where thinking mode must be disabled, with their parameters (thinking
# is off by default)
THINKING_DISABLED_DOMAINS = {
    "aliyuncs.com": {"enable_thinking": False},
    "deepseek.com": {"thinking": {"type": "disabled"}},
    "bigmodel.cn": {"thinking": {"type": "disabled"}},
    "moonshot.cn": {"thinking": {"type": "disabled"}},
    "volces.com": {"thinking": {"type": "disabled"}},
    "modelarts-maas.com": {"thinking": {"type": "disabled"}},
}

# Model names exempt from the domain rules: models that always think reject this
# parameter (for example, MaaS glm-5.3 returns 400 if thinking is sent)
THINKING_DISABLED_MODEL_EXCLUSIONS = {
    "modelarts-maas.com": ("glm-5.3",),
}


class LLMProvider(LLMProviderBase):
    supports_cancel_check = True
    responses = None  # Set if the service is OpenAI itself

    def __init__(self, config):
        self.model_name = config.get("model_name")
        # Optional thinking level for this instance: off/disabled/none/disable |
        # low/medium/high | empty/other = default for the domain
        self.thinking_mode = str(config.get("thinking") or "").strip().lower()
        self.api_key = config.get("api_key")
        # Optional: chat_template_kwargs passed to the backend (for self-hosted
        # OpenAI-compatible backends such as vLLM/SGLang)
        chat_template_kwargs = config.get("chat_template_kwargs")
        if chat_template_kwargs and not isinstance(chat_template_kwargs, dict):
            logger.bind(tag=TAG).warning(
                f"chat_template_kwargs has the wrong format, it must be a key-value object, ignored: {chat_template_kwargs!r}")
            chat_template_kwargs = None
        self.chat_template_kwargs = chat_template_kwargs or {}
        if "base_url" in config:
            self.base_url = config.get("base_url")
        else:
            self.base_url = config.get("url")
        
        timeout_config = config.get("timeout")
        if isinstance(timeout_config, dict):
            # Fine-grained timeout settings
            custom_timeout = httpx.Timeout(
                pool=timeout_config.get("pool", 2.0),
                connect=timeout_config.get("connect", 3.0),
                write=timeout_config.get("write", 5.0),
                read=timeout_config.get("read", 60.0)
            )
        elif isinstance(timeout_config, (int, float)) and timeout_config > 0:
            # Support the old single timeout setting (integer or float)
            custom_timeout = httpx.Timeout(timeout_config)
        else:
            # Not configured or invalid, so use the default
            custom_timeout = httpx.Timeout(300)

        param_defaults = {
            "max_tokens": int,
            "temperature": lambda x: round(float(x), 1),
            "top_p": lambda x: round(float(x), 1),
            "frequency_penalty": lambda x: round(float(x), 1),
        }

        for param, converter in param_defaults.items():
            value = config.get(param)
            try:
                setattr(
                    self,
                    param,
                    converter(value) if value not in (None, "") else None,
                )
            except (ValueError, TypeError):
                setattr(self, param, None)

        logger.debug(
            f"Intent recognition parameters initialized: {self.temperature}, {self.max_tokens}, {self.top_p}, {self.frequency_penalty}"
        )

        model_key_msg = check_model_key("LLM", self.api_key)
        if model_key_msg:
            logger.bind(tag=TAG).error(model_key_msg)
        self.client = openai.OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=custom_timeout)
        # OpenAI itself uses the Responses API, which has a built-in web search
        self.responses = (
            ResponsesClient(self.client, self.model_name)
            if is_openai_url(self.base_url) else None
        )

    @property
    def uses_responses_api(self) -> bool:
        return self.responses is not None

    @property
    def answers_directly(self) -> bool:
        return self.uses_responses_api

    def _stream_responses(self, dialogue, functions=None, **kwargs):
        """Yield (text, tool_calls) from the Responses API.

        web_search: {"city", "timezone"} to let the model search the web, or None.
        """
        if self.thinking_mode in ("off", "disabled", "none", "disable"):
            effort = "none"
        elif self.thinking_mode in ("low", "medium", "high"):
            effort = self.thinking_mode
        else:
            effort = None
        location = kwargs.get("web_search")
        return self.responses.stream(
            dialogue,
            functions=functions,
            web_search=web_search_tool(**location) if location is not None else None,
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            temperature=kwargs.get("temperature", self.temperature),
            top_p=kwargs.get("top_p", self.top_p),
            effort=effort,
            cancel_check=kwargs.get("cancel_check", lambda: False),
        )

    @staticmethod
    def normalize_dialogue(dialogue):
        """Repair messages without content in dialogue"""
        for msg in dialogue:
            if "role" in msg and "content" not in msg:
                msg["content"] = ""
        return dialogue

    def _apply_thinking_disabled(self, request_params: dict):
        """Thinking mode control: the instance setting (thinking) takes priority,
        otherwise the default table by domain applies"""
        mode = getattr(self, "thinking_mode", "")
        if mode in ("keep", "passthrough", "default"):
            # Do nothing: neither send the thinking parameter nor check the domain table
            # (for models that always think or reject the parameter, such as MaaS
            # glm-5.3)
            return
        if mode in ("off", "disabled", "none", "disable"):
            request_params.setdefault("extra_body", {}).update({"thinking": {"type": "disabled"}})
            logger.bind(tag=TAG).info("Thinking level=off: thinking disabled (instance setting)")
            return
        if mode in ("low", "medium", "high"):
            request_params.setdefault("extra_body", {}).update(
                {"reasoning_effort": mode, "thinking": {"type": "enabled"}})
            logger.bind(tag=TAG).info(f"Thinking level={mode}: reasoning_effort set (instance setting)")
            return
        parsed_url = urlparse(self.base_url)
        domain = parsed_url.netloc
        model_name = (self.model_name or "").lower()
        for disabled_domain, params in THINKING_DISABLED_DOMAINS.items():
            if disabled_domain not in domain:
                continue
            exclusions = THINKING_DISABLED_MODEL_EXCLUSIONS.get(disabled_domain, ())
            if any(ex in model_name for ex in exclusions):
                logger.bind(tag=TAG).info(
                    f"Domain {domain} matches the rule to disable thinking, but model {self.model_name} always thinks and rejects this parameter, so it is not sent")
                break
            request_params.setdefault("extra_body", {}).update(params)
            logger.bind(tag=TAG).info(f"Disabled thinking for domain {domain}, parameters: {params}")
            break

    def _apply_chat_template_kwargs(self, request_params: dict):
        """Pass chat_template_kwargs to extra_body (only self-hosted OpenAI-compatible
        backends such as vLLM/SGLang recognize it, cloud services ignore it)"""
        if self.chat_template_kwargs:
            request_params.setdefault("extra_body", {})["chat_template_kwargs"] = self.chat_template_kwargs

    def response(self, session_id, dialogue, **kwargs):
        cancel_check = kwargs.get("cancel_check", lambda: False)
        if cancel_check():
            return
        if self.uses_responses_api:
            for text, _ in self._stream_responses(dialogue, **kwargs):
                if text:
                    yield text
            return
        dialogue = self.normalize_dialogue(dialogue)

        request_params = {
            "model": self.model_name,
            "messages": dialogue,
            "stream": True,
        }

        # Add optional parameters, only if they are not None
        optional_params = {
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "top_p": kwargs.get("top_p", self.top_p),
            "frequency_penalty": kwargs.get("frequency_penalty", self.frequency_penalty),
        }

        for key, value in optional_params.items():
            if value is not None:
                request_params[key] = value

        # Disable thinking
        self._apply_thinking_disabled(request_params)
        self._apply_chat_template_kwargs(request_params)

        responses = self.client.chat.completions.create(**request_params)

        def _contents():
            """Yield delta.content from each streaming chunk in turn."""
            for chunk in responses:
                if cancel_check():
                    break
                try:
                    delta = chunk.choices[0].delta if getattr(chunk, "choices", None) else None
                    content = getattr(delta, "content", "") if delta else ""
                except IndexError:
                    content = ""
                if content:
                    yield content

        try:
            for text in iter_answer_text(_contents()):
                yield text
        finally:
            responses.close()

    def response_with_functions(self, session_id, dialogue, functions=None, **kwargs):
        cancel_check = kwargs.get("cancel_check", lambda: False)
        if cancel_check():
            return
        if self.uses_responses_api:
            yield from self._stream_responses(dialogue, functions, **kwargs)
            return
        dialogue = self.normalize_dialogue(dialogue)

        request_params = {
            "model": self.model_name,
            "messages": dialogue,
            "stream": True,
            "tools": functions,
        }

        optional_params = {
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
            "temperature": kwargs.get("temperature", self.temperature),
            "top_p": kwargs.get("top_p", self.top_p),
            "frequency_penalty": kwargs.get("frequency_penalty", self.frequency_penalty),
        }

        for key, value in optional_params.items():
            if value is not None:
                request_params[key] = value

        # Disable thinking
        self._apply_thinking_disabled(request_params)
        self._apply_chat_template_kwargs(request_params)

        stream = self.client.chat.completions.create(**request_params)

        tag_filter = ThinkTagFilter()
        try:
            for chunk in stream:
                if cancel_check():
                    break
                if getattr(chunk, "choices", None):
                    delta = chunk.choices[0].delta
                    content = getattr(delta, "content", "")
                    tool_calls = getattr(delta, "tool_calls", None)
                    if content:
                        content = "".join(tag_filter.feed(content))
                    yield content, tool_calls
                elif isinstance(getattr(chunk, "usage", None), CompletionUsage):
                    usage_info = getattr(chunk, "usage", None)
                    logger.bind(tag=TAG).info(
                        f"Token usage: input {getattr(usage_info, 'prompt_tokens', 'unknown')}, "
                        f"output {getattr(usage_info, 'completion_tokens', 'unknown')}, "
                        f"total {getattr(usage_info, 'total_tokens', 'unknown')}"
                    )
            else:
                # The stream was read to the end: output the text still held by the
                # filter
                pending = "".join(tag_filter.flush())
                if pending:
                    yield pending, None
        finally:
            stream.close()
