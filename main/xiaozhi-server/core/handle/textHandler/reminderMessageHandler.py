from typing import Dict, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.handle.textMessageHandler import TextMessageHandler
from core.handle.textMessageType import TextMessageType


class ReminderTextMessageHandler(TextMessageHandler):
    """Handles the message that a reminder is due"""

    @property
    def message_type(self) -> TextMessageType:
        return TextMessageType.REMINDER

    async def handle(self, conn: "ConnectionHandler", msg_json: Dict[str, Any]) -> None:
        # Runs in the background, so that audio and an interruption are still handled
        conn.reminders.handle_message(
            # The device opened the connection for this, so it can also end with it
            new_conversation=msg_json.get("new_conversation") is True,
            # The user already turned off the ringing sound
            stopped=msg_json.get("stopped") is True,
        )
