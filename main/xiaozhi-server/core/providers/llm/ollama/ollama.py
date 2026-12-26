from config.logger import setup_logging
from openai import OpenAI
from urllib.parse import urlsplit
import json
from core.providers.llm.base import LLMProviderBase
from core.utils.textUtils import ThinkTagFilter

TAG = __name__
logger = setup_logging()


class LLMProvider(LLMProviderBase):
    def __init__(self, config):
        self.model_name = config.get("model_name")
        self.base_url = (
            str(config.get("base_url") or "").strip() or "http://localhost:11434"
        ).rstrip("/")
        # Support users who enter a complete endpoint
        if self.base_url.endswith("/chat/completions"):
            self.base_url = self.base_url[:-len("/chat/completions")].rstrip("/")
        # Initialize OpenAI client with Ollama base URL
        # Add /v1 to plain host addresses (Ollama's default). Addresses with a path are
        # used as entered
        if not urlsplit(self.base_url).path.strip("/"):
            self.base_url = f"{self.base_url}/v1"

        self.client = OpenAI(
            base_url=self.base_url,
            api_key=config.get("api_key") or "ollama",
        )

        # Check whether this is a qwen3 model
        self.is_qwen3 = self.model_name and self.model_name.lower().startswith("qwen3")

    def response(self, session_id, dialogue, **kwargs):
        # For qwen3 models, add the /no_think command to the user's last message
        if self.is_qwen3:
            # Copy the dialogue list, so the original is not modified
            dialogue_copy = dialogue.copy()

            # Find the last user message
            for i in range(len(dialogue_copy) - 1, -1, -1):
                if dialogue_copy[i]["role"] == "user":
                    # Add the /no_think command before the user message
                    dialogue_copy[i]["content"] = (
                        "/no_think " + dialogue_copy[i]["content"]
                    )
                    logger.bind(tag=TAG).debug(f"Added the /no_think command for the qwen3 model")
                    break

            # Use the modified dialogue
            dialogue = dialogue_copy

        responses = self.client.chat.completions.create(
            model=self.model_name, messages=dialogue, stream=True
        )
        tag_filter = ThinkTagFilter()

        try:
            for chunk in responses:
                try:
                    delta = (
                        chunk.choices[0].delta
                        if getattr(chunk, "choices", None)
                        else None
                    )
                    content = delta.content if hasattr(delta, "content") else ""
                except Exception as e:
                    logger.bind(tag=TAG).error(f"Error processing chunk: {e}")
                    continue
                if content:
                    for text in tag_filter.feed(content):
                        yield text
            for text in tag_filter.flush():
                yield text
        finally:
            responses.close()

    def response_with_functions(self, session_id, dialogue, functions=None):
        # For qwen3 models, add the /no_think command to the user's last message
        if self.is_qwen3:
            # Copy the dialogue list, so the original is not modified
            dialogue_copy = dialogue.copy()

            # Find the last user message
            for i in range(len(dialogue_copy) - 1, -1, -1):
                if dialogue_copy[i]["role"] == "user":
                    # Add the /no_think command before the user message
                    dialogue_copy[i]["content"] = (
                        "/no_think " + dialogue_copy[i]["content"]
                    )
                    logger.bind(tag=TAG).debug(f"Added the /no_think command for the qwen3 model")
                    break

            # Use the modified dialogue
            dialogue = dialogue_copy

        stream = self.client.chat.completions.create(
            model=self.model_name,
            messages=dialogue,
            stream=True,
            tools=functions,
        )

        tag_filter = ThinkTagFilter()

        try:
            for chunk in stream:
                try:
                    delta = (
                        chunk.choices[0].delta
                        if getattr(chunk, "choices", None)
                        else None
                    )
                    content = delta.content if hasattr(delta, "content") else None
                    tool_calls = (
                        delta.tool_calls if hasattr(delta, "tool_calls") else None
                    )
                except Exception as e:
                    logger.bind(tag=TAG).error(f"Error processing function chunk: {e}")
                    continue

                if tool_calls:
                    yield None, tool_calls
                    continue
                if content:
                    for text in tag_filter.feed(content):
                        yield text, None
            for text in tag_filter.flush():
                yield text, None
        finally:
            stream.close()
