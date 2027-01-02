import os
import sys
import copy
import json
import re
import uuid
import time
import queue
import asyncio
import concurrent.futures
import threading
import traceback
import subprocess
import websockets
import opuslib_next
import numpy as np

from core.utils.current_time import get_valid_timezone
from core.utils.util import (
    extract_json_from_string,
    check_vad_update,
    check_asr_update,
    filter_sensitive_info,
    get_location_setting,
    uses_openai_search,
    SYSTEM_NOTICE,
    is_auto_language,
)
from typing import Dict, Any
from collections import deque
from core.utils.modules_initialize import (
    initialize_modules,
    initialize_tts,
    initialize_asr,
)
from core.handle.reportHandle import report, enqueue_tool_report
from core.utils.report_queue import ReportQueue
from core.providers.tts.default import DefaultTTS
from concurrent.futures import ThreadPoolExecutor
from core.utils.dialogue import Message, Dialogue
from core.providers.asr.dto.dto import InterfaceType
from core.handle.textHandle import handleTextMessage
from core.handle.sendAudioHandle import send_tts_message
from core.handle.reminderHandle import Reminders
from core.providers.tools.unified_tool_handler import UnifiedToolHandler
from plugins_func.loadplugins import auto_import_modules
from plugins_func.register import Action, ActionResponse, all_function_registry, module_func_map
from core.auth import AuthenticationError
from config.config_loader import get_private_config_from_api
from core.providers.tts.dto.dto import ContentType, TTSMessageDTO, SentenceType
from config.logger import setup_logging, build_module_string, create_connection_logger
from config.manage_api_client import DeviceNotFoundException, DeviceBindException, generate_and_save_chat_title
from core.utils.prompt_manager import PromptManager
from core.utils.voiceprint_provider import VoiceprintProvider, UNKNOWN_SPEAKER_NAME
from core.utils.util import get_system_error_response
from core.utils import recent_dialogues, textUtils


TAG = __name__

# While not ready, buffer at most about 15 seconds of audio (16k/16bit mono), and drop
# the oldest frames beyond that
PENDING_AUDIO_MAX_BYTES = 15 * 32000

# Message sent to the device when ASR could not be loaded
ASR_UNAVAILABLE_NOTICE = "Speech recognition is not available right now. Check the server logs."

auto_import_modules("plugins_func.functions")


class TTSException(RuntimeError):
    pass

# Definition of the virtual direct_answer tool
# Not a real tool but a routing mechanism: it turns the yes/no question "call a tool or
# not" into the multiple choice "call which one", so small models do not trigger real
# tools by mistake
DIRECT_ANSWER_TOOL = {
    "type": "function",
    "function": {
        "name": "direct_answer",
        "description": "When the user's request does not match any other tool, use this option to reply directly. Put the reply in the response parameter.",
        "parameters": {
            "type": "object",
            "properties": {
                "response": {
                    "type": "string",
                    "description": "Your complete reply to the user",
                },
            },
            "required": ["response"],
        },
    },
}


class ConnectionHandler:
    def __init__(
            self,
            config: Dict[str, Any],
            _vad,
            _asr,
            _llm,
            _memory,
            _intent,
            server=None,
    ):
        self.common_config = config
        self.config = copy.deepcopy(config)
        self.session_id = str(uuid.uuid4())
        self.logger = setup_logging()
        self.server = server  # Keep a reference to the server instance

        self.need_bind = False  # Whether the device needs to be bound
        self.bind_completed_event = asyncio.Event()
        self.bind_code = None  # Verification code for binding the device
        self.last_bind_prompt_time = 0  # Timestamp of the last binding prompt (seconds)
        self.bind_prompt_interval = 60  # Interval between binding prompts (seconds)

        self.read_config_from_api = self.config.get("read_config_from_api", False)

        self.websocket: websockets.ServerConnection | None = None
        self.headers = None
        self.device_id = None
        self.client_ip = None
        self.prompt = None
        self.welcome_msg = None
        self.max_output_size = 0
        self.chat_history_conf = 0
        self.audio_format = "opus"
        self.sample_rate = 24000  # Downlink sample rate, taken from the configuration once connected

        # Client state
        self.client_abort = False
        self.client_is_speaking = False
        self.client_listen_mode = "auto"
        self.client_aec = False  # Whether server-side AEC is enabled

        # Thread tasks
        self.loop = None  # Get the running event loop in handle_connection
        self.stop_event = threading.Event()
        self.executor = ThreadPoolExecutor(max_workers=5)

        # Add the reporting thread pool
        self.report_queue = ReportQueue()
        self.report_thread = None
        # ASR and TTS reporting can be adjusted here later. Both are on by default
        self.report_asr_enable = self.read_config_from_api
        self.report_tts_enable = self.read_config_from_api

        # Component dependencies
        self.vad = None
        self.asr = None
        self.tts = None
        self._asr = _asr
        self._vad = _vad
        self.llm = _llm
        self.memory = _memory
        self.intent = _intent

        # Manage voiceprint recognition separately for each connection
        self.voiceprint_provider = None

        # VAD variables
        self.client_audio_buffer = bytearray()
        self._pcm_odd_logged = False  # Log an odd length only once
        self.client_have_voice = False
        self.client_voice_window = deque(maxlen=5)
        self.first_activity_time = 0.0  # Time of the first activity (milliseconds)
        self.last_activity_time = 0.0  # Shared activity timestamp (milliseconds)
        self.vad_last_voice_time = 0.0  # Time the user last spoke (milliseconds)
        self.client_voice_stop = False
        self.last_is_voice = False

        # ASR variables
        # A shared local ASR may be used in real deployments, so variables must not be
        # exposed to it
        # ASR variables therefore have to be defined here, private to the connection
        self.asr_audio = []  # List of PCM frames, shared by VAD and ASR
        self.asr_audio_queue = queue.Queue()
        self._asr_ready = False  # Buffers audio frames while not ready
        self._asr_load_failed = False  # Initialization has failed (as opposed to still loading)
        self._pending_audio_bytes = 0  # Number of audio bytes buffered while not ready
        self._pending_audio_lock = threading.Lock()
        self._pending_voice_stop = False  # Stop received while not ready. Recognition is made up once ready
        self.current_speaker = None  # Display name of the current speaker
        self.introduced_speakers = set()  # Speakers already introduced, so the name appears only in their first turn
        self.system_introduced_speakers = set()  # Speakers whose identity is already in the system prompt, so it appears only in the first turn

        # LLM variables
        self.dialogue = Dialogue(get_location_setting(self.config, "timezone"))

        # TTS variables
        self.sentence_id = None
        # Handle TTS responses that return no text
        self.tts_MessageText = ""

        # IoT variables
        self.iot_descriptors = {}
        self.func_handler = None

        self.cmd_exit = self.config["exit_commands"]

        # Whether to close the connection after the chat ends
        self.close_after_chat = False
        self.load_function_plugin = False
        self.intent_type = "nointent"

        self.timeout_seconds = (
                int(self.config.get("close_connection_no_voice_time", 120)) + 60
        )  # Add 60 seconds to the first timeout for a second forced close
        self.timeout_task = None

        # {"mcp":true} means MCP is enabled
        self.features = None

        # Marks whether the connection comes from MQTT
        self.conn_from_mqtt_gateway = False

        # Initialize the prompt manager
        self.prompt_manager = PromptManager(self.config, self.logger)

        # Initialize the call state
        self.calling = False
        # Marks whether this is answering an incoming call
        self.incoming_call = None

        # Chores, events, and alarms of this device
        self.reminders = Reminders(self)

    async def handle_connection(self, ws: websockets.ServerConnection):
        try:
            # Get the running event loop (must be in an async context)
            self.loop = asyncio.get_running_loop()

            # Get and verify the headers
            self.headers = dict(ws.request.headers)
            real_ip = self.headers.get("x-real-ip") or self.headers.get(
                "x-forwarded-for"
            )
            if real_ip:
                self.client_ip = real_ip.split(",")[0].strip()
            else:
                self.client_ip = ws.remote_address[0]
            self.logger.bind(tag=TAG).info(
                f"{self.client_ip} conn - Headers: {self.headers}"
            )

            self.device_id = self.headers.get("device-id", None)

            # Authenticated, continue
            self.websocket = ws

            # Continue the previous conversation if the device was cut off
            carried_over = recent_dialogues.start(
                self, float(self.config.get("continue_conversation_time", 300))
            )
            for message in carried_over:
                self.dialogue.put(message)
            if carried_over:
                self.logger.bind(tag=TAG).info(
                    f"Continuing the previous conversation with {len(carried_over)} messages"
                )

            # Check whether the connection comes from MQTT
            request_path = ws.request.path
            self.conn_from_mqtt_gateway = request_path.endswith("?from=mqtt_gateway")
            if self.conn_from_mqtt_gateway:
                self.logger.bind(tag=TAG).info("Connection from: MQTT gateway")

            # Initialize the activity timestamp
            self.first_activity_time = time.time() * 1000
            self.last_activity_time = time.time() * 1000

            # Start the timeout check task
            self.timeout_task = asyncio.create_task(self._check_timeout())

            # Start the AEC cache cleanup task
            self._aec_cache_cleanup_task = asyncio.create_task(self._check_aec_cache_expiry())

            # config is already a deep copy for this connection. The shallow copy only
            # isolates top-level keys
            self.welcome_msg = {**self.config["xiaozhi"], "session_id": self.session_id}

            # Read the sample rate from the configuration
            self.sample_rate = self.welcome_msg["audio_params"]["sample_rate"]
            self.logger.bind(tag=TAG).info(f"Output audio sample rate set to: {self.sample_rate}")

            # Initialize the configuration and components in the background (does not
            # block the main loop at all)
            asyncio.create_task(self._background_initialize())

            try:
                async for message in self.websocket:
                    await self._route_message(message)
            except websockets.exceptions.ConnectionClosed:
                self.logger.bind(tag=TAG).info("Client disconnected")

        except AuthenticationError as e:
            self.logger.bind(tag=TAG).error(f"Authentication failed: {str(e)}")
            return
        except Exception as e:
            stack_trace = traceback.format_exc()
            self.logger.bind(tag=TAG).error(f"Connection error: {str(e)}-{stack_trace}")
            return
        finally:
            try:
                await self._save_and_close(ws)
            except Exception as final_error:
                self.logger.bind(tag=TAG).error(f"Error during final cleanup: {final_error}")
                # Close the connection even if saving the memory fails
                try:
                    await self.close(ws)
                except Exception as close_error:
                    self.logger.bind(tag=TAG).error(
                        f"Error while forcing the connection to close: {close_error}"
                    )

    async def _save_and_close(self, ws):
        """Save the memory and close the connection"""
        recent_dialogues.finish(self)
        try:
            # Daemon thread 1: generates the title independently (does not rely on the
            # memory model)
            # Runs only if the server reports chat_history. Otherwise the server cannot
            # look up the agent/chat_history by session_id and raises an "agent not
            # found" error
            if self.session_id and self.chat_history_conf != 0:
                def generate_title_task():
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(
                            generate_and_save_chat_title(self.session_id)
                        )
                    except Exception as e:
                        self.logger.bind(tag=TAG).error(f"Failed to generate the title: {e}")
                    finally:
                        try:
                            loop.close()
                        except Exception:
                            pass

                threading.Thread(target=generate_title_task, daemon=True).start()

            # Daemon thread 2: saves the memory as before (memory only, no title)
            if self.memory:
                # Save the memory asynchronously with a thread pool
                def save_memory_task():
                    try:
                        # Create a new event loop (avoids conflicts with the main loop)
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(
                            self.memory.save_memory(
                                # The previous connection saved its own messages
                                [
                                    m
                                    for m in self.dialogue.dialogue
                                    if not m.is_carried_over
                                ],
                                self.session_id,
                            )
                        )
                    except Exception as e:
                        self.logger.bind(tag=TAG).error(f"Failed to save the memory: {e}")
                    finally:
                        try:
                            loop.close()
                        except Exception:
                            pass

                # Start a thread to save the memory, without waiting for it
                threading.Thread(target=save_memory_task, daemon=True).start()
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Failed to save the memory: {e}")
        finally:
            # Close the connection immediately, without waiting for the memory to be
            # saved
            try:
                await self.close(ws)
            except Exception as close_error:
                self.logger.bind(tag=TAG).error(
                    f"Failed to close the connection after saving the memory: {close_error}"
                )

    async def _discard_message_with_bind_prompt(self):
        """Drop the message and check whether to play the binding prompt"""
        current_time = time.time()
        # Check whether to play the binding prompt
        if current_time - self.last_bind_prompt_time >= self.bind_prompt_interval:
            self.last_bind_prompt_time = current_time
            # Reuse the existing binding prompt logic
            from core.handle.receiveAudioHandle import check_bind_device

            asyncio.create_task(check_bind_device(self))

    async def _route_message(self, message):
        """Message routing"""
        # hello is allowed through before the binding check, and so is reminder, which
        # waits for the components itself. A dropped reminder would leave the
        # connection open in silence
        if not self.bind_completed_event.is_set() or self.need_bind:
            if isinstance(message, str) and message.lstrip().startswith("{"):
                try:
                    parsed = json.loads(message)
                except json.JSONDecodeError:
                    parsed = None
                if isinstance(parsed, dict) and parsed.get("type") in (
                    "hello",
                    "reminder",
                ):
                    await handleTextMessage(self, message)
                    return

        # Check whether the real binding state is known
        if not self.bind_completed_event.is_set():
            # Not known yet, so wait until it is known or times out
            try:
                await asyncio.wait_for(self.bind_completed_event.wait(), timeout=1)
            except asyncio.TimeoutError:
                # Still not known after the timeout, so drop the message
                await self._discard_message_with_bind_prompt()
                return

        # The real state is known. Check whether binding is needed
        if self.need_bind:
            # Binding is needed, so drop the message
            await self._discard_message_with_bind_prompt()
            return

        # No binding is needed, so continue handling the message

        if isinstance(message, str):
            await handleTextMessage(self, message)
        elif isinstance(message, bytes):
            # Handle audio packets from the MQTT gateway
            if self.conn_from_mqtt_gateway and len(message) >= 16:
                handled = await self._process_mqtt_audio_message(message)
                if handled:
                    return

            # Raw PCM uplink from the web (16k s16le), skip Opus decoding
            if self.audio_format == "pcm":
                self._enqueue_pcm_uplink(message)
                return

            # Decode to PCM on entry, so VAD and ASR do not decode twice
            pcm_frame = self._decode_opus_packet(message)
            if pcm_frame:
                self._enqueue_audio_frame(pcm_frame)

    def _enqueue_pcm_uplink(self, pcm_frame: bytes):
        """Validate PCM uplink: trim an odd trailing byte (logged once) and drop
        oversized frames"""
        if not pcm_frame:
            return
        if len(pcm_frame) > 32000:  # About 1 s (16k s16le). Anything longer is treated as an abnormal stream
            self.logger.bind(tag=TAG).warning(
                f"PCM uplink frame too large, dropped: {len(pcm_frame)}B"
            )
            return
        if len(pcm_frame) % 2:
            if not self._pcm_odd_logged:
                self._pcm_odd_logged = True
                self.logger.bind(tag=TAG).debug("PCM uplink has an odd length, trimmed the last byte")
            pcm_frame = pcm_frame[:-1]
            if not pcm_frame:
                return
        self._enqueue_audio_frame(pcm_frame)

    def _enqueue_audio_frame(self, pcm_frame: bytes):
        """Buffers while not ready, keeping only the latest 15 seconds or so. Once
        ready, passes frames straight to the consumer thread."""
        if self._asr_ready:
            self.asr_audio_queue.put(pcm_frame)
            return
        with self._pending_audio_lock:
            while self._pending_audio_bytes + len(pcm_frame) > PENDING_AUDIO_MAX_BYTES:
                try:
                    dropped = self.asr_audio_queue.get_nowait()
                except queue.Empty:
                    break
                self._pending_audio_bytes = max(
                    0, self._pending_audio_bytes - len(dropped)
                )
            self.asr_audio_queue.put(pcm_frame)
            self._pending_audio_bytes += len(pcm_frame)

    def _mark_asr_ready(self):
        """Stop buffering and hand the stored frames to the consumer thread."""
        with self._pending_audio_lock:
            self._asr_ready = True
            self._pending_audio_bytes = 0

    def discard_queued_audio(self):
        """Drop audio frames not yet consumed and any pending stop."""
        with self._pending_audio_lock:
            while True:
                try:
                    self.asr_audio_queue.get_nowait()
                except queue.Empty:
                    break
            self._pending_audio_bytes = 0
        self._pending_voice_stop = False

    def mark_pending_voice_stop(self):
        """Remember a stop received before ASR is ready, and run recognition once after
        it is ready and the buffer is drained."""
        if self._pending_voice_stop:
            return
        self._pending_voice_stop = True
        self.logger.bind(tag=TAG).warning("ASR is not ready, stored this voice stop event")

    def flush_pending_voice_stop(self):
        """Run one stop after the buffer is drained."""
        if not self._pending_voice_stop or self.asr is None:
            return
        if not self.asr_audio_queue.empty():
            return
        self._pending_voice_stop = False

        if self.asr.interface_type == InterfaceType.STREAM:
            asyncio.run_coroutine_threadsafe(self.asr._send_stop_request(), self.loop)
            return

        audio = self.asr_audio.copy()
        self.reset_audio_states()
        if audio:
            asyncio.run_coroutine_threadsafe(
                self.asr.handle_voice_stop(self, audio), self.loop
            )

    async def _process_mqtt_audio_message(self, message):
        """
        Handle audio messages from the MQTT gateway: parse the 16-byte header, extract
        the audio, and apply AEC before queueing

        Args:
            message: audio message with the header

        Returns:
            bool: whether the message was handled
        """
        try:
            # Parse the timestamp
            timestamp = int.from_bytes(message[8:12], "big")

            audio_data = message[16:]
            if self.audio_format == "pcm":
                # Raw PCM uplink: validated and queued after AEC
                if len(audio_data) % 2:
                    audio_data = audio_data[:-1]
                if timestamp > 0 and self.client_aec:
                    audio_data = self._apply_aec(timestamp, audio_data)
                self._enqueue_pcm_uplink(audio_data)
                return True
            pcm_frame = self._decode_opus_packet(audio_data)
            if not pcm_frame:
                return True

            # AEC: if timestamp > 0 and AEC is enabled
            if timestamp > 0 and self.client_aec:
                pcm_frame = self._apply_aec(timestamp, pcm_frame)

            self._enqueue_audio_frame(pcm_frame)
            return True
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Failed to parse the WebSocket audio packet: {e}")

        # Handling failed. Return False so processing continues
        return False

    def _apply_aec(self, timestamp: int, pcm_frame: bytes) -> bytes:
        """Apply AEC - combined algorithm: cross-correlation delay estimation + Wiener
        filter + spectral subtraction"""
        try:
            if not pcm_frame or len(pcm_frame) == 0:
                return pcm_frame

            if not hasattr(self, "aec_audio_cache") or not self.aec_audio_cache:
                return pcm_frame

            mic_audio = np.frombuffer(pcm_frame, dtype=np.int16).astype(np.float32)
            mic_rms = np.sqrt(np.mean(mic_audio ** 2))

            if mic_rms < 100:
                return pcm_frame

            sorted_timestamps = sorted(self.aec_audio_cache.keys())
            if len(sorted_timestamps) < 2:
                return pcm_frame

            # ========== Match the reference frame (log power spectrum) ==========
            n = len(mic_audio)

            # Start from the closest timestamp
            closest_idx = min(range(len(sorted_timestamps)), key=lambda i: abs(sorted_timestamps[i] - timestamp))

            # Precompute the log power spectrum of mic_audio (shared in the loop to
            # avoid repeating the FFT)
            mic_window = np.hanning(n)
            mic_fft = np.fft.rfft(mic_audio * mic_window)
            mic_psd = np.abs(mic_fft) ** 2
            mic_log_psd = 10 * np.log10(mic_psd + 1e-8)
            mic_P_xx = np.dot(mic_log_psd, mic_log_psd)

            # Find the best frame by log power spectrum: check 2 frames on each side
            best_corr = -1
            best_ref_idx = closest_idx
            best_ref_rms = 0.0

            for offset in range(-2, 3):  # T-2, T-1, T, T+1, T+2
                test_idx = closest_idx + offset
                if test_idx < 0 or test_idx >= len(sorted_timestamps):
                    continue
                test_ts = sorted_timestamps[test_idx]
                test_ref = np.frombuffer(self.aec_audio_cache[test_ts], dtype=np.int16).astype(np.float32)
                test_ref_rms = np.sqrt(np.mean(test_ref ** 2))
                if test_ref_rms < 50:
                    continue

                # Correlation of log power spectra
                test_window = np.hanning(len(test_ref))
                test_fft = np.fft.rfft(test_ref * test_window)
                test_psd = np.abs(test_fft) ** 2
                test_log_psd = 10 * np.log10(test_psd + 1e-8)
                P_xy = np.dot(mic_log_psd, test_log_psd)
                P_yy = np.dot(test_log_psd, test_log_psd)
                corr = abs(P_xy) / (np.sqrt(mic_P_xx) * np.sqrt(P_yy) + 1e-8)

                if corr > best_corr:
                    best_corr = corr
                    best_ref_idx = test_idx
                    best_ref_rms = test_ref_rms

            best_ts = sorted_timestamps[best_ref_idx]
            best_ref = np.frombuffer(self.aec_audio_cache[best_ts], dtype=np.int16).astype(np.float32)
            ref_rms = best_ref_rms

            if ref_rms < 50:
                return pcm_frame

            # Align the reference signal (cut to the same length)
            aligned_ref = best_ref[:n]
            if len(aligned_ref) < n:
                aligned_ref = np.pad(aligned_ref, (0, n - len(aligned_ref)))

            # ========== Frequency domain AEC (spectral subtraction) ==========
            # The acoustic path distorts the phase, so time domain correlation is low
            # and the sign of P_xy varies
            # The magnitude spectrum is not affected by phase, and the log power
            # spectrum correlation stays at 0.97+
            # Formula: result_mag = max(|mic_fft| - |ref_fft| * scale * coef, 0)

            mic_mag = np.abs(mic_fft)
            mic_phase = np.angle(mic_fft)
            ref_fft = np.fft.rfft(aligned_ref * np.hanning(n))
            ref_mag = np.abs(ref_fft)

            # Compute the echo ratio scale in the frequency domain
            scale = np.sum(mic_mag * ref_mag) / (np.dot(ref_mag, ref_mag) + 1e-8)

            # Adaptive coefficient, adjusted by scale and coh
            # Large scale (strong echo) -> large coef; high coh (good match) -> large
            # coef
            raw_coef = 1.0 + scale * 3 + (best_corr - 0.97) * 30
            coef = max(0.5, min(3.0, raw_coef))

            # Spectral subtraction (over-subtraction + half-wave rectification)
            echo_mag = ref_mag * scale * coef
            result_mag = np.maximum(mic_mag - echo_mag * 1.5, mic_mag * 0.1)

            # Rebuild the signal, keeping the phase
            result_fft = result_mag * np.exp(1j * mic_phase)
            output = np.fft.irfft(result_fft, n)

            # When it is pure echo with high confidence, reduce it further so VAD does
            # not detect it
            if best_corr >= 0.97 and ref_rms > 500:
                output = output * 0.3

            # Post-processing: limiting
            output = np.clip(output, -32768, 32767)

            # Convert to bytes
            result = output.astype(np.int16).tobytes()

            return result

        except Exception as e:
            self.logger.bind(tag=TAG).warning(f"[AEC] Processing failed: {e}")
            return pcm_frame

    def _decode_opus_packet(self, opus_packet: bytes) -> bytes:
        """
        Decode an Opus packet to PCM data

        Args:
            opus_packet: Opus-encoded audio data

        Returns:
            bytes: decoded PCM data, or None on failure
        """
        try:
            if not opus_packet or len(opus_packet) == 0:
                return None

            self._init_connection_state(self)
            pcm_frame = self._connection_opus_decoder.decode(opus_packet, 960)
            return pcm_frame
        except Exception as e:
            self.logger.bind(tag=TAG).debug(f"Opus decoding failed: {e}")
            return None

    def _init_connection_state(self, conn):
        """Initialize a separate Opus decoder for the connection"""
        if not hasattr(conn, "_connection_opus_decoder"):
            conn._connection_opus_decoder = opuslib_next.Decoder(16000, 1)

    async def handle_restart(self, message):
        """Handle a server restart request"""
        try:

            self.logger.bind(tag=TAG).info("Received the server restart command, preparing to run it...")

            # Send the confirmation response
            await self.websocket.send(
                json.dumps(
                    {
                        "type": "server",
                        "status": "success",
                        "message": "Server is restarting...",
                        "content": {"action": "restart"},
                    }
                )
            )

            # Run the restart asynchronously
            def restart_server():
                """Performs the actual restart"""
                time.sleep(1)
                self.logger.bind(tag=TAG).info("Restarting the server...")
                subprocess.Popen(
                    [sys.executable, "app.py"],
                    stdin=sys.stdin,
                    stdout=sys.stdout,
                    stderr=sys.stderr,
                    start_new_session=True,
                )
                os._exit(0)

            # Restart in a thread to avoid blocking the event loop
            threading.Thread(target=restart_server, daemon=True).start()

        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Restart failed: {str(e)}")
            await self.websocket.send(
                json.dumps(
                    {
                        "type": "server",
                        "status": "error",
                        "message": f"Restart failed: {str(e)}",
                        "content": {"action": "restart"},
                    }
                )
            )

    def _initialize_components(self):
        try:
            if self.tts is None:
                self.tts = self._initialize_tts()
            # Open the speech synthesis channel
            asyncio.run_coroutine_threadsafe(
                self.tts.open_audio_channels(self), self.loop
            )
            if self.need_bind:
                self.bind_completed_event.set()
                return
            self.selected_module_str = build_module_string(
                self.config.get("selected_module", {})
            )
            self.logger = create_connection_logger(self.selected_module_str)

            """Initialize components"""
            if self.config.get("prompt") is not None:
                user_prompt = self.config["prompt"]
                # Initialize with the quick prompt
                prompt = self.prompt_manager.get_quick_prompt(user_prompt)
                self.change_system_prompt(prompt)
                self.logger.bind(tag=TAG).info(
                    f"Quick component initialization: prompt ok {prompt[:50]}..."
                )

            """Initialize local components"""
            if self.vad is None:
                self.vad = self._vad
            if self.asr is None:
                try:
                    self.asr = self._initialize_asr()
                    if self.asr is not None:
                        # Limit the wait so an event loop problem does not hang
                        # connection initialization
                        asyncio.run_coroutine_threadsafe(
                            self.asr.prepare(), self.loop
                        ).result(timeout=10)
                except Exception as e:
                    # Configuration and credential errors both count as unavailable
                    reason = str(e) or type(e).__name__
                    self.logger.bind(tag=TAG).error(f"ASR initialization error: {reason}")
                    if self.asr is not None:
                        asr, self.asr = self.asr, None
                        try:
                            asyncio.run_coroutine_threadsafe(
                                asr.close(), self.loop
                            ).result(timeout=5)
                        except Exception:
                            pass
            if self.asr is None:
                self._asr_load_failed = True
                self.logger.bind(tag=TAG).error(
                    "ASR is not ready, speech recognition is not available on this connection"
                )
                asyncio.run_coroutine_threadsafe(
                    self._notice_asr_unavailable(), self.loop
                )
            else:
                self._initialize_voiceprint()
                # Start the consumer thread before releasing the buffer
                asyncio.run_coroutine_threadsafe(
                    self.asr.open_audio_channels(self), self.loop
                )
                self._mark_asr_ready()

            """Load the memory"""
            self._initialize_memory()
            """Load intent recognition"""
            self._initialize_intent()
            """Initialize the reporting threads"""
            self._init_report_threads()
            """Update the system prompt"""
            self._init_prompt_enhancement()
            """Inject few-shot tool call examples (function_call mode only)"""
            self._inject_tool_call_fewshot()

        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Failed to create components: {e}")

    async def _notice_asr_unavailable(self):
        """Send text only, without tts start/stop: the firmware clears the screen when
        it returns to Idle."""
        try:
            await send_tts_message(self, "sentence_start", ASR_UNAVAILABLE_NOTICE)
        except Exception as e:
            self.logger.bind(tag=TAG).warning(f"Failed to send the ASR unavailable message: {e}")

    def _init_prompt_enhancement(self):

        # Update the context information
        self.prompt_manager.update_context_info(self, self.client_ip)
        enhanced_prompt = self.prompt_manager.build_enhanced_prompt(
            self.config["prompt"],
            self.device_id,
            self.client_ip,
            emoji_enabled=(self.features or {}).get("emoji", True),
        )
        if enhanced_prompt:
            self.change_system_prompt(enhanced_prompt)
            self.dialogue.auto_language = is_auto_language(self.config)
            self.logger.bind(tag=TAG).debug("System prompt enhanced and updated")

    def _inject_tool_call_fewshot(self):
        """Inject few-shot tool call examples into the conversation history.
        Structure: positive examples (tool calls) go before the dynamic system message,
        so they can hit the prefix cache;
        negative examples (direct answers) go after the dynamic system message, right
        before the real user message, so the last behavior the model sees before
        handling the user message is "do not call a tool".
        """
        if self.intent_type != "function_call":
            return
        if not hasattr(self, "func_handler") or self.func_handler is None:
            return

        tools = self.func_handler.get_functions()
        if not tools:
            return

        tool_names = {t.get("function", {}).get("name") for t in tools}

        # === few-shot examples (is_temporary) ===
        # Show direct_answer with the response parameter, which completes the reply in
        # one call

        # Example 1: direct_answer (the reply is in the response parameter, no recursion
        # needed). Left out if the model does not get this tool: an example of a missing
        # tool makes it claim that its other tools are missing too
        if not getattr(self.llm, "answers_directly", False):
            da_tc_id = "fewshot_da_001"
            self.dialogue.put(Message(role="user", content="Tell me a story", is_temporary=True))
            self.dialogue.put(Message(
                role="assistant",
                tool_calls=[{
                    "id": da_tc_id,
                    "function": {"arguments": '{"response": "Sure, what kind of story would you like? A fairy tale, an adventure, or something funny? Pick one and I\'ll start!"}', "name": "direct_answer"},
                    "type": "function", "index": 0,
                }],
                is_temporary=True,
            ))
            self.dialogue.put(Message(
                role="tool", tool_call_id=da_tc_id,
                content="Replied directly", is_temporary=True,
            ))

        # Example 2: a real tool call (handle_exit_intent)
        if "handle_exit_intent" in tool_names:
            tc_id = "fewshot_exit_001"
            self.dialogue.put(Message(role="user", content="Bye", is_temporary=True))
            self.dialogue.put(Message(
                role="assistant",
                tool_calls=[{
                    "id": tc_id,
                    "function": {"arguments": '{"say_goodbye": "Goodbye, let\'s talk again soon!"}', "name": "handle_exit_intent"},
                    "type": "function", "index": 0,
                }],
                is_temporary=True,
            ))
            self.dialogue.put(Message(
                role="tool", tool_call_id=tc_id,
                content="Exit intent handled", is_temporary=True,
            ))
            self.dialogue.put(Message(
                role="assistant", content="Goodbye, let's talk again soon!", is_temporary=True,
            ))

        self.logger.bind(tag=TAG).debug("Injected few-shot tool call examples")

    def _init_report_threads(self):
        """Initialize the ASR and TTS reporting threads"""
        if not self.read_config_from_api or self.need_bind:
            return
        if self.chat_history_conf == 0:
            return
        if self.report_thread is None or not self.report_thread.is_alive():
            self.report_thread = threading.Thread(
                target=self._report_worker, daemon=True
            )
            self.report_thread.start()
            self.logger.bind(tag=TAG).info("TTS reporting thread started")

    def _initialize_tts(self):
        """Initialize TTS"""
        tts = None
        if not self.need_bind:
            tts = initialize_tts(self.config)

        if tts is None:
            tts = DefaultTTS(self.config, delete_audio_file=True)

        return tts

    def _initialize_asr(self):
        """Initialize ASR"""
        if (
                self._asr is not None
                and hasattr(self._asr, "interface_type")
                and self._asr.interface_type == InterfaceType.LOCAL
        ):
            # If the shared ASR is a local service, return it directly
            # One local ASR instance can be shared by several connections
            asr = self._asr
        else:
            # If the shared ASR is a remote service, create a new instance
            # A remote ASR uses a WebSocket connection and a receiving thread, so each
            # connection needs its own instance
            asr = initialize_asr(self.config)

        return asr

    def _initialize_voiceprint(self):
        """Initialize voiceprint recognition for this connection"""
        try:
            voiceprint_config = self.config.get("voiceprint", {})
            if voiceprint_config:
                voiceprint_provider = VoiceprintProvider(voiceprint_config)
                if voiceprint_provider is not None and voiceprint_provider.enabled:
                    self.voiceprint_provider = voiceprint_provider
                    self.logger.bind(tag=TAG).info("Voiceprint recognition enabled for this connection")
                else:
                    self.logger.bind(tag=TAG).debug("Voiceprint recognition is enabled but its configuration is incomplete")
            else:
                self.logger.bind(tag=TAG).info("Voiceprint recognition is not enabled")
        except Exception as e:
            self.logger.bind(tag=TAG).warning(f"Voiceprint recognition initialization failed: {str(e)}")

    async def _background_initialize(self):
        """Initialize the configuration and components in the background (does not block
        the main loop at all)"""
        try:
            # Get the device-specific configuration asynchronously
            await self._initialize_private_config_async()
            if self.executor is None:  # Already released by close()
                return
            # Initialize components in the thread pool
            self.executor.submit(self._initialize_components)
            if self.read_config_from_api and not self.need_bind:
                await self.reminders.load()
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Background initialization failed: {e}")

    async def _initialize_private_config_async(self):
        """Get the device-specific configuration from the API (async version, does not
        block the main loop)"""
        if not self.read_config_from_api:
            self.need_bind = False
            self.bind_completed_event.set()
            return
        try:
            begin_time = time.time()
            private_config = await get_private_config_from_api(
                self.config,
                self.headers.get("device-id"),
                self.headers.get("client-id", self.headers.get("device-id")),
            )
            private_config["delete_audio"] = bool(self.config.get("delete_audio", True))
            private_config["tts_timeout"] = self.config.get("tts_timeout", 15)
            self.logger.bind(tag=TAG).info(
                f"{time.time() - begin_time} seconds, got the device-specific configuration: {json.dumps(filter_sensitive_info(private_config), ensure_ascii=False)}"
            )
            self.need_bind = False
            self.bind_completed_event.set()
        except DeviceNotFoundException as e:
            self.need_bind = True
            private_config = {}
        except DeviceBindException as e:
            self.need_bind = True
            self.bind_code = e.bind_code
            private_config = {}
        except Exception as e:
            self.need_bind = True
            self.logger.bind(tag=TAG).error(f"Failed to get the device-specific configuration: {e}")
            private_config = {}

        init_llm, init_tts, init_memory, init_intent = (
            False,
            False,
            False,
            False,
        )

        init_vad = check_vad_update(self.common_config, private_config)
        init_asr = check_asr_update(self.common_config, private_config)

        if init_vad:
            self.config["VAD"] = private_config["VAD"]
            self.config["selected_module"]["VAD"] = private_config["selected_module"][
                "VAD"
            ]
        if init_asr:
            self.config["ASR"] = private_config["ASR"]
            self.config["selected_module"]["ASR"] = private_config["selected_module"][
                "ASR"
            ]
        if private_config.get("TTS", None) is not None:
            init_tts = True
            self.config["TTS"] = private_config["TTS"]
            self.config["selected_module"]["TTS"] = private_config["selected_module"][
                "TTS"
            ]
        if private_config.get("LLM", None) is not None:
            init_llm = True
            self.config["LLM"] = private_config["LLM"]
            self.config["selected_module"]["LLM"] = private_config["selected_module"][
                "LLM"
            ]
        if private_config.get("VLLM", None) is not None:
            self.config["VLLM"] = private_config["VLLM"]
            self.config["selected_module"]["VLLM"] = private_config["selected_module"][
                "VLLM"
            ]
        if private_config.get("Memory", None) is not None:
            init_memory = True
            self.config["Memory"] = private_config["Memory"]
            self.config["selected_module"]["Memory"] = private_config[
                "selected_module"
            ]["Memory"]
        if private_config.get("Intent", None) is not None:
            init_intent = True
            self.config["Intent"] = private_config["Intent"]
            model_intent = private_config.get("selected_module", {}).get("Intent", {})
            self.config["selected_module"]["Intent"] = model_intent
            # Load the plugin configuration
            if model_intent != "Intent_nointent":
                plugin_from_server = private_config.get("plugins", {})
                for plugin, config_str in plugin_from_server.items():
                    plugin_from_server[plugin] = json.loads(config_str)
                # Copy module-level plugin settings to each function name, so
                # descriptions, news_sources, and so on can be looked up per function
                for module_name, func_names in module_func_map.items():
                    if module_name in plugin_from_server:
                        module_config = plugin_from_server[module_name]
                        for func_name in func_names:
                            if func_name not in plugin_from_server:
                                plugin_from_server[func_name] = module_config
                self.config["plugins"] = plugin_from_server
                # Expand module-level plugin names into function names
                expanded_functions = []
                for plugin_key in plugin_from_server.keys():
                    if plugin_key in all_function_registry:
                        expanded_functions.append(plugin_key)
                    elif plugin_key in module_func_map:
                        expanded_functions.extend(module_func_map[plugin_key])
                    else:
                        expanded_functions.append(plugin_key)
                self.config["Intent"][self.config["selected_module"]["Intent"]][
                    "functions"
                ] = expanded_functions
        if private_config.get("prompt", None) is not None:
            self.config["prompt"] = private_config["prompt"]
        # Get the voiceprint information
        if private_config.get("voiceprint", None) is not None:
            self.config["voiceprint"] = private_config["voiceprint"]
        if private_config.get("summaryMemory", None) is not None:
            self.config["summaryMemory"] = private_config["summaryMemory"]
        if private_config.get("device_max_output_size", None) is not None:
            self.max_output_size = int(private_config["device_max_output_size"])
        if private_config.get("chat_history_conf", None) is not None:
            self.chat_history_conf = int(private_config["chat_history_conf"])
        # If an older console responds successfully without this field, no limits are
        # added. A known read failure must not be treated as an empty policy.
        self.config["mcp_server_disabled_tools"] = (
            None if self.need_bind else private_config.get("mcp_server_disabled_tools", {})
        )
        if private_config.get("mcp_endpoint", None) is not None:
            self.config["mcp_endpoint"] = private_config["mcp_endpoint"]
        if private_config.get("mcp_endpoint_disabled_tools", None) is not None:
            self.config["mcp_endpoint_disabled_tools"] = private_config[
                "mcp_endpoint_disabled_tools"
            ]
        if private_config.get("mcp_forward_speaker", None) is not None:
            self.config["mcp_forward_speaker"] = private_config["mcp_forward_speaker"]
        if private_config.get("context_providers", None) is not None:
            self.config["context_providers"] = private_config["context_providers"]

        # Inject the replacement words into the TTS module configuration
        if private_config.get("correct_words", None) is not None:
            select_tts_module = self.config["selected_module"]["TTS"]
            self.config["TTS"][select_tts_module]["correct_words"] = private_config[
                "correct_words"
            ]

        # Use the connection's own pool. The default pool is left for inference in
        # to_thread
        if self.executor is None:  # Already released by close()
            return
        try:
            modules = await self.loop.run_in_executor(
                self.executor,
                initialize_modules,
                self.logger,
                private_config,
                init_vad,
                init_asr,
                init_llm,
                init_tts,
                init_memory,
                init_intent,
            )
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Failed to initialize components: {e}")
            modules = {}
        if modules.get("tts", None) is not None:
            self.tts = modules["tts"]
        if modules.get("vad", None) is not None:
            self.vad = modules["vad"]
        if modules.get("asr", None) is not None:
            self.asr = modules["asr"]
        if modules.get("llm", None) is not None:
            self.llm = modules["llm"]
        if modules.get("intent", None) is not None:
            self.intent = modules["intent"]
        if modules.get("memory", None) is not None:
            self.memory = modules["memory"]

    def _initialize_memory(self):
        if self.memory is None:
            return
        """Initialize the memory module"""
        self.memory.init_memory(
            role_id=self.device_id,
            llm=self.llm,
            summary_memory=self.config.get("summaryMemory", None),
            save_to_file=not self.read_config_from_api,
        )

        # Get the memory summary configuration
        memory_config = self.config["Memory"]
        memory_type = self.config["Memory"][self.config["selected_module"]["Memory"]][
            "type"
        ]
        # If nomem or mem_report_only is used, return directly
        if memory_type == "nomem" or memory_type == "mem_report_only":
            return
        # Use mem_local_short mode
        elif memory_type == "mem_local_short":
            memory_llm_name = memory_config[self.config["selected_module"]["Memory"]][
                "llm"
            ]
            if memory_llm_name and memory_llm_name in self.config["LLM"]:
                # If a dedicated LLM is configured, create a separate LLM instance
                from core.utils import llm as llm_utils

                memory_llm_config = self.config["LLM"][memory_llm_name]
                memory_llm_type = memory_llm_config.get("type", memory_llm_name)
                memory_llm = llm_utils.create_instance(
                    memory_llm_type, memory_llm_config
                )
                self.logger.bind(tag=TAG).info(
                    f"Created a dedicated LLM for memory summaries: {memory_llm_name}, type: {memory_llm_type}"
                )
                self.memory.set_llm(memory_llm)
            else:
                # Otherwise use the main LLM
                self.memory.set_llm(self.llm)
                self.logger.bind(tag=TAG).info("Using the main LLM as the intent recognition model")

    def _initialize_intent(self):
        if self.intent is None:
            return
        self.intent_type = self.config["Intent"][
            self.config["selected_module"]["Intent"]
        ]["type"]
        if self.intent_type == "function_call" or self.intent_type == "intent_llm":
            self.load_function_plugin = True
        """Initialize the intent recognition module"""
        # Get the intent recognition configuration
        intent_config = self.config["Intent"]
        intent_type = self.config["Intent"][self.config["selected_module"]["Intent"]][
            "type"
        ]

        # If nointent is used, return directly
        if intent_type == "nointent":
            return
        # Use intent_llm mode
        elif intent_type == "intent_llm":
            intent_llm_name = intent_config[self.config["selected_module"]["Intent"]][
                "llm"
            ]

            if intent_llm_name and intent_llm_name in self.config["LLM"]:
                # If a dedicated LLM is configured, create a separate LLM instance
                from core.utils import llm as llm_utils

                intent_llm_config = self.config["LLM"][intent_llm_name]
                intent_llm_type = intent_llm_config.get("type", intent_llm_name)
                intent_llm = llm_utils.create_instance(
                    intent_llm_type, intent_llm_config
                )
                self.logger.bind(tag=TAG).info(
                    f"Created a dedicated LLM for intent recognition: {intent_llm_name}, type: {intent_llm_type}"
                )
                self.intent.set_llm(intent_llm)
            else:
                # Otherwise use the main LLM
                self.intent.set_llm(self.llm)
                self.logger.bind(tag=TAG).info("Using the main LLM as the intent recognition model")

        """Load the unified tool handler"""
        self.func_handler = UnifiedToolHandler(self)

        # Initialize the tool handler asynchronously
        if hasattr(self, "loop") and self.loop:
            asyncio.run_coroutine_threadsafe(self.func_handler._initialize(), self.loop)

    def change_system_prompt(self, prompt):
        self.prompt = prompt
        # Update the system prompt in the context
        self.dialogue.update_system_message(self.prompt)

    def _turn_cancelled(self, current_sentence_id):
        """Whether this task's turn was canceled or replaced by a new turn."""
        return self.client_abort or current_sentence_id != self.sentence_id

    def chat(self, query, depth=0, speaker=None, current_sentence_id=None):
        # speaker: snapshot of this turn's voiceprint identity, passed along with tool
        # calls. Only the top-level call (depth=0) owns the turn (generates and
        # registers sentence_id). Recursive tasks must keep using the original turn they
        # were given
        if current_sentence_id is None:
            if depth == 0:
                current_sentence_id = uuid.uuid4().hex
                self.sentence_id = current_sentence_id
            else:
                self.logger.bind(tag=TAG).error(
                    f"Recursive chat has no current_sentence_id, depth={depth}, refused to run"
                )
                return None

        if self._turn_cancelled(current_sentence_id):
            return True

        if query is not None:
            self.logger.bind(tag=TAG).info(f"LLM received a user message: {query}")

        # At the top level, create a new session ID and send the FIRST request
        if depth == 0:
            self.dialogue.put(Message(role="user", content=query))
            self.tts.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=current_sentence_id,
                    sentence_type=SentenceType.FIRST,
                    content_type=ContentType.ACTION,
                )
            )

        # Maximum recursion depth, to avoid infinite loops. Adjust as needed
        MAX_DEPTH = 5
        force_final_answer = False  # Marks whether a final answer is forced

        if depth >= MAX_DEPTH:
            self.logger.bind(tag=TAG).debug(
                f"Reached the maximum tool call depth {MAX_DEPTH}, forcing an answer based on the available information"
            )
            force_final_answer = True
            # Add a system instruction that tells the LLM to answer from the available
            # information
            self.dialogue.put(
                Message(
                    role="user",
                    content=f"{SYSTEM_NOTICE} The maximum number of tool calls has been reached. Give the final answer directly, based on all the information you have so far. Do not try to call any more tools.",
                )
            )

        # Define intent functions
        functions = None
        # At the maximum depth, disable tool calls so the LLM must answer directly
        if (
                self.intent_type == "function_call"
                and hasattr(self, "func_handler")
                and not force_final_answer
        ):
            functions = list(self.func_handler.get_functions())
            reminders = getattr(self, "reminders", None)
            if not (reminders and reminders.open):
                functions = [
                    f for f in functions if f["function"]["name"] != "update_reminder"
                ]
            # Inject the virtual direct_answer tool only on the first call
            # It is not injected in recursive calls (depth>0), so the model does not
            # call direct_answer again while writing a text reply and loop
            # OpenAI and Gemini do not need it. With OpenAI, it would also hide the links
            # that a web search adds to the reply, which must not be read aloud
            if (
                    functions is not None
                    and depth == 0
                    and not getattr(self.llm, "answers_directly", False)
            ):
                functions.append(DIRECT_ANSWER_TOOL)

        response_message = []

        try:
            # Use a conversation with memory
            memory_str = None
            # Look up the memory only if query is not empty (the user asked something)
            if self.memory is not None and query:
                future = asyncio.run_coroutine_threadsafe(
                    self.memory.query_memory(query), self.loop
                )
                memory_str = future.result()

            if self._turn_cancelled(current_sentence_id):
                return True

            # Inject the identity into system only the first time this speaker appears,
            # then rely on the first turn in the history. Repeating the name in system
            # every turn makes the model keep addressing the person by name
            speaker_for_system = None
            # Take the display name only from this turn's data (voiceprint snapshot →
            # query JSON). Do not read connection state, which concurrent turns can
            # overwrite
            cs = ""
            if speaker is not None:
                cs = (speaker.name or "").strip()
            if not cs and depth == 0 and query:
                q = query.strip()
                if q.startswith("{") and q.endswith("}"):
                    try:
                        parsed = json.loads(q)
                        if isinstance(parsed, dict):
                            cs = str(parsed.get("speaker") or "").strip()
                    except (json.JSONDecodeError, TypeError, ValueError):
                        pass
            if cs and cs != UNKNOWN_SPEAKER_NAME and cs not in self.system_introduced_speakers:
                self.system_introduced_speakers.add(cs)
                speaker_for_system = cs

            llm_kwargs = (
                {"cancel_check": lambda: self._turn_cancelled(current_sentence_id)}
                if getattr(self.llm, "supports_cancel_check", False) else {}
            )
            if uses_openai_search(self.config):
                llm_kwargs["web_search"] = {
                    "city": get_location_setting(self.config, "city"),
                    "timezone": get_valid_timezone(
                        get_location_setting(self.config, "timezone")
                    ),
                }
            if self.intent_type == "function_call" and functions is not None:
                # Use the streaming interface that supports functions
                llm_responses = self.llm.response_with_functions(
                    self.session_id,
                    self.dialogue.get_llm_dialogue_with_memory(
                        memory_str, self.config.get("voiceprint", {}), speaker_for_system
                    ),
                    functions=functions,
                    **llm_kwargs,
                )
            else:
                llm_responses = self.llm.response(
                    self.session_id,
                    self.dialogue.get_llm_dialogue_with_memory(
                        memory_str, self.config.get("voiceprint", {}), speaker_for_system
                    ),
                    **llm_kwargs,
                )
        except Exception as e:
            if self._turn_cancelled(current_sentence_id):
                return True
            self.logger.bind(tag=TAG).error(f"LLM processing error {query}: {e}")
            return None

        # Handle the streaming response
        tool_call_flag = False
        # Support several parallel tool calls - stored in a list
        tool_calls_list = []  # Format: [{"id": "", "name": "", "arguments": ""}]
        content_arguments = ""
        emotion_flag = True
        try:
            for response in llm_responses:
                if self._turn_cancelled(current_sentence_id):
                    break
                if self.intent_type == "function_call" and functions is not None:
                    content, tools_call = response
                    if "content" in response:
                        content = response["content"]
                        tools_call = None
                    if content is not None and len(content) > 0:
                        content_arguments += content

                    if not tool_call_flag and content_arguments.startswith("<tool_call>"):
                        # print("content_arguments", content_arguments)
                        tool_call_flag = True

                    if tools_call is not None and len(tools_call) > 0:
                        tool_call_flag = True
                        self._merge_tool_calls(tool_calls_list, tools_call)

                    # Extract the response parameter of direct_answer from the stream
                    # and send it to TTS in real time
                    # A safety buffer keeps closing JSON characters from leaking into
                    # TTS
                    _DA_STREAM_BUFFER = 5
                    for tc in tool_calls_list:
                        if tc["name"] == "direct_answer" and tc.get("arguments"):
                            da_text = self._extract_direct_answer_response(tc["arguments"])
                            sent_len = tc.get("_da_sent", 0)
                            if da_text and len(da_text) > sent_len:
                                safe_end = max(sent_len, len(da_text) - _DA_STREAM_BUFFER)
                                if safe_end > sent_len:
                                    new_part = da_text[sent_len:safe_end]
                                    # Remove closing JSON characters that may leak into
                                    # delta
                                    new_part = self._clean_response_garbage(new_part)
                                    if new_part:
                                        tc["_da_sent"] = safe_end
                                        self.tts.tts_text_queue.put(
                                            TTSMessageDTO(
                                                sentence_id=current_sentence_id,
                                                sentence_type=SentenceType.MIDDLE,
                                                content_type=ContentType.TEXT,
                                                content_detail=new_part,
                                            )
                                        )
                else:
                    content = response

                # Get the emotion emoji from the LLM reply, only once at the start of
                # each turn
                if emotion_flag and content is not None and content.strip():
                    if (self.features or {}).get("emoji", True):
                        asyncio.run_coroutine_threadsafe(
                            textUtils.get_emotion(self, content),
                            self.loop,
                        )
                    emotion_flag = False

                if content is not None and len(content) > 0:
                    if not tool_call_flag:
                        response_message.append(content)
                        self.tts.tts_text_queue.put(
                            TTSMessageDTO(
                                sentence_id=current_sentence_id,
                                sentence_type=SentenceType.MIDDLE,
                                content_type=ContentType.TEXT,
                                content_detail=content,
                            )
                        )
        except Exception as e:
            if self._turn_cancelled(current_sentence_id):
                return True
            self.logger.bind(tag=TAG).error(f"LLM stream processing error: {e}")
            self.tts.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=current_sentence_id,
                    sentence_type=SentenceType.MIDDLE,
                    content_type=ContentType.TEXT,
                    content_detail=get_system_error_response(self.config),
                )
            )
            if depth == 0:
                self.tts.tts_text_queue.put(
                    TTSMessageDTO(
                        sentence_id=current_sentence_id,
                        sentence_type=SentenceType.LAST,
                        content_type=ContentType.ACTION,
                    )
                )
            return
        finally:
            close_stream = getattr(llm_responses, "close", None)
            if close_stream is not None:
                try:
                    close_stream()
                except Exception as e:
                    self.logger.bind(tag=TAG).debug(f"Failed to close the LLM stream: {e}")
            self.logger.bind(tag=TAG).debug(
                f"CHAT_STREAM_END turn={current_sentence_id} interrupted={self._turn_cancelled(current_sentence_id)}"
            )

        # A new turn makes this one expire: do not run tools or write history. If only
        # interrupted, skip the tools but still write the partial reply
        if current_sentence_id != self.sentence_id:
            return True

        # Handle function calls
        if tool_call_flag and not self.client_abort:
            bHasError = False
            # Handle text-based tool calls
            if len(tool_calls_list) == 0 and content_arguments:
                a = extract_json_from_string(content_arguments)
                if a is not None:
                    try:
                        content_arguments_json = json.loads(a)
                        tool_calls_list.append(
                            {
                                "id": str(uuid.uuid4().hex),
                                "name": content_arguments_json["name"],
                                "arguments": json.dumps(
                                    content_arguments_json["arguments"],
                                    ensure_ascii=False,
                                ),
                            }
                        )
                    except Exception as e:
                        bHasError = True
                        response_message.append(a)
                else:
                    bHasError = True
                    response_message.append(content_arguments)
                if bHasError:
                    self.logger.bind(tag=TAG).error(
                        f"function call error: {content_arguments}"
                    )

            if not bHasError and len(tool_calls_list) > 0:
                # Handle the virtual direct_answer tool
                direct_answer_calls = [tc for tc in tool_calls_list if tc["name"] == "direct_answer"]
                real_tool_calls = [tc for tc in tool_calls_list if tc["name"] != "direct_answer"]

                if direct_answer_calls:
                    self.logger.bind(tag=TAG).debug(
                        f"The model chose direct_answer, already spoken while streaming, writing it to the conversation history"
                    )
                    for tc in direct_answer_calls:
                        da_response = self._extract_direct_answer_response(tc.get("arguments", "{}"))
                        if da_response:
                            # Flush what has not been sent from the streaming buffer
                            sent_len = tc.get("_da_sent", 0)
                            remaining = da_response[sent_len:]
                            if remaining:
                                remaining = self._clean_response_garbage(remaining)
                                if remaining:
                                    self.tts.tts_text_queue.put(
                                        TTSMessageDTO(
                                            sentence_id=current_sentence_id,
                                            sentence_type=SentenceType.MIDDLE,
                                            content_type=ContentType.TEXT,
                                            content_detail=remaining,
                                        )
                                    )
                            # Write to the conversation history
                            da_response = self._clean_response_garbage(da_response)
                            self.tts.store_tts_text(current_sentence_id, da_response)
                            self.dialogue.put(Message(role="assistant", content=da_response))

                    if not real_tool_calls:
                        if depth == 0:
                            self.tts.tts_text_queue.put(
                                TTSMessageDTO(
                                    sentence_id=current_sentence_id,
                                    sentence_type=SentenceType.LAST,
                                    content_type=ContentType.ACTION,
                                )
                            )
                        return

                    tool_calls_list = real_tool_calls

            if not bHasError and len(tool_calls_list) > 0:
                self.logger.bind(tag=TAG).debug(
                    f"Detected {len(tool_calls_list)} tool calls"
                )

                # Text already spoken while the LLM was streaming
                streamed_text = ""
                if len(response_message) > 0:
                    streamed_text = "".join(response_message)
                    self.tts.store_tts_text(current_sentence_id, streamed_text)
                    self.dialogue.put(Message(role="assistant", content=streamed_text))
                response_message.clear()

                # Collect the futures of all tool calls
                futures_with_data = []

                def cancel_pending_tools():
                    for f, _, _ in futures_with_data:
                        f.cancel()

                for tool_call_data in tool_calls_list:
                    if self._turn_cancelled(current_sentence_id):
                        # Cancel the futures already submitted as well
                        cancel_pending_tools()
                        return True
                    self.logger.bind(tag=TAG).debug(
                        f"function_name={tool_call_data['name']}, function_id={tool_call_data['id']}, function_arguments={tool_call_data['arguments']}"
                    )

                    # Report the tool call with the shared method
                    tool_input = json.loads(tool_call_data.get("arguments") or "{}")
                    enqueue_tool_report(self, tool_call_data['name'], tool_input)

                    async def invoke_tool(data=tool_call_data):
                        # The turn may have changed even after submission to the event
                        # loop, so check again right before running.
                        if self._turn_cancelled(current_sentence_id):
                            return None
                        return await self.func_handler.handle_llm_function_call(
                            self, data, speaker=speaker
                        )

                    future = asyncio.run_coroutine_threadsafe(invoke_tool(), self.loop)
                    futures_with_data.append((future, tool_call_data, tool_input))

                # Tool call timeout, configurable, 30 seconds by default
                tool_call_timeout = int(self.config.get("tool_call_timeout", 30))
                # Wait for the coroutines to finish (takes as long as the slowest one)
                tool_results = []

                for future, tool_call_data, tool_input in futures_with_data:
                    try:
                        # Wait in slices: wake up on completion and respond to
                        # cancellation while waiting. The total budget is
                        # tool_call_timeout
                        deadline = time.time() + tool_call_timeout
                        while True:
                            try:
                                result = future.result(timeout=0.2)
                                break
                            except concurrent.futures.TimeoutError:
                                if self._turn_cancelled(current_sentence_id):
                                    cancel_pending_tools()
                                    return True
                                if time.time() >= deadline:
                                    raise
                        if self._turn_cancelled(current_sentence_id):
                            # Cancel the remaining unfinished futures
                            cancel_pending_tools()
                            return True
                        if result is None:
                            # The plugin function itself returned None. This is not a
                            # cancellation, so treat it as an error instead of ending
                            # silently
                            self.logger.bind(tag=TAG).error(
                                f"Tool {tool_call_data['name']} returned None, treating it as an error"
                            )
                            result = ActionResponse(
                                action=Action.ERROR,
                                result="The tool returned no result. Please try again later!",
                            )
                        tool_results.append((result, tool_call_data))
                        # Report the tool call result with the shared method
                        enqueue_tool_report(self, tool_call_data['name'], tool_input, str(result.result) if result.result else None, report_tool_call=False)

                    except Exception as e:
                        self.logger.bind(tag=TAG).error(
                            f"Tool call timed out or failed: {tool_call_data['name']}, error: {e}"
                        )
                        # Return an error response on timeout, so the whole flow does
                        # not hang
                        tool_results.append((
                            ActionResponse(action=Action.ERROR, result="Oops, there is a network problem. Please try again later!"),
                            tool_call_data
                        ))
                        # Report the tool call error
                        enqueue_tool_report(self, tool_call_data['name'], tool_input, str(e), report_tool_call=False)

                # Handle all tool call results together
                if self._turn_cancelled(current_sentence_id):
                    return True
                if tool_results:
                    self._handle_function_result(
                        tool_results, depth=depth, streamed_text=streamed_text,
                        speaker=speaker, current_sentence_id=current_sentence_id,
                    )

        # Must not write after a new turn starts. Still write the partial reply if
        # interrupted
        if current_sentence_id != self.sentence_id:
            return True
        if len(response_message) > 0:
            text_buff = "".join(response_message)
            self.tts.store_tts_text(current_sentence_id, text_buff)
            self.dialogue.put(Message(role="assistant", content=text_buff))

        # stop was already sent on interruption, so nothing is left to finish
        if depth == 0 and not self.client_abort:
            self.tts.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=current_sentence_id,
                    sentence_type=SentenceType.LAST,
                    content_type=ContentType.ACTION,
                )
            )
            # Use a lambda for lazy evaluation, so get_llm_dialogue() runs only at DEBUG
            # level
            self.logger.bind(tag=TAG).debug(
                lambda: json.dumps(
                    self.dialogue.get_llm_dialogue(), indent=4, ensure_ascii=False
                )
            )

        return True

    def _handle_function_result(self, tool_results, depth, streamed_text="", speaker=None, current_sentence_id=None):
        current_sentence_id = current_sentence_id or self.sentence_id

        if self._turn_cancelled(current_sentence_id):
            return
        need_llm_tools = []
        record_tools = []

        for result, tool_call_data in tool_results:
            if self._turn_cancelled(current_sentence_id):
                return
            if result.action in [
                Action.RESPONSE,
                Action.NOTFOUND,
                Action.ERROR,
            ]:
                text = result.response if result.response else result.result
                if streamed_text and text in streamed_text:
                    self.logger.bind(tag=TAG).debug(
                        f"Skipping duplicate TTS for tool {tool_call_data['name']}, already streamed"
                    )
                else:
                    self.tts.tts_one_sentence(self, ContentType.TEXT, content_detail=text, sentence_id=current_sentence_id)
                    self.tts.store_tts_text(current_sentence_id, text)
                self.dialogue.put(Message(role="assistant", content=text))
            elif result.action == Action.REQLLM:
                need_llm_tools.append((result, tool_call_data))
            elif result.action == Action.RECORD:
                record_tools.append((result, tool_call_data))
            else:
                pass

        # Action.RECORD: write the complete tool call chain (assistant(tool_calls) →
        # tool(result) → assistant(response))
        if self._turn_cancelled(current_sentence_id):
            return
        # The model learns the tool call pattern from the history, without an extra LLM
        # call
        if record_tools:
            # Build the assistant message (with tool_calls), recording "which tools the
            # model called"
            all_tool_calls = [
                {
                    "id": tool_call_data["id"],
                    "function": {
                        "arguments": (
                            "{}"
                            if tool_call_data["arguments"] == ""
                            else tool_call_data["arguments"]
                        ),
                        "name": tool_call_data["name"],
                    },
                    "type": "function",
                    "index": idx,
                    **(
                        {"prior_items": tool_call_data["prior_items"]}
                        if tool_call_data.get("prior_items") else {}
                    ),
                }
                for idx, (_, tool_call_data) in enumerate(record_tools)
            ]
            self.dialogue.put(Message(role="assistant", tool_calls=all_tool_calls))

            # Write the result of each tool, recording "what the tool returned"
            for result, tool_call_data in record_tools:
                text = result.result or ""
                self.dialogue.put(
                    Message(
                        role="tool",
                        tool_call_id=(
                            str(uuid.uuid4())
                            if tool_call_data["id"] is None
                            else tool_call_data["id"]
                        ),
                        content=text,
                    )
                )

            # Use fixed text as the final reply to complete the standard three parts, so
            # the next message is from user and does not follow tool
            response_parts = []
            for result, _ in record_tools:
                resp = result.response or result.result
                if resp:
                    response_parts.append(resp)
            if response_parts:
                self.dialogue.put(Message(role="assistant", content="，".join(response_parts)))

        if need_llm_tools:
            all_tool_calls = [
                {
                    "id": tool_call_data["id"],
                    "function": {
                        "arguments": (
                            "{}"
                            if tool_call_data["arguments"] == ""
                            else tool_call_data["arguments"]
                        ),
                        "name": tool_call_data["name"],
                    },
                    "type": "function",
                    "index": idx,
                    **(
                        {"prior_items": tool_call_data["prior_items"]}
                        if tool_call_data.get("prior_items") else {}
                    ),
                }
                for idx, (_, tool_call_data) in enumerate(need_llm_tools)
            ]
            self.dialogue.put(Message(role="assistant", tool_calls=all_tool_calls))

            for result, tool_call_data in need_llm_tools:
                text = result.result
                if text is not None and len(text) > 0:
                    self.dialogue.put(
                        Message(
                            role="tool",
                            tool_call_id=(
                                str(uuid.uuid4())
                                if tool_call_data["id"] is None
                                else tool_call_data["id"]
                            ),
                            content=text,
                        )
                    )

            self.chat(
                None, depth=depth + 1, speaker=speaker,
                current_sentence_id=current_sentence_id,
            )

    def _report_worker(self):
        """Worker thread for chat history reporting"""
        while not self.stop_event.is_set():
            try:
                # Get data from the queue, with a timeout so the stop event is checked
                # regularly
                item = self.report_queue.get(timeout=1)
                if item is None:  # Detect the poison pill
                    self.report_queue.task_done()
                    break
                try:
                    # Already in the dedicated reporting thread, so slow requests and
                    # retries do not take up the chat thread pool.
                    if not self.stop_event.is_set():
                        self._process_report(*item)
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Chat history reporting thread error: {e}")
                finally:
                    self.report_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.bind(tag=TAG).error(f"Chat history reporting worker thread error: {e}")

        self.logger.bind(tag=TAG).info("Chat history reporting thread exited")

    def _process_report(self, type, text, audio_data, report_time):
        """Handle a reporting task"""
        try:
            # Run the async report (in the event loop)
            asyncio.run(report(self, type, text, audio_data, report_time))
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Report handling error: {e}")

    def clearSpeakStatus(self):
        self.client_is_speaking = False
        if getattr(self, "reminders", None):
            self.reminders.reply_ended()
        self.logger.bind(tag=TAG).debug(f"Cleared the server speaking state")

    async def close(self, ws=None):
        """Clean up resources"""
        try:
            # Clean up the connection's VAD resources
            if (
                    hasattr(self, "vad")
                    and self.vad
                    and hasattr(self.vad, "release_conn_resources")
            ):
                self.vad.release_conn_resources(self)

            # Clean up the Opus decoder
            if hasattr(self, "_connection_opus_decoder"):
                try:
                    delattr(self, "_connection_opus_decoder")
                except Exception:
                    pass

            # Clean up the audio buffer
            if hasattr(self, "audio_buffer"):
                self.audio_buffer.clear()

            # Cancel the timeout task
            if self.timeout_task and not self.timeout_task.done():
                self.timeout_task.cancel()
                try:
                    await self.timeout_task
                except asyncio.CancelledError:
                    pass
                self.timeout_task = None

            # Cancel the AEC cache cleanup task
            if hasattr(self, "_aec_cache_cleanup_task") and self._aec_cache_cleanup_task and not self._aec_cache_cleanup_task.done():
                self._aec_cache_cleanup_task.cancel()
                try:
                    await self._aec_cache_cleanup_task
                except asyncio.CancelledError:
                    pass
                self._aec_cache_cleanup_task = None

            # Clean up the AEC cache
            if hasattr(self, "aec_audio_cache"):
                self.aec_audio_cache.clear()
                self.aec_audio_cache_time.clear()

            # Clean up the tool handler resources
            if hasattr(self, "func_handler") and self.func_handler:
                try:
                    await self.func_handler.cleanup()
                except Exception as cleanup_error:
                    self.logger.bind(tag=TAG).error(
                        f"Error while cleaning up the tool handler: {cleanup_error}"
                    )

            # Trigger the stop event
            if self.stop_event:
                self.stop_event.set()

            # Clear the task queues
            self.clear_queues(include_reports=True)

            # Close the WebSocket connection
            try:
                if ws:
                    # Check the WebSocket state safely and close it
                    try:
                        if hasattr(ws, "closed") and not ws.closed:
                            await ws.close()
                        elif hasattr(ws, "state") and ws.state.name != "CLOSED":
                            await ws.close()
                        else:
                            # If there is no closed attribute, try to close it directly
                            await ws.close()
                    except Exception:
                        # Ignore errors if closing fails
                        pass
                elif self.websocket:
                    try:
                        if (
                                hasattr(self.websocket, "closed")
                                and not self.websocket.closed
                        ):
                            await self.websocket.close()
                        elif (
                                hasattr(self.websocket, "state")
                                and self.websocket.state.name != "CLOSED"
                        ):
                            await self.websocket.close()
                        else:
                            # If there is no closed attribute, try to close it directly
                            await self.websocket.close()
                    except Exception:
                        # Ignore errors if closing fails
                        pass
            except Exception as ws_error:
                self.logger.bind(tag=TAG).error(f"Error while closing the WebSocket connection: {ws_error}")

            if self.tts:
                try:
                    await self.tts.close()
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Error while closing TTS: {e}")
            if self.asr:
                try:
                    await self.asr.close()
                except Exception as e:
                    self.logger.bind(tag=TAG).error(f"Error while closing ASR: {e}")

            # Close the thread pool last (avoids blocking)
            if self.executor:
                try:
                    self.executor.shutdown(wait=False)
                except Exception as executor_error:
                    self.logger.bind(tag=TAG).error(
                        f"Error while closing the thread pool: {executor_error}"
                    )
                self.executor = None
            self.logger.bind(tag=TAG).info("Connection resources released")
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Error while closing the connection: {e}")
        finally:
            # Make sure the stop event is set
            if self.stop_event:
                self.stop_event.set()

    def clear_queues(self, *, include_reports=False):
        """An interruption only clears the playback queues. Pending reports are dropped
        only when the connection closes."""
        if include_reports:
            while True:
                try:
                    self.report_queue.get_nowait()
                except queue.Empty:
                    break
                self.report_queue.task_done()
        if self.tts:
            self.logger.bind(tag=TAG).debug(
                f"Starting cleanup: TTS queue size={self.tts.tts_text_queue.qsize()}, audio queue size={self.tts.tts_audio_queue.qsize()}"
            )

            # Clear the queues without blocking
            for q in [
                self.tts.tts_text_queue,
                self.tts.tts_audio_queue,
            ]:
                if not q:
                    continue
                while True:
                    try:
                        q.get_nowait()
                    except queue.Empty:
                        break

            # Reset the audio rate controller (cancels the background task and clears
            # the queue)
            if hasattr(self, "audio_rate_controller") and self.audio_rate_controller:
                self.audio_rate_controller.reset()
                self.logger.bind(tag=TAG).debug("Audio rate controller reset")

            self.logger.bind(tag=TAG).debug(
                f"Cleanup finished: TTS queue size={self.tts.tts_text_queue.qsize()}, audio queue size={self.tts.tts_audio_queue.qsize()}"
            )

    def reset_audio_states(self):
        """
        Reset all audio state (VAD + ASR)
        """
        # Reset VAD states
        self.client_audio_buffer.clear()
        self.client_have_voice = False
        self.client_voice_stop = False
        self.client_voice_window.clear()
        self.last_is_voice = False
        self.vad_last_voice_time = 0.0

        # Clear ASR buffers
        self.asr_audio.clear()

        self.logger.bind(tag=TAG).debug("All audio states reset.")

    def chat_and_close(self, text):
        """Chat with the user and then close the connection"""
        try:
            # Use the existing chat method
            self.chat(text)

            # After chat is complete, close the connection
            self.close_after_chat = True
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Chat and close error: {str(e)}")

    async def _check_timeout(self):
        """Check for a connection timeout"""
        try:
            while not self.stop_event.is_set():
                last_activity_time = self.last_activity_time
                if self.need_bind:
                    last_activity_time = self.first_activity_time

                # Check for a timeout (only if the timestamp has been initialized)
                if last_activity_time > 0.0:
                    current_time = time.time() * 1000
                    if current_time - last_activity_time > self.timeout_seconds * 1000:
                        if not self.stop_event.is_set():
                            self.logger.bind(tag=TAG).info("Connection timed out, preparing to close")
                            # Set the stop event to avoid handling it twice
                            self.stop_event.set()
                            # Wrap the close in try-except so an exception cannot block
                            # it
                            try:
                                await self.close(self.websocket)
                            except Exception as close_error:
                                self.logger.bind(tag=TAG).error(
                                    f"Error while closing the connection after a timeout: {close_error}"
                                )
                        break
                # Check every 10 seconds, to avoid checking too often
                await asyncio.sleep(10)
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"Timeout check task error: {e}")
        finally:
            self.logger.bind(tag=TAG).info("Timeout check task exited")

    async def _check_aec_cache_expiry(self):
        """Clean up expired AEC cache entries regularly"""
        try:
            while not self.stop_event.is_set():
                if hasattr(self, "aec_audio_cache") and self.aec_audio_cache:
                    current_time = time.time()
                    expired_keys = [
                        ts for ts, cache_time in list(self.aec_audio_cache_time.items())
                        if current_time - cache_time > 120  # Expires after 2 minutes
                    ]
                    for ts in expired_keys:
                        self.aec_audio_cache.pop(ts, None)
                        self.aec_audio_cache_time.pop(ts, None)
                    if expired_keys:
                        self.logger.bind(tag=TAG).debug(f"[AEC] Cleaned up {len(expired_keys)} expired cache entries")
                # Check every 30 seconds
                await asyncio.sleep(30)
        except Exception as e:
            self.logger.bind(tag=TAG).error(f"AEC cache cleanup task error: {e}")

    @staticmethod
    def _extract_direct_answer_response(arguments_str):
        """Extract the response value from the arguments of direct_answer.
        Uses standard json.loads parsing first, and falls back to string extraction
        while streaming.
        """
        if not arguments_str:
            return ""
        # Try standard JSON parsing first (for complete, valid JSON)
        try:
            data = json.loads(arguments_str)
            if isinstance(data, dict) and "response" in data:
                return data["response"]
        except (json.JSONDecodeError, TypeError):
            pass
        # Fallback: the JSON may be incomplete while streaming, so extract it from the
        # string
        marker = '"response": "'
        idx = arguments_str.find(marker)
        if idx < 0:
            marker = '"response":"'
            idx = arguments_str.find(marker)
        if idx < 0:
            return ""
        start = idx + len(marker)
        raw = arguments_str[start:]
        # Remove closing JSON characters at the end (if complete)
        if raw.endswith('"}'):
            raw = raw[:-2]
        elif raw.endswith('"'):
            raw = raw[:-1]
        # Handle JSON escapes
        raw = raw.replace('\\"', '"').replace('\\n', '\n').replace('\\\\', '\\')
        return raw

    @staticmethod
    def _clean_response_garbage(text):
        """Remove closing JSON characters that may leak into response.
        The model sometimes generates closing JSON characters in the response text (such
        as ）"}} or '}).
        They are not part of the content and must be removed.
        """
        if not text:
            return text
        # Remove closing JSON characters on a line of their own (such as ）"}}  '}}  "}}
        # }}  } ）
        _garbage_chars = frozenset('")\'}）')
        lines = text.split('\n')
        cleaned = []
        for line in lines:
            stripped = line.strip()
            if stripped and len(stripped) <= 8 and all(c in _garbage_chars for c in stripped):
                continue
            cleaned.append(line)
        result = '\n'.join(cleaned)
        # Remove closing JSON characters left at the end
        result = re.sub(r'["\'}\]]+$', '', result.rstrip()).rstrip()
        return result

    def _merge_tool_calls(self, tool_calls_list, tools_call):
        """Merge the tool call list

        Args:
            tool_calls_list: tool calls collected so far
            tools_call: new tool calls
        """
        for tool_call in tools_call:
            tool_index = getattr(tool_call, "index", None)
            if tool_index is None:
                if tool_call.function.name:
                    # A function_name means this is a new tool call
                    tool_index = len(tool_calls_list)
                else:
                    tool_index = len(tool_calls_list) - 1 if tool_calls_list else 0

            # Make sure the list has enough entries
            if tool_index >= len(tool_calls_list):
                tool_calls_list.append({"id": "", "name": "", "arguments": ""})

            # Update the tool call information
            if tool_call.id:
                tool_calls_list[tool_index]["id"] = tool_call.id
            if tool_call.function.name:
                tool_calls_list[tool_index]["name"] = tool_call.function.name
            # What OpenAI thought and searched before the call, or Gemini's signature of
            # the call. It must be sent back together with the result
            if getattr(tool_call, "prior_items", None):
                tool_calls_list[tool_index]["prior_items"] = tool_call.prior_items
            if tool_call.function.arguments:
                tool_calls_list[tool_index]["arguments"] += tool_call.function.arguments
