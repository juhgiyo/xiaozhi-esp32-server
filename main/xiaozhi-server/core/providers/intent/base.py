from abc import ABC, abstractmethod
from typing import List, Dict
from config.logger import setup_logging

TAG = __name__
logger = setup_logging()


class IntentProviderBase(ABC):
    def __init__(self, config):
        self.config = config

    def set_llm(self, llm):
        self.llm = llm
        # Get the model name and type
        model_name = getattr(llm, "model_name", str(llm.__class__.__name__))
        # Write a more detailed log
        logger.bind(tag=TAG).info(f"LLM set for intent recognition: {model_name}")

    @abstractmethod
    async def detect_intent(self, conn, dialogue_history: List[Dict], text: str) -> str:
        """
        Detect the intent of the user's last sentence
        Args:
            dialogue_history: list of conversation history records, each with role and
            content
        Returns:
            The recognized intent as a JSON string that names a function, for example:
            - {"function_call": {"name": "continue_chat"}} (continue chatting)
            - {"function_call": {"name": "play_music", "arguments": {"song_name":
            "random"}}} (call a tool)
        """
        pass
