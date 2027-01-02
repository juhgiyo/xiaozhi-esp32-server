import time
import json
import asyncio
import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils.util import audio_to_conn_data, get_end_prompt
from core.handle.abortHandle import handleAbortMessage
from core.handle.intentHandler import handle_user_intent
from core.utils.output_counter import check_device_output_limit
from core.handle.sendAudioHandle import send_stt_message, SentenceType

TAG = __name__


async def handleAudioMessage(conn: "ConnectionHandler", pcm_frame):
    # Whether someone is speaking in this segment
    have_voice = conn.vad.is_vad(conn, pcm_frame)
    # If the device has just been woken up, ignore VAD for a moment
    if hasattr(conn, "just_woken_up") and conn.just_woken_up:
        have_voice = False
        # Resume VAD after a short delay
        if not hasattr(conn, "vad_resume_task") or conn.vad_resume_task.done():
            conn.vad_resume_task = asyncio.create_task(resume_vad_detection(conn))
        return
    # Server-side AEC needs to trigger interruptions in real time
    if conn.client_aec and have_voice:
        if conn.client_is_speaking and conn.client_listen_mode != "manual":
            # Triggered by the server from the current VAD, so device messages cannot be
            # late and the staleness check is skipped
            await handleAbortMessage(conn, from_device=False)
    # Detect that the device has been idle for a long time, used to say goodbye
    await no_voice_close_connect(conn, have_voice)
    # Receive audio
    await conn.asr.receive_audio(conn, pcm_frame, have_voice)


async def resume_vad_detection(conn: "ConnectionHandler"):
    # Resume VAD after 2 seconds
    await asyncio.sleep(2)
    conn.just_woken_up = False


async def startToChat(conn: "ConnectionHandler", text, speaker=None):
    """speaker: snapshot of this turn's voiceprint identity, passed along the call
    chain."""
    # Check whether the input is JSON (with speaker information)
    speaker_name = None
    actual_text = text

    try:
        # Try to parse the input as JSON
        if text.strip().startswith("{") and text.strip().endswith("}"):
            data = json.loads(text)
            if "speaker" in data and "content" in data:
                speaker_name = data["speaker"]
                actual_content = data["content"]
                conn.logger.bind(tag=TAG).info(f"Parsed speaker information: {speaker_name}")

                # Keep the {"speaker":...} JSON only the first time this speaker
                # appears, so the model can address them by name once naturally. Later
                # turns use plain text, so repeated names do not make the model keep
                # using the name
                if speaker_name not in conn.introduced_speakers:
                    conn.introduced_speakers.add(speaker_name)
                    actual_text = text
                else:
                    actual_text = actual_content
            elif "content" in data:
                # FunASR and others return {"content","language","emotion"}: pass only
                # the recognized text to the LLM, or the whole JSON ends up in the
                # conversation history
                actual_text = data["content"]
    except (json.JSONDecodeError, KeyError):
        # If parsing fails, continue with the original text
        pass

    # The speaker name is for prompt injection. The voiceprint identity travels in the
    # speaker snapshot, not on the connection
    conn.current_speaker = speaker_name

    if conn.need_bind:
        await check_bind_device(conn)
        return

    reminders = getattr(conn, "reminders", None)
    if reminders and actual_text != get_end_prompt(conn.config):
        reminders.user_spoke()

    # If today's output exceeds the character limit
    if conn.max_output_size > 0:
        if check_device_output_limit(
            conn.headers.get("device-id"), conn.max_output_size
        ):
            await max_out_size(conn)
            return

    # In manual mode, do not interrupt what is playing
    if conn.client_is_speaking and conn.client_listen_mode != "manual":
        # Barge-in before a turn: sentence_id has not changed yet, so the staleness
        # check would mistake it for the previous turn and ignore it
        await handleAbortMessage(conn, from_device=False)

    # Analyze the intent first, using the actual text
    intent_handled = await handle_user_intent(conn, actual_text, speaker=speaker)

    if intent_handled:
        # If the intent has been handled, do not chat
        return

    # The intent was not handled, so continue the normal chat flow with the actual text
    await send_stt_message(conn, actual_text)

    # Prepare a new session
    # Decide the turn before submitting, so thread pool scheduling cannot let an old
    # request override the new turn.
    sentence_id = uuid.uuid4().hex
    conn.sentence_id = sentence_id
    conn.client_abort = False
    conn.executor.submit(
        conn.chat, actual_text, depth=0, speaker=speaker,
        current_sentence_id=sentence_id,
    )


async def no_voice_close_connect(conn: "ConnectionHandler", have_voice):
    if have_voice:
        conn.last_activity_time = time.time() * 1000
        return
    reminders = getattr(conn, "reminders", None)
    if reminders and not conn.close_after_chat and reminders.should_end_quietly():
        conn.logger.bind(tag=TAG).info("Nobody answers, ending the conversation quietly")
        await conn.close()
        return
    # Check for a timeout only if the timestamp has been initialized
    if conn.last_activity_time > 0.0:
        no_voice_time = time.time() * 1000 - conn.last_activity_time
        close_connection_no_voice_time = int(
            conn.config.get("close_connection_no_voice_time", 120)
        )
        if (
            not conn.close_after_chat
            and no_voice_time > 1000 * close_connection_no_voice_time
        ):
            conn.close_after_chat = True
            conn.client_abort = False
            end_prompt = conn.config.get("end_prompt", {})
            if end_prompt and end_prompt.get("enable", True) is False:
                conn.logger.bind(tag=TAG).info("Ending the conversation, no closing message needed")
                await conn.close()
                return
            await startToChat(conn, get_end_prompt(conn.config))


async def max_out_size(conn: "ConnectionHandler"):
    # Play the message saying the output limit is exceeded
    conn.client_abort = False
    text = "Sorry, I have something to take care of right now. Let's talk again at this time tomorrow. It's a promise! See you tomorrow, bye!"
    await send_stt_message(conn, text)
    file_path = "config/assets/max_output_size.wav"
    audio_packets = await audio_to_conn_data(conn, file_path)
    conn.tts.tts_audio_queue.put((SentenceType.LAST, audio_packets, text))
    conn.close_after_chat = True


async def check_bind_device(conn: "ConnectionHandler"):
    if conn.bind_code:
        # Make sure bind_code has 6 digits
        if len(conn.bind_code) != 6:
            conn.logger.bind(tag=TAG).error(f"Invalid binding code format: {conn.bind_code}")
            text = "The binding code format is wrong. Please check the configuration."
            await send_stt_message(conn, text)
            return

        text = f"Please log in to the console and enter {conn.bind_code} to bind the device."
        await send_stt_message(conn, text)

        # Play the notification sound
        music_path = "config/assets/bind_code.wav"
        audio_packets = await audio_to_conn_data(conn, music_path)
        conn.tts.tts_audio_queue.put((SentenceType.FIRST, audio_packets, text))

        # Play the digits one by one
        for i in range(6):  # Make sure only 6 digits are played
            try:
                digit = conn.bind_code[i]
                num_path = f"config/assets/bind_code/{digit}.wav"
                num_packets = await audio_to_conn_data(conn, num_path)
                conn.tts.tts_audio_queue.put((SentenceType.MIDDLE, num_packets, None))
            except Exception as e:
                conn.logger.bind(tag=TAG).error(f"Failed to play the digit audio: {e}")
                continue
        conn.tts.tts_audio_queue.put((SentenceType.LAST, [], None))
    else:
        # Play the "not bound" message
        conn.client_abort = False
        text = f"No version information was found for this device. Set the correct OTA address, then rebuild the firmware."
        await send_stt_message(conn, text)
        music_path = "config/assets/bind_not_found.wav"
        audio_packets = await audio_to_conn_data(conn, music_path)
        conn.tts.tts_audio_queue.put((SentenceType.LAST, audio_packets, text))
