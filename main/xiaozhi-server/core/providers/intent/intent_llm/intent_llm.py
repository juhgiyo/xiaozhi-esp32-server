import asyncio
from typing import List, Dict, TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from ..base import IntentProviderBase
from plugins_func.functions.play_music import initialize_music_handler
from plugins_func.functions.hass_init import _devices_text, _hass_plugin_config
from config.logger import setup_logging
from core.utils.util import get_system_error_response
import re
import json
import hashlib
import time



TAG = __name__
logger = setup_logging()


class IntentProvider(IntentProviderBase):
    def __init__(self, config):
        super().__init__(config)
        self.llm = None
        self.promot = ""
        # Import the global cache manager
        from core.utils.cache.manager import cache_manager, CacheType

        self.cache_manager = cache_manager
        self.CacheType = CacheType
        self.history_count = 4  # Use the last 4 conversation records by default

    def get_intent_system_prompt(self, functions_list: str) -> str:
        """
        Build the system prompt from the configured intent options and available
        functions
        Args:
            functions: list of available functions, as a JSON string
        Returns:
            The formatted system prompt
        """

        # Build the function descriptions
        functions_desc = "Available functions:\n"
        for func in functions_list:
            func_info = func.get("function", {})
            name = func_info.get("name", "")
            desc = func_info.get("description", "")
            params = func_info.get("parameters", {})

            functions_desc += f"\nFunction name: {name}\n"
            functions_desc += f"Description: {desc}\n"

            if params:
                functions_desc += "Parameters:\n"
                for param_name, param_info in params.get("properties", {}).items():
                    param_desc = param_info.get("description", "")
                    param_type = param_info.get("type", "")
                    functions_desc += f"- {param_name} ({param_type}): {param_desc}\n"

            functions_desc += "---\n"

        prompt = (
            "[STRICT FORMAT] You must return only JSON. Never return any natural language!\n\n"
            "You are an intent recognition assistant. Analyze the last thing the user said, work out the intent, and call the matching function.\n\n"
            "[IMPORTANT RULES] For the following kinds of questions, return result_for_context directly without calling a function:\n"
            "- The current time (such as: what time is it, tell me the time)\n"
            "- The date today (such as: what is the date today, what day of the week is it)\n"
            "- The lunar date today (such as: what is the lunar date today)\n"
            "- The current city (such as: where am I, do you know which city I am in)\n"
            "The system builds these answers from the context.\n\n"
            "- If the user asks a question about exiting with words such as 'why' or 'how' (for example 'why did you exit?'), they are not asking you to exit. Return {'function_call': {'name': 'continue_chat'}}\n"
            "- Call handle_exit_intent only when the user clearly asks to end the conversation, such as 'exit', 'goodbye', 'end the conversation', or 'I don't want to talk to you anymore'\n\n"
            f"{functions_desc}\n"
            "Steps:\n"
            "1. Analyze what the user said and work out the intent\n"
            "2. Check whether it is one of the basic questions above (time, date, and so on). If so, return result_for_context\n"
            "3. Choose the best matching function from the list of available functions\n"
            "4. If a function matches, build the function_call\n"
            '5. If no function matches, return {"function_call": {"name": "continue_chat"}}\n\n'
            "Output requirements:\n"
            "1. Return pure JSON without any other text\n"
            "2. It must contain the function_call field\n"
            "3. function_call must contain the name field\n"
            "4. If the function needs parameters, it must contain the arguments field\n\n"
            "Examples:\n"
            "```\n"
            "User: What time is it?\n"
            'Return: {"function_call": {"name": "result_for_context"}}\n'
            "```\n"
            "```\n"
            "User: What is the battery level?\n"
            'Return: {"function_call": {"name": "get_battery_level", "arguments": {"response_success": "The battery is at {value}%", "response_failure": "Could not get the battery level"}}}\n'
            "```\n"
            "```\n"
            "User: What is the screen brightness?\n"
            'Return: {"function_call": {"name": "self_screen_get_brightness"}}\n'
            "```\n"
            "```\n"
            "User: Set the screen brightness to 50%\n"
            'Return: {"function_call": {"name": "self_screen_set_brightness", "arguments": {"brightness": 50}}}\n'
            "```\n"
            "```\n"
            "User: I want to end the conversation\n"
            'Return: {"function_call": {"name": "handle_exit_intent", "arguments": {"say_goodbye": "goodbye"}}}\n'
            "```\n"
            "```\n"
            "User: Hello\n"
            'Return: {"function_call": {"name": "continue_chat"}}\n'
            "```\n\n"
            "Notes:\n"
            "1. Return only JSON, without any other text\n"
            '2. First check whether the user asks for basic information (time, date, and so on). If so, return {"function_call": {"name": "result_for_context"}} without arguments\n'
            '3. If no function matches, return {"function_call": {"name": "continue_chat"}}\n'
            "4. Make sure the JSON is valid and contains all required fields\n"
            "5. result_for_context needs no parameters. The system gets the information from the context\n"
            "Special cases:\n"
            "- If the user gives several commands at once (such as 'turn on the light and turn up the volume')\n"
            "- return a JSON array of several function_calls\n"
            "- Example: {'function_calls': [{name:'light_on'}, {name:'volume_up'}]}\n\n"
            "[FINAL WARNING] Never output any natural language, emoji, or explanations! Output only valid JSON! Breaking this rule causes a system error!"
        )
        return prompt

    async def replyResult(self, text: str, original_text: str, language: str):
        """Use asyncio.to_thread to avoid blocking the event loop"""
        try:
            user_prompt = (
                "Based on the content above, reply to the user the way a person would talk. Keep it short and return only the reply. "
                f"Reply in {language}. The user now says: {original_text}"
            )
            # Run the synchronous blocking call in the thread pool with to_thread,
            # without blocking the event loop
            llm_result = await asyncio.to_thread(
                self.llm.response_no_stream,
                system_prompt=text,
                user_prompt=user_prompt,
            )
            return llm_result
        except Exception as e:
            logger.bind(tag=TAG).error(f"Error in generating reply result: {e}")
            return get_system_error_response(self.config)

    async def detect_intent(
        self, conn: "ConnectionHandler", dialogue_history: List[Dict], text: str
    ) -> str:
        if not self.llm:
            raise ValueError("LLM provider not set")
        if conn.func_handler is None:
            return '{"function_call": {"name": "continue_chat"}}'

        # Record the overall start time
        total_start_time = time.time()

        # Print the model being used
        model_info = getattr(self.llm, "model_name", str(self.llm.__class__.__name__))
        logger.bind(tag=TAG).debug(f"Using intent recognition model: {model_info}")

        # Compute the cache key
        cache_key = hashlib.md5((conn.device_id + text).encode()).hexdigest()

        # Check the cache
        cached_intent = self.cache_manager.get(self.CacheType.INTENT, cache_key)
        if cached_intent is not None:
            cache_time = time.time() - total_start_time
            logger.bind(tag=TAG).debug(
                f"Using a cached intent: {cache_key} -> {cached_intent}, took: {cache_time:.4f}s"
            )
            return cached_intent

        if self.promot == "":
            functions = conn.func_handler.get_functions()
            if hasattr(conn, "mcp_client"):
                mcp_tools = conn.mcp_client.get_available_tools()
                if mcp_tools is not None and len(mcp_tools) > 0:
                    if functions is None:
                        functions = []
                    functions.extend(mcp_tools)

            self.promot = self.get_intent_system_prompt(functions)

        music_config = initialize_music_handler(conn)
        music_file_names = music_config["music_file_names"]
        prompt_music = f"{self.promot}\n<musicNames>{music_file_names}\n</musicNames>"

        plugin_config = _hass_plugin_config(conn.config.get("plugins", {}))
        devices_text = _devices_text(plugin_config.get("devices", ""))
        if devices_text:
            hass_prompt = "\nThese are the smart devices in my home (location, device name, entity_id), which can be controlled through Home Assistant\n"
            prompt_music += hass_prompt + devices_text + "\n"

        logger.bind(tag=TAG).debug(f"User prompt: {prompt_music}")

        # Build the prompt with the user's conversation history
        msgStr = ""

        # Get the recent conversation history
        start_idx = max(0, len(dialogue_history) - self.history_count)
        for i in range(start_idx, len(dialogue_history)):
            msgStr += f"{dialogue_history[i].role}: {dialogue_history[i].content}\n"

        msgStr += f"User: {text}\n"
        user_prompt = f"current dialogue:\n{msgStr}"

        # Record when preprocessing finished
        preprocess_time = time.time() - total_start_time
        logger.bind(tag=TAG).debug(f"Intent recognition preprocessing took: {preprocess_time:.4f}s")

        # Recognize the intent with the LLM
        llm_start_time = time.time()
        logger.bind(tag=TAG).debug(f"Starting the LLM intent recognition call, model: {model_info}")

        try:
            # Run the synchronous blocking call in the thread pool with to_thread, to
            # avoid blocking the event loop
            intent = await asyncio.to_thread(
                self.llm.response_no_stream,
                system_prompt=prompt_music,
                user_prompt=user_prompt,
            )
        except Exception as e:
            logger.bind(tag=TAG).error(f"Error in intent detection LLM call: {e}")
            return '{"function_call": {"name": "continue_chat"}}'

        # Record when the LLM call finished
        llm_time = time.time() - llm_start_time
        logger.bind(tag=TAG).debug(
            f"LLM intent recognition finished, model: {model_info}, call took: {llm_time:.4f}s"
        )

        # Record when postprocessing started
        postprocess_start_time = time.time()

        # Clean up and parse the response
        intent = intent.strip()
        # Try to extract the JSON part
        match = re.search(r"\{.*\}", intent, re.DOTALL)
        if match:
            intent = match.group(0)

        # Record the total processing time
        total_time = time.time() - total_start_time
        logger.bind(tag=TAG).debug(
            f"[Intent recognition performance] model: {model_info}, total: {total_time:.4f}s, LLM call: {llm_time:.4f}s, query: '{text[:20]}...'"
        )

        # Try to parse it as JSON
        try:
            intent_data = json.loads(intent)
            # If it contains function_call, format it for further processing
            if "function_call" in intent_data:
                function_data = intent_data["function_call"]
                function_name = function_data.get("name")
                function_args = function_data.get("arguments", {})

                # Log the recognized function call
                logger.bind(tag=TAG).info(
                    f"LLM recognized intent: {function_name}, arguments: {function_args}"
                )

                # Handle the different types of intent
                if function_name == "result_for_context":
                    # Handle basic information queries by building the result from
                    # context
                    logger.bind(tag=TAG).info(
                        "Detected a result_for_context intent, answering directly from context"
                    )

                elif function_name == "continue_chat":
                    # Handle normal conversation
                    # Keep messages that are not related to tools
                    clean_history = [
                        msg
                        for msg in conn.dialogue.dialogue
                        if msg.role not in ["tool", "function"]
                    ]
                    conn.dialogue.dialogue = clean_history

                else:
                    # Handle function calls
                    logger.bind(tag=TAG).info(f"Detected a function call intent: {function_name}")

            # Handle caching and return in one place
            self.cache_manager.set(self.CacheType.INTENT, cache_key, intent)
            postprocess_time = time.time() - postprocess_start_time
            logger.bind(tag=TAG).debug(f"Intent postprocessing took: {postprocess_time:.4f}s")
            return intent
        except json.JSONDecodeError:
            # Postprocessing time
            postprocess_time = time.time() - postprocess_start_time
            logger.bind(tag=TAG).error(
                f"Could not parse the intent JSON: {intent}, postprocessing took: {postprocess_time:.4f}s"
            )
            # If parsing fails, return "continue chatting" by default
            return '{"function_call": {"name": "continue_chat"}}'
