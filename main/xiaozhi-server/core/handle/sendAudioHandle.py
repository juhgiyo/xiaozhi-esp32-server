import json
import time
import asyncio
import opuslib_next
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils import textUtils
from core.utils.util import audio_to_conn_data, get_end_prompt
from core.providers.tts.dto.dto import SentenceType
from core.utils.audioRateController import AudioRateController

TAG = __name__
AUDIO_FRAME_DURATION = 60  # Audio frame duration (milliseconds), aligned with 60 ms Opus frames
PRE_BUFFER_COUNT = 2  # Number of frames of the first segment sent without queueing, so rate control does not delay the first frame


async def sendAudioMessage(conn: "ConnectionHandler", sentenceType, audios, text, sentence_id=None):
    sentence_id = sentence_id or conn.sentence_id
    # Skip leftover audio from an old sentence
    if conn.client_abort or sentence_id != conn.sentence_id:
        return

    if conn.tts.tts_audio_first_sentence:
        conn.logger.bind(tag=TAG).info(f"Sending the first speech segment: {text}")
        conn.tts.tts_audio_first_sentence = False

    if sentenceType == SentenceType.FIRST:
        # Later messages of the same sentence go into the rate control queue. Anything
        # else is sent immediately
        if (
            hasattr(conn, "audio_rate_controller")
            and conn.audio_rate_controller
            and getattr(conn, "audio_flow_control", {}).get("sentence_id")
            == conn.sentence_id
        ):
            conn.audio_rate_controller.add_message(
                lambda: send_tts_message(conn, "sentence_start", text, sentence_id)
            )
        else:
            # New sentence or rate controller not initialized, so send immediately
            await send_tts_message(conn, "sentence_start", text, sentence_id)

    if conn.client_abort or sentence_id != conn.sentence_id:
        return
    await sendAudio(conn, audios)
    if conn.client_abort or sentence_id != conn.sentence_id:
        return
    # Send the sentence start message
    if sentenceType is not SentenceType.MIDDLE:
        conn.logger.bind(tag=TAG).info(f"Sending audio message: {sentenceType}, {text}")

    # Send the end message (if this is the last text)
    # Calls need to stay in the speaking state
    if not conn.calling and sentenceType == SentenceType.LAST:
        await send_tts_message(conn, "stop", None, sentence_id)
        if conn.client_abort or sentence_id != conn.sentence_id:
            return
        if conn.close_after_chat:
            await conn.close()


async def _wait_for_audio_completion(conn: "ConnectionHandler"):
    """
    Wait for the audio queue to empty and the pre-buffered packets to finish playing

    Args:
        conn: connection object
    """
    if hasattr(conn, "audio_rate_controller") and conn.audio_rate_controller:
        rate_controller = conn.audio_rate_controller
        send_delay_ms = conn.config.get("tts_audio_send_delay", 0)
        conn.logger.bind(tag=TAG).debug(
            f"Waiting for audio to be sent, {len(rate_controller.queue)} packets left in the queue"
        )
        await rate_controller.queue_empty_event.wait()

        if send_delay_ms > 0:
            # Custom pacing: wait for the last frame to finish playing on the client
            playback_time = 2 * rate_controller.interval_ms / 1000.0
        else:
            # Default pacing: the first N frames were sent directly as a pre-buffer, so
            # wait for them to finish playing
            playback_time = (PRE_BUFFER_COUNT + 2) * rate_controller.interval_ms / 1000.0
        await asyncio.sleep(playback_time)

        conn.logger.bind(tag=TAG).debug("Audio sent")


async def _send_to_mqtt_gateway(
    conn: "ConnectionHandler", opus_packet, timestamp, sequence
):
    """
    Send an Opus packet with a 16-byte header to mqtt_gateway, and cache the audio for
    AEC
    Args:
        conn: connection object
        opus_packet: Opus packet
        timestamp: timestamp
        sequence: sequence number
    """
    # When server-side AEC is enabled, cache the downlink PCM as the cancellation
    # reference
    if conn.client_aec and timestamp > 0:
        if not hasattr(conn, "aec_audio_cache"):
            conn.aec_audio_cache = {}
            conn.aec_audio_cache_time = {}
            conn._send_opus_decoder = opuslib_next.Decoder(16000, 1)
        # Decode Opus to PCM and cache it
        pcm_data = conn._send_opus_decoder.decode(bytes(opus_packet), 960)
        conn.aec_audio_cache[timestamp] = bytes(pcm_data)
        conn.aec_audio_cache_time[timestamp] = time.time()

    # Add a 16-byte header to the Opus packet
    header = bytearray(16)
    header[0] = 1  # type
    header[2:4] = len(opus_packet).to_bytes(2, "big")  # payload length
    header[4:8] = sequence.to_bytes(4, "big")  # sequence
    header[8:12] = timestamp.to_bytes(4, "big")  # Timestamp
    header[12:16] = len(opus_packet).to_bytes(4, "big")  # Opus length

    # Send the complete packet with the header
    complete_packet = bytes(header) + opus_packet
    await conn.websocket.send(complete_packet)


async def sendAudio(
    conn: "ConnectionHandler", audios, frame_duration=AUDIO_FRAME_DURATION
):
    """
    Send audio packets with precise rate control by AudioRateController

    Args:
        conn: connection object
        audios: one Opus packet (bytes) or a list of Opus packets
        frame_duration: frame duration (milliseconds), the global constant
        AUDIO_FRAME_DURATION by default
    """
    if audios is None or len(audios) == 0:
        return

    send_delay_ms = conn.config.get("tts_audio_send_delay", 0)
    is_single_packet = isinstance(audios, bytes)

    # Initialize or get the RateController
    rate_controller, flow_control = _get_or_create_rate_controller(
        conn, frame_duration, is_single_packet, send_delay_ms
    )

    # Convert to a list in every case
    audio_list = [audios] if is_single_packet else audios

    # Send the audio packets
    await _send_audio_with_rate_control(
        conn, audio_list, rate_controller, flow_control, send_delay_ms
    )


def _get_or_create_rate_controller(
    conn: "ConnectionHandler", frame_duration, is_single_packet, send_delay_ms=0
):
    """
    Get or create the RateController and flow_control

    Args:
        conn: connection object
        frame_duration: frame duration
        is_single_packet: whether this is single packet mode (True: one packet of a TTS
        stream, False: batch)
        send_delay_ms: custom send interval (milliseconds).

    Returns:
        (rate_controller, flow_control)
    """
    # Check whether the controller needs a reset
    need_reset = False

    if not hasattr(conn, "audio_rate_controller"):
        # No controller exists, so create one
        need_reset = True
    else:
        rate_controller = conn.audio_rate_controller

        # The background send task has stopped, so a reset is needed
        if (
            not rate_controller.pending_send_task
            or rate_controller.pending_send_task.done()
        ):
            need_reset = True
        # sentence_id changed, so a reset is needed
        elif (
            getattr(conn, "audio_flow_control", {}).get("sentence_id")
            != conn.sentence_id
        ):
            need_reset = True

    if need_reset:
        # Create or get the rate_controller
        if not hasattr(conn, "audio_rate_controller"):
            conn.audio_rate_controller = AudioRateController(
                frame_duration, send_delay=send_delay_ms
            )
        else:
            conn.audio_rate_controller.reset()

        # Initialize flow_control
        conn.audio_flow_control = {
            "packet_count": 0,
            "sequence": 0,
            "sentence_id": conn.sentence_id,
        }

        # Start the background send loop
        _start_background_sender(
            conn, conn.audio_rate_controller, conn.audio_flow_control
        )

    return conn.audio_rate_controller, conn.audio_flow_control


def _start_background_sender(conn: "ConnectionHandler", rate_controller, flow_control):
    """
    Start the background send loop task

    Args:
        conn: connection object
        rate_controller: rate controller
        flow_control: flow control state
    """

    async def send_callback(packet):
        # Check whether to abort
        if conn.client_abort or flow_control["sentence_id"] != conn.sentence_id:
            raise asyncio.CancelledError("The client has aborted")

        conn.last_activity_time = time.time() * 1000
        await _do_send_audio(conn, packet, flow_control)

    # Start the background loop with start_sending
    rate_controller.start_sending(send_callback)


async def _send_audio_with_rate_control(
    conn: "ConnectionHandler", audio_list, rate_controller, flow_control, send_delay_ms
):
    """
    Send audio packets with rate_controller

    Args:
        conn: connection object
        audio_list: list of audio packets
        rate_controller: rate controller
        flow_control: flow control state
        send_delay_ms: custom send interval (milliseconds).
    """
    for packet in audio_list:
        if conn.client_abort or flow_control["sentence_id"] != conn.sentence_id:
            return

        conn.last_activity_time = time.time() * 1000

        if send_delay_ms > 0:
            # Custom pacing: queue all packets and send them by send_delay (no
            # pre-buffer)
            rate_controller.add_audio(packet)
        else:
            # Default pacing (60 ms per packet): the first N packets are sent directly
            # as a pre-buffer. The rest are queued and sent by the background task every
            # interval_ms
            if flow_control["packet_count"] < PRE_BUFFER_COUNT:
                await _do_send_audio(conn, packet, flow_control)
            else:
                rate_controller.add_audio(packet)


async def _do_send_audio(conn: "ConnectionHandler", opus_packet, flow_control):
    """
    Send the audio
    """
    if conn.client_abort or flow_control["sentence_id"] != conn.sentence_id:
        return
    packet_index = flow_control.get("packet_count", 0)
    sequence = flow_control.get("sequence", 0)

    if conn.conn_from_mqtt_gateway:
        # Compute the timestamp (from the playback position)
        start_time = time.time()
        timestamp = int(start_time * 1000) % (2**32)
        await _send_to_mqtt_gateway(conn, opus_packet, timestamp, sequence)
    else:
        # Send the Opus packet directly
        await conn.websocket.send(opus_packet)

    if packet_index == 0 and getattr(conn, "reminders", None):
        conn.reminders.playback_started(flow_control["sentence_id"])

    # Update the flow control state
    flow_control["packet_count"] = packet_index + 1
    flow_control["sequence"] = sequence + 1


async def send_tts_message(conn: "ConnectionHandler", state, text=None, sentence_id=None):
    """Send a TTS state message"""
    if sentence_id is not None and (conn.client_abort or sentence_id != conn.sentence_id):
        return
    if text is None and state == "sentence_start":
        return
    message = {"type": "tts", "state": state, "session_id": conn.session_id}
    if text is not None:
        message["text"] = textUtils.check_emoji(text)

    # TTS playback finished
    if state == "stop":
        # Save the current sentence_id, used later to check whether this is still the
        # current turn
        current_sentence_id = conn.sentence_id
        # Play the notification sound
        tts_notify = conn.config.get("enable_stop_tts_notify", False)
        if tts_notify:
            stop_tts_notify_voice = conn.config.get(
                "stop_tts_notify_voice", "config/assets/tts_notify.mp3"
            )
            audios = await audio_to_conn_data(conn, stop_tts_notify_voice)
            await sendAudio(conn, audios)
        # Wait for all audio packets to be sent
        await _wait_for_audio_completion(conn)

        # Check whether this is the current turn
        if current_sentence_id != conn.sentence_id or conn.client_abort:
            return

        # Stop the audio send loop (only if the rate controller is initialized)
        if hasattr(conn, "audio_rate_controller") and conn.audio_rate_controller:
            conn.audio_rate_controller.stop_sending()
        conn.clearSpeakStatus()

    # Send the message to the client
    await conn.websocket.send(json.dumps(message))


async def send_stt_message(conn: "ConnectionHandler", text):
    """Send an STT state message"""
    if text == get_end_prompt(conn.config):
        await send_tts_message(conn, "start")
        return

    # Parse the JSON and extract what the user actually said
    display_text = text
    try:
        # Try to parse it as JSON
        if text.strip().startswith("{") and text.strip().endswith("}"):
            parsed_data = json.loads(text)
            if isinstance(parsed_data, dict) and "content" in parsed_data:
                # If it is JSON with speaker information, show only content
                display_text = parsed_data["content"]
                # Save the speaker information on the conn object
                if "speaker" in parsed_data:
                    conn.current_speaker = parsed_data["speaker"]
    except (json.JSONDecodeError, TypeError):
        # If it is not JSON, use the original text
        display_text = text
    stt_text = textUtils.get_string_no_punctuation_or_emoji(display_text)
    await conn.websocket.send(
        json.dumps({"type": "stt", "text": stt_text, "session_id": conn.session_id})
    )
    await send_tts_message(conn, "start")
    # After the start message the client is in the speaking state, so sync the server
    # state
    conn.client_is_speaking = True


async def send_display_message(conn: "ConnectionHandler", text):
    """Send a display-only message"""
    message = {
        "type": "stt",
        "text": text,
        "session_id": conn.session_id
    }
    await conn.websocket.send(json.dumps(message))
