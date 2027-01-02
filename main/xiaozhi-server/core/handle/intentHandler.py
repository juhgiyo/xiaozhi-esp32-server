import json
import uuid
import asyncio
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils.dialogue import Message
from core.providers.tts.dto.dto import ContentType
from core.handle.helloHandle import checkWakeupWords
from plugins_func.register import Action, ActionResponse
from core.handle.sendAudioHandle import send_stt_message
from core.handle.reportHandle import enqueue_tool_report
from core.utils.util import (
    get_location_setting,
    get_output_language,
    matches_phrase,
    remove_punctuation_and_length,
)
from core.providers.tts.dto.dto import TTSMessageDTO, SentenceType

TAG = __name__


async def handle_user_intent(conn: "ConnectionHandler", text, speaker=None):
    # Preprocess the input text, which may be JSON
    try:
        if text.strip().startswith("{") and text.strip().endswith("}"):
            parsed_data = json.loads(text)
            if isinstance(parsed_data, dict) and "content" in parsed_data:
                text = parsed_data["content"]  # Extract content for intent analysis
                conn.current_speaker = parsed_data.get("speaker")  # Keep the speaker information
    except (json.JSONDecodeError, TypeError):
        pass

    # Check for an explicit exit command
    _, filtered_text = remove_punctuation_and_length(text)
    if await check_direct_exit(conn, filtered_text):
        return True

    # Check for a wake word
    if await checkWakeupWords(conn, filtered_text):
        return True

    if conn.intent_type == "function_call":
        # Use the chat method with function calling, without further intent analysis
        return False
    # Analyze the intent with the LLM
    intent_result = await analyze_intent_with_llm(conn, text)
    if not intent_result:
        return False
    # Generate sentence_id at the start of the session
    conn.sentence_id = str(uuid.uuid4().hex)
    # Handle the different intents
    return await process_intent_result(conn, intent_result, text, speaker=speaker)


async def check_direct_exit(conn: "ConnectionHandler", text):
    """Check for an explicit exit command"""
    _, text = remove_punctuation_and_length(text)
    if matches_phrase(text, conn.cmd_exit):
        reminders = getattr(conn, "reminders", None)
        if reminders and reminders.is_answer(text):
            # The language model saves the answer
            return False
        conn.logger.bind(tag=TAG).info(f"Recognized an explicit exit command: {text}")
        end_prompt = conn.config.get("end_prompt") or {}
        if not conn.tts or end_prompt.get("enable", True) is False:
            conn.close_after_chat = True
            await send_stt_message(conn, text)
            await conn.close()
            return True
        # Say goodbye, so the user knows that the command worked. The connection closes
        # once the goodbye has played.
        conn.sentence_id = uuid.uuid4().hex
        conn.client_abort = False
        conn.close_after_chat = True
        await send_stt_message(conn, text)
        speak_txt(conn, get_goodbye(text))
        return True
    return False


def get_goodbye(text: str) -> str:
    """Return a short goodbye in the language of the exit command"""
    if any("가" <= char <= "힣" for char in text):
        return "안녕! 또 만나!"
    return "Goodbye! Talk to you soon!"


async def analyze_intent_with_llm(conn: "ConnectionHandler", text):
    """Analyze the user's intent with the LLM"""
    if not hasattr(conn, "intent") or not conn.intent:
        conn.logger.bind(tag=TAG).warning("The intent recognition service is not initialized")
        return None

    # Conversation history
    dialogue = conn.dialogue
    try:
        intent_result = await conn.intent.detect_intent(conn, dialogue.dialogue, text)
        return intent_result
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"Intent recognition failed: {str(e)}")

    return None


async def process_intent_result(
    conn: "ConnectionHandler", intent_result, original_text, speaker=None
):
    """Handle the intent recognition result"""
    try:
        # Try to parse the result as JSON
        intent_data = json.loads(intent_result)

        # Check for a function_call
        if "function_call" in intent_data:
            # Got a function_call directly from intent recognition
            conn.logger.bind(tag=TAG).debug(
                f"Detected an intent result in function_call format: {intent_data['function_call']['name']}"
            )
            function_name = intent_data["function_call"]["name"]
            if function_name == "continue_chat":
                return False

            if function_name == "result_for_context":
                await send_stt_message(conn, original_text)
                conn.client_abort = False

                def process_context_result():
                    conn.dialogue.put(Message(role="user", content=original_text))

                    from core.utils.current_time import get_current_time_info

                    current_time, today_date, today_weekday, lunar_date = (
                        get_current_time_info(
                            get_location_setting(conn.config, "timezone")
                        )
                    )

                    # Build the basic prompt with context
                    context_prompt = f"""Current time: {current_time}
                                        Today's date: {today_date} ({today_weekday})
                                        Today's lunar date: {lunar_date}

                                        Answer the user's question based on the information above: {original_text}"""

                    # Call asynchronously to avoid blocking the event loop and the audio
                    # of other devices
                    try:
                        response = asyncio.run_coroutine_threadsafe(
                            conn.intent.replyResult(
                                context_prompt, original_text, get_output_language(conn.config)
                            ),
                            conn.loop,
                        ).result()
                    except Exception as e:
                        conn.logger.bind(tag=TAG).error(f"LLM failed to generate a reply: {e}")
                        response = None
                    if response:
                        speak_txt(conn, response)

                conn.executor.submit(process_context_result)
                return True

            function_args = {}
            if "arguments" in intent_data["function_call"]:
                function_args = intent_data["function_call"]["arguments"]
                if function_args is None:
                    function_args = {}
            # Make sure the arguments are a JSON string
            if isinstance(function_args, dict):
                function_args = json.dumps(function_args)

            function_call_data = {
                "name": function_name,
                "id": str(uuid.uuid4().hex),
                "arguments": function_args,
            }

            await send_stt_message(conn, original_text)
            conn.client_abort = False

            # Prepare the tool call arguments
            tool_input = {}
            if function_args:
                if isinstance(function_args, str):
                    tool_input = json.loads(function_args) if function_args else {}
                elif isinstance(function_args, dict):
                    tool_input = function_args

            # Report the tool call
            enqueue_tool_report(conn, function_name, tool_input)

            # Run the function call and handle the result in the executor
            def process_function_call():
                conn.dialogue.put(Message(role="user", content=original_text))
                
                # Tool call timeout
                tool_call_timeout = int(conn.config.get("tool_call_timeout", 30))
                # Use the unified tool handler for all tool calls
                try:
                    result = asyncio.run_coroutine_threadsafe(
                        conn.func_handler.handle_llm_function_call(
                            conn, function_call_data, speaker=speaker
                        ),
                        conn.loop,
                    ).result(timeout=tool_call_timeout)
                except Exception as e:
                    conn.logger.bind(tag=TAG).error(f"Tool call failed: {e}")
                    result = ActionResponse(
                        action=Action.ERROR, result="The tool call timed out. Please try again in a moment.", response="The tool call timed out. Please try again in a moment."
                    )

                # Report the tool call result
                if result:
                    enqueue_tool_report(conn, function_name, tool_input, str(result.result) if result.result else None, report_tool_call=False)

                    if result.action == Action.RESPONSE:  # Reply to the client directly
                        text = result.response
                        if text is not None:
                            speak_txt(conn, text)
                    elif result.action == Action.REQLLM:  # Ask the LLM for a reply after calling the function
                        text = result.result
                        conn.dialogue.put(Message(role="tool", content=text))
                        # Call asynchronously to avoid blocking the event loop and the
                        # audio of other devices
                        try:
                            llm_result = asyncio.run_coroutine_threadsafe(
                                conn.intent.replyResult(
                                    text, original_text, get_output_language(conn.config)
                                ),
                                conn.loop,
                            ).result()
                        except Exception as e:
                            conn.logger.bind(tag=TAG).error(f"LLM failed to generate a reply: {e}")
                            llm_result = text
                        if llm_result is None:
                            llm_result = text
                        speak_txt(conn, llm_result)
                    elif (
                        result.action == Action.NOTFOUND
                        or result.action == Action.ERROR
                    ):
                        text = result.response if result.response else result.result
                        if text is not None:
                            speak_txt(conn, text)
                    elif function_name != "play_music":
                        # For backward compatibility with original code
                        # Get the latest text index
                        text = result.response
                        if text is None:
                            text = result.result
                        if text is not None:
                            speak_txt(conn, text)

            # Run the function in the thread pool
            conn.executor.submit(process_function_call)
            return True
        return False
    except json.JSONDecodeError as e:
        conn.logger.bind(tag=TAG).error(f"Error while handling the intent result: {e}")
        return False


def speak_txt(conn: "ConnectionHandler", text):
    # Record the text for this sentence_id
    conn.tts.store_tts_text(conn.sentence_id, text)

    conn.tts.tts_text_queue.put(
        TTSMessageDTO(
            sentence_id=conn.sentence_id,
            sentence_type=SentenceType.FIRST,
            content_type=ContentType.ACTION,
        )
    )
    conn.tts.tts_one_sentence(conn, ContentType.TEXT, content_detail=text)
    conn.tts.tts_text_queue.put(
        TTSMessageDTO(
            sentence_id=conn.sentence_id,
            sentence_type=SentenceType.LAST,
            content_type=ContentType.ACTION,
        )
    )
    conn.dialogue.put(Message(role="assistant", content=text))
