import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
TAG = __name__


async def handleAbortMessage(conn: "ConnectionHandler", from_device: bool = True):
    """Handle an abort message. from_device=True: a device message that may arrive late,
    so check for staleness first;
    False: an interruption started by the server (AEC, barge-in before a turn), applied
    directly to the current state.
    """
    conn.logger.bind(tag=TAG).info("Abort message received")

    # Staleness check: drop the abort if the turn it belongs to
    # (audio_flow_control["sentence_id"]) is not the current one. client_is_speaking
    # cannot be used (always True after a new turn starts). The cost is that a real
    # interruption while thinking is also dropped.
    if from_device:
        playing_turn = getattr(conn, "audio_flow_control", {}).get("sentence_id")
        if playing_turn is not None and playing_turn != conn.sentence_id:
            return
        reminders = getattr(conn, "reminders", None)
        if reminders:
            reminders.interrupted(conn.sentence_id)

    # Set the aborted state, which interrupts the LLM and TTS tasks
    conn.close_after_chat = False
    conn.client_abort = True
    conn.clear_queues()
    # Stop the client's speaking state
    await conn.websocket.send(
        json.dumps({"type": "tts", "state": "stop", "session_id": conn.session_id})
    )
    conn.clearSpeakStatus()
    conn.logger.bind(tag=TAG).info("Abort message received-end")
