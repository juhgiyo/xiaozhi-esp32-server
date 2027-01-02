import uuid
import re
from typing import List, Dict
from datetime import datetime

from core.utils.current_time import get_current_time
from core.utils.reply_language import get_language_hint
from core.utils.voiceprint_provider import UNKNOWN_SPEAKER_NAME


class Message:
    def __init__(
            self,
            role: str,
            content: str = None,
            uniq_id: str = None,
            tool_calls=None,
            tool_call_id=None,
            is_temporary=False,
            is_carried_over=False,
    ):
        self.uniq_id = uniq_id if uniq_id is not None else str(uuid.uuid4())
        self.role = role
        self.content = content
        self.tool_calls = tool_calls
        self.tool_call_id = tool_call_id
        self.is_temporary = is_temporary  # Marks temporary messages (such as tool call reminders)
        self.is_carried_over = is_carried_over  # Marks messages of the previous connection


class Dialogue:
    def __init__(self, timezone: str = ""):
        self.dialogue: List[Message] = []
        self.timezone = timezone
        # The open reminders and how to handle the answers, for the system prompt
        self.reminders = ""
        # Reply in the language that the user speaks, instead of a fixed one
        self.auto_language = False
        # Get the current time
        self.current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def put(self, message: Message):
        self.dialogue.append(message)

    def getMessages(self, m, dialogue):
        if m.tool_calls is not None:
            dialogue.append({"role": m.role, "tool_calls": m.tool_calls})
        elif m.role == "tool":
            dialogue.append(
                {
                    "role": m.role,
                    "tool_call_id": (
                        str(uuid.uuid4()) if m.tool_call_id is None else m.tool_call_id
                    ),
                    "content": m.content,
                }
            )
        else:
            dialogue.append({"role": m.role, "content": m.content})

    def get_llm_dialogue(self) -> List[Dict[str, str]]:
        # Call get_llm_dialogue_with_memory directly with None as memory_str
        # This way the speaker feature works on every call path
        return self.get_llm_dialogue_with_memory(None, None)

    def update_system_message(self, new_content: str):
        """Update or add the system message"""
        # Find the first system message
        system_msg = next((msg for msg in self.dialogue if msg.role == "system"), None)
        if system_msg:
            system_msg.content = new_content
        else:
            self.put(Message(role="system", content=new_content))

    def _ensure_tool_calls_complete(self, messages: List[Message]) -> List[Message]:
        """
        Make sure every tool_call has a matching tool response
        Repairs tool_calls left dangling by an interruption, so the LLM API does not
        return a 400 error
        """
        pending_tool_calls = set()
        result = []

        for msg in messages:
            result.append(msg)

            if msg.role == "assistant" and msg.tool_calls:
                for tc in msg.tool_calls:
                    tc_id = tc.get("id") if isinstance(tc, dict) else getattr(tc, "id", None)
                    if tc_id:
                        pending_tool_calls.add(tc_id)

            elif msg.role == "tool" and msg.tool_call_id:
                pending_tool_calls.discard(msg.tool_call_id)

        for missing_id in pending_tool_calls:
            dummy_tool_msg = Message(
                role="tool",
                content='{"status": "interrupted", "message": "The action was canceled or interrupted"}',
                tool_call_id=missing_id
            )
            result.append(dummy_tool_msg)

        return result

    def get_llm_dialogue_with_memory(
            self, memory_str: str = None, voiceprint_config: dict = None,
            current_speaker: str = None,
    ) -> List[Dict[str, str]]:
        # Build the conversation
        dialogue = []

        # Add the system prompt and memory
        system_message = next(
            (msg for msg in self.dialogue if msg.role == "system"), None
        )

        if system_message:
            full_prompt = system_message.content

            # Replace the time placeholder
            full_prompt = full_prompt.replace(
                "{{current_time}}", get_current_time(self.timezone)
            )

            # Fill in the memory
            if memory_str is not None:
                full_prompt = re.sub(
                    r"<memory>.*?</memory>",
                    f"<memory>\n{memory_str}\n</memory>",
                    full_prompt,
                    flags=re.DOTALL,
                )

            # Append the speaker information
            try:
                current_speaker_name = (current_speaker or "").strip()
                # Output speakers_info only if a valid identity is injected in this
                # turn, so names in the list are not repeated every turn and the model
                # does not keep using them. Later turns do not inject the identity again
                # and rely on the first turn in the history
                if current_speaker_name and current_speaker_name != UNKNOWN_SPEAKER_NAME:
                    speakers = voiceprint_config.get("speakers", [])
                    speakers_info = "\n<speakers_info>"
                    speakers_info += f"\nCurrent speaker: {current_speaker_name}"
                    for speaker_str in speakers:
                        try:
                            parts = speaker_str.split(",", 2)
                            if len(parts) >= 2:
                                name = parts[1].strip()
                                description = (
                                    parts[2].strip() if len(parts) >= 3 else ""
                                )
                                speakers_info += f"\n- {name}：{description}"
                        except:
                            pass
                    speakers_info += "\n</speakers_info>"
                    full_prompt += speakers_info
            except:
                pass

            if self.reminders:
                full_prompt += "\n" + self.reminders

            dialogue.append({"role": "system", "content": full_prompt})

        # Second part: few-shot examples (constant within a session)
        non_system_messages = [m for m in self.dialogue if m.role != "system"]
        fewshot_messages = [m for m in non_system_messages if m.is_temporary]
        complete_fewshot = self._ensure_tool_calls_complete(fewshot_messages)
        for m in complete_fewshot:
            self.getMessages(m, dialogue)

        # Third part: the actual conversation history (without few-shot)
        actual_messages = [m for m in non_system_messages if not m.is_temporary]
        complete_actual = self._ensure_tool_calls_complete(actual_messages)
        for m in complete_actual:
            self.getMessages(m, dialogue)

        # Only in the request, not in the history. At the end, because the model follows
        # it better there than in the system prompt
        if self.auto_language and dialogue and dialogue[-1]["role"] in ("user", "tool"):
            replies = [m.content for m in actual_messages if m.role == "assistant"]
            hint = get_language_hint(
                [m.content for m in actual_messages if m.role == "user"],
                next((text for text in reversed(replies) if text), None),
            )
            if hint and dialogue[-1]["role"] == "user":
                dialogue[-1]["content"] = f"{dialogue[-1]['content']}\n{hint}"
            elif hint:
                # The model ignores instructions inside a tool result
                dialogue.append({"role": "user", "content": hint})

        return dialogue
