import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.handle.textMessageHandlerRegistry import TextMessageHandlerRegistry

TAG = __name__


class TextMessageProcessor:
    """Main message processor class"""

    def __init__(self, registry: TextMessageHandlerRegistry):
        self.registry = registry

    async def process_message(self, conn: "ConnectionHandler", message: str) -> None:
        """Main entry point for handling messages"""
        try:
            # Parse the JSON message
            msg_json = json.loads(message)

            # Handle the JSON message
            if isinstance(msg_json, dict):
                message_type = msg_json.get("type")

                # Write a log entry
                conn.logger.bind(tag=TAG).info(f"Received {message_type} message: {message}")

                # Get the handler and run it
                handler = self.registry.get_handler(message_type)
                if handler:
                    await handler.handle(conn, msg_json)
                else:
                    conn.logger.bind(tag=TAG).error(f"Received a message of unknown type: {message}")
            # Handle messages that are plain numbers
            elif isinstance(msg_json, int):
                conn.logger.bind(tag=TAG).info(f"Received a number message: {message}")
                await conn.websocket.send(message)

        except json.JSONDecodeError:
            # Forward messages that are not JSON
            conn.logger.bind(tag=TAG).error(f"Parsed an invalid message: {message}")
            await conn.websocket.send(message)
