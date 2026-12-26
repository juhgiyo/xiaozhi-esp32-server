import time
import json
import uuid
import random
import asyncio
from typing import TYPE_CHECKING
from config.logger import setup_logging

if TYPE_CHECKING:
    from core.connection import ConnectionHandler
from core.utils.dialogue import Message
from core.providers.tts.dto.dto import SentenceType
from core.utils.wakeup_word import WakeupWordsConfig
from core.handle.sendAudioHandle import sendAudioMessage, send_tts_message
from core.handle.reportHandle import pcm_to_wav
from core.providers.tools.device_mcp import (
    MCPClient,
    send_mcp_initialize_message,
    send_mcp_tools_list_request,
)
from core.utils.util import (
    audio_file_to_wav_bytes,
    audio_to_conn_data,
    audio_to_data,
    opus_datas_to_wav_bytes,
    matches_phrase,
)

TAG = __name__
_wakeup_logger = setup_logging()

WAKEUP_CONFIG = {
    "refresh_time": 10,
    "responses": [
        "I'm right here, go ahead.",
        "I'm here, just tell me what you need.",
        "Coming! What can I do for you?",
        "Go ahead, I'm listening.",
        "I'm ready when you are.",
        "Tell me what you'd like me to do.",
        "I'm all ears, go ahead.",
        "How can I help you?",
        "I'm here, waiting for your instructions.",
    ],
}

# Create the global wake word configuration manager
wakeup_words_config = WakeupWordsConfig()

# Lock that prevents concurrent calls to wakeupWordsResponse
_wakeup_response_lock = asyncio.Lock()


async def handleHelloMessage(conn: "ConnectionHandler", msg_json):
    """Handle hello messages"""
    audio_params = msg_json.get("audio_params")
    if audio_params:
        # Only pcm (raw stream from the web) changes how frames are output. The sample
        # rate always comes from the configuration
        if str(audio_params.get("format") or "").strip().lower() == "pcm":
            conn.audio_format = "pcm"
            # Echo the negotiated result
            conn.welcome_msg = {
                **conn.welcome_msg,
                "audio_params": {
                    **conn.welcome_msg.get("audio_params", {}),
                    "format": "pcm",
                },
            }
            # Skipped while conn is not bound. open creates it in the negotiated format
            if conn.tts is not None and conn.tts.conn is not None:
                conn.tts.ensure_encoder()
    features = msg_json.get("features")
    if features:
        conn.logger.bind(tag=TAG).debug(f"Client features: {features}")
        conn.features = features
        if features.get("mcp"):
            conn.logger.bind(tag=TAG).debug("Client supports MCP")
            conn.mcp_client = MCPClient()
        if features.get("aec"):
            conn.logger.bind(tag=TAG).debug("Client enabled server-side AEC")
            conn.client_aec = True

    await conn.websocket.send(json.dumps(conn.welcome_msg))

    # The device waits for the server hello before processing MCP messages.
    if features and features.get("mcp"):
        asyncio.create_task(send_mcp_initialize_message(conn))
        # Send tools/list ahead concurrently, so it arrives before the audio stream
        asyncio.create_task(send_mcp_tools_list_request(conn))


async def checkWakeupWords(conn: "ConnectionHandler", text):
    enable_wakeup_words_response_cache = conn.config[
        "enable_wakeup_words_response_cache"
    ]

    # Wait for TTS to initialize, at most 3 seconds
    start_time = time.time()
    while time.time() - start_time < 3:
        if conn.tts:
            break
        await asyncio.sleep(0.1)
    else:
        return False

    if not enable_wakeup_words_response_cache:
        return False

    if not matches_phrase(text, conn.config.get("wakeup_words")):
        return False

    conn.just_woken_up = True
    await send_tts_message(conn, "start")

    # Get the current voice
    voice = getattr(conn.tts, "voice", "default")
    if not voice:
        voice = "default"

    # Get the wake word reply configuration
    response = wakeup_words_config.get_wakeup_response(voice)
    if not response or not response.get("file_path"):
        response = {
            "voice": "default",
            "file_path": "config/assets/wakeup_words_short.wav",
            "time": 0,
            "text": "I'm here!",
        }

    # Get frames in the connection's format: pcm outputs a raw stream at
    # conn.sample_rate, opus outputs Opus frames
    audio_packets = await audio_to_conn_data(conn, response.get("file_path"))
    # Play the wake word reply
    conn.client_abort = False

    # Treat the wake word reply as a new session with a new sentence_id, so the rate
    # controller is reset
    conn.sentence_id = str(uuid.uuid4().hex)

    # Add it to the conversation
    conn.dialogue.put(Message(role="assistant", content=response.get("text")))
    conn.logger.bind(tag=TAG).info(f"Playing the wake word reply: {response.get('text')}")

    await sendAudioMessage(conn, SentenceType.FIRST, audio_packets, response.get("text"))
    asyncio.create_task(_finish_wakeup_reply(conn))

    # Check whether the wake word reply needs updating
    if time.time() - response.get("time", 0) > WAKEUP_CONFIG["refresh_time"]:
        if not _wakeup_response_lock.locked():
            asyncio.create_task(wakeupWordsResponse(conn))
    return True


async def _finish_wakeup_reply(conn: "ConnectionHandler"):
    """Send stop after the audio is sent, without blocking the receive loop"""
    try:
        await sendAudioMessage(conn, SentenceType.LAST, [], None)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        conn.logger.bind(tag=TAG).error(f"Failed to finish the wake word reply: {e}")


async def wakeupWordsResponse(conn: "ConnectionHandler"):
    if not conn.tts:
        return

    try:
        # Try to get the lock, and return if it is not available
        if not await _wakeup_response_lock.acquire():
            return

        # Pick a random reply from the predefined list
        result = random.choice(WAKEUP_CONFIG["responses"])
        if not result or len(result) == 0:
            return

        # Generate the TTS audio
        tts_result = await asyncio.to_thread(conn.tts.to_tts, result)
        if not tts_result:
            return

        # Get the current voice
        voice = getattr(conn.tts, "voice", "default")

        # Convert the file directly to WAV at the target sample rate, without going
        # through Opus
        if isinstance(tts_result, str):
            wav_bytes = await asyncio.to_thread(
                audio_file_to_wav_bytes, tts_result, conn.sample_rate
            )
        elif getattr(conn, "audio_format", "opus") == "pcm":
            # to_tts returns raw PCM frames for PCM clients
            wav_bytes = pcm_to_wav(conn, tts_result, conn.sample_rate)
        else:
            wav_bytes = opus_datas_to_wav_bytes(
                tts_result, sample_rate=conn.sample_rate
            )
        file_path = wakeup_words_config.generate_file_path(voice)
        with open(file_path, "wb") as f:
            f.write(wav_bytes)
        # Update the configuration
        wakeup_words_config.update_wakeup_response(voice, file_path, result)
        # Pre-encode the new file so the next wake-up hits the cache
        await audio_to_conn_data(conn, file_path)
    finally:
        # Make sure the lock is released in every case
        if _wakeup_response_lock.locked():
            _wakeup_response_lock.release()


async def preheat_wakeup_audio_cache():
    """Preload the 16k Opus cache of the wake word audio at startup (the PCM sample rate
    is unknown, so it is decoded on first use)"""
    # TTS is not initialized yet, so preload the common voices
    preheat_voices = ["default", "female-shaonv", "male-qn-jingying"]
    fallback_path = "config/assets/wakeup_words_short.wav"
    for voice in preheat_voices:
        file_path = fallback_path
        try:
            response = wakeup_words_config.get_wakeup_response(voice)
            if response and response.get("file_path"):
                file_path = response["file_path"]
            await audio_to_data(file_path, use_cache=True)
        except Exception as e:
            _wakeup_logger.bind(tag=TAG).warning(
                f"Failed to preload voice={voice}: {e}"
            )
