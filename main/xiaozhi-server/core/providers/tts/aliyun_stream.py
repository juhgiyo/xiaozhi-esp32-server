import os
import uuid
import json
import time
import queue
import asyncio
import traceback
import websockets

from datetime import datetime
from config.logger import setup_logging
from core.utils.aliyun_token import AccessToken
from core.utils.tts import MarkdownCleaner
from core.providers.tts.base import TTSProviderBase
from core.providers.tts.dto.dto import SentenceType, ContentType, InterfaceType


TAG = __name__
logger = setup_logging()


class TTSProvider(TTSProviderBase):
    TTS_PARAM_CONFIG = [
        ("ttsVolume", "volume", 0, 100, 50, int),
        ("ttsRate", "speech_rate", -500, 500, 0, int),
        ("ttsPitch", "pitch_rate", -500, 500, 0, int),
    ]

    def __init__(self, config, delete_audio_file):
        super().__init__(config, delete_audio_file)

        # Set to the streaming interface type
        self.interface_type = InterfaceType.DUAL_STREAM

        # Basic configuration
        self.access_key_id = config.get("access_key_id")
        self.access_key_secret = config.get("access_key_secret")
        self.appkey = config.get("appkey")
        self.format = config.get("format", "pcm")
        self.report_on_last = True

        # Voice configuration - CosyVoice voices
        if config.get("private_voice"):
            self.voice = config.get("private_voice")
        else:
            self.voice = config.get("voice", "longxiaochun")  # Default CosyVoice voice

        # Audio parameters
        volume = config.get("volume", "50")
        self.volume = int(volume) if volume else 50

        speech_rate = config.get("speech_rate", "0")
        self.speech_rate = int(speech_rate) if speech_rate else 0

        pitch_rate = config.get("pitch_rate", "0")
        self.pitch_rate = int(pitch_rate) if pitch_rate else 0

        # Apply the percentage adjustments if present, otherwise use the shared
        # configuration
        self._apply_percentage_params(config)

        # WebSocket configuration
        self.host = config.get("host", "nls-gateway-cn-beijing.aliyuncs.com")
        # Use ws for internal addresses (containing -internal.aliyuncs.com). The default
        # is wss
        if "-internal." in self.host:
            self.ws_url = f"ws://{self.host}/ws/v1"
        else:
            # Use wss by default
            self.ws_url = f"wss://{self.host}/ws/v1"
        self.ws = None
        self._monitor_task = None
        self.activate_session = False
        self.last_active_time = None

        # Dedicated TTS settings
        self.task_id = uuid.uuid4().hex

        # Token management
        if self.access_key_id and self.access_key_secret:
            self._refresh_token()
        else:
            self.token = config.get("token")
            self.expire_time = None

    def _refresh_token(self):
        """Refresh the token and record its expiry time"""
        if self.access_key_id and self.access_key_secret:
            self.token, expire_time_str = AccessToken.create_token(
                self.access_key_id, self.access_key_secret, self.tts_timeout
            )
            if not expire_time_str:
                raise ValueError("Could not get a valid token expiry time")

            expire_str = str(expire_time_str).strip()

            try:
                if expire_str.isdigit():
                    expire_time = datetime.fromtimestamp(int(expire_str))
                else:
                    expire_time = datetime.strptime(expire_str, "%Y-%m-%dT%H:%M:%SZ")
                self.expire_time = expire_time.timestamp() - 60
            except Exception as e:
                raise ValueError(f"Invalid expiry time format: {expire_str}") from e
        else:
            self.expire_time = None

        if not self.token:
            raise ValueError("Could not get a valid access token")

    def _is_token_expired(self):
        """Check whether the token has expired"""
        if not self.expire_time:
            return False
        return time.time() > self.expire_time

    async def _ensure_connection(self):
        """Make sure the WebSocket connection is available"""
        try:
            if self._is_token_expired():
                logger.bind(tag=TAG).warning("Token has expired, refreshing it...")
                self._refresh_token()
            current_time = time.time()
            if (
                self.ws
                and self.ws.close_code is None
                and current_time - self.last_active_time < 10
            ):
                # The connection can be reused for a continuous conversation only within
                # 10 seconds
                self.task_id = uuid.uuid4().hex
                logger.bind(tag=TAG).debug(f"Using the existing connection..., task_id: {self.task_id}")
                return self.ws
            logger.bind(tag=TAG).debug("Opening a new connection...")

            # Cancel the old listener task before opening a new connection
            await self._cancel_monitor_task()

            self.ws = await websockets.connect(
                self.ws_url,
                additional_headers={"X-NLS-Token": self.token},
                ping_interval=30,
                ping_timeout=10,
                close_timeout=10,
            )
            self.task_id = uuid.uuid4().hex
            logger.bind(tag=TAG).debug(f"WebSocket connected, task_id: {self.task_id}")
            self.last_active_time = time.time()
            return self.ws
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to connect: {str(e)}")
            self.ws = None
            self.last_active_time = None
            raise

    def tts_text_priority_thread(self):
        """Streaming text processing thread"""
        while not self.conn.stop_event.is_set():
            try:
                message = self.tts_text_queue.get(timeout=1)

                if self.conn.client_abort:
                    try:
                        logger.bind(tag=TAG).info("Interrupted, stopping the TTS text processing thread")
                        if self.activate_session:
                            asyncio.run_coroutine_threadsafe(
                                self.finish_session(),
                                loop=self.conn.loop,
                            )
                        continue
                    except Exception as e:
                        logger.bind(tag=TAG).error(f"Failed to cancel the TTS session: {str(e)}")
                        continue

                # Filter out old messages: check whether sentence_id matches
                if message.sentence_id != self.conn.sentence_id:
                    continue

                # Record the source turn, used as a label in callbacks
                self.current_sentence_id = message.sentence_id

                logger.bind(tag=TAG).debug(
                    f"Received a TTS task | {message.sentence_type.name} | {message.content_type.name} | session ID: {message.sentence_id}"
                )

                if message.sentence_type == SentenceType.FIRST:
                    # Initialize parameters
                    try:
                        # Only connect. The session starts when text arrives
                        logger.bind(tag=TAG).debug("Preparing the TTS connection (session not started yet)...")
                        if self.activate_session:
                            future = asyncio.run_coroutine_threadsafe(
                                self.close(),
                                loop=self.conn.loop,
                            )
                            future.result(timeout=self.tts_timeout)
                        # The old listener task has stopped, so reset the shared encoder
                        self.reset_stream_state()
                        future = asyncio.run_coroutine_threadsafe(
                            self._ensure_connection(),
                            loop=self.conn.loop,
                        )
                        future.result(timeout=self.tts_timeout)
                        self.before_stop_play_files.clear()
                        logger.bind(tag=TAG).debug("TTS connection ready")

                    except Exception as e:
                        logger.bind(tag=TAG).error(f"Failed to prepare the TTS connection: {str(e)}")

                elif ContentType.TEXT == message.content_type:
                    if message.content_detail:
                        try:
                            logger.bind(tag=TAG).debug(
                                f"Sending TTS text: {message.content_detail}"
                            )
                            future = asyncio.run_coroutine_threadsafe(
                                self.text_to_speak(message.content_detail, None, message.sentence_id),
                                loop=self.conn.loop,
                            )
                            future.result(timeout=self.tts_timeout)
                        except Exception as e:
                            logger.bind(tag=TAG).error(f"Failed to send TTS text: {str(e)}")
                            continue

                elif ContentType.FILE == message.content_type:
                    logger.bind(tag=TAG).info(
                        f"Added an audio file to the playback list: {message.content_file}"
                    )
                    if message.content_file and os.path.exists(message.content_file):
                        # Process the file audio data first
                        self._process_audio_file_stream(message.content_file, callback=lambda audio_data: self.handle_audio_file(audio_data, message.content_detail))
                if message.sentence_type == SentenceType.LAST:
                    try:
                        logger.bind(tag=TAG).debug("Ending the TTS session...")
                        # Send what is left in the replacement word window at the end of
                        # the sentence
                        if self._pending_prefix:
                            future = asyncio.run_coroutine_threadsafe(
                                self.text_to_speak(self._pending_prefix, None, message.sentence_id),
                                loop=self.conn.loop,
                            )
                            future.result(timeout=self.tts_timeout)
                        if not self.activate_session:
                            # No text in this turn and no session started, so finish
                            # directly
                            self._process_before_stop_play_files(message.sentence_id)
                            continue
                        future = asyncio.run_coroutine_threadsafe(
                            self.finish_session(),
                            loop=self.conn.loop,
                        )
                        future.result(timeout=self.tts_timeout)
                    except Exception as e:
                        logger.bind(tag=TAG).error(f"Failed to end the TTS session: {str(e)}")
                        continue

            except queue.Empty:
                continue
            except Exception as e:
                logger.bind(tag=TAG).error(
                    f"Failed to process TTS text: {str(e)}, type: {type(e).__name__}, stack: {traceback.format_exc()}"
                )

    async def text_to_speak(self, text, _, sentence_id=None):
        """Send text to the TTS service for synthesis. sentence_id: the turn this text
        belongs to."""
        try:
            filtered_text = MarkdownCleaner.clean_markdown(text)

            if filtered_text:
                # Handle replacement words that span chunks with a sliding window
                confirmed_texts, self._pending_prefix = self._match_stream_text(filtered_text)
                confirmed_texts = [txt for txt in confirmed_texts if txt]
                if not confirmed_texts:
                    return

                # Start a session only when there is text. The session belongs to the
                # turn of this text
                if not self.activate_session:
                    self.session_turn = sentence_id or getattr(self, "session_turn", None) or self.conn.sentence_id
                    await self.start_session(self.task_id)

                # There may have been an interruption or a new turn between submission
                # and execution
                if sentence_id is not None and not self.is_turn_active(sentence_id):
                    return

                # Send each confirmed text segment
                for txt in confirmed_texts:
                    if self.ws:
                        run_request = {
                            "header": {
                                "message_id": uuid.uuid4().hex,
                                "task_id": self.task_id,
                                "namespace": "FlowingSpeechSynthesizer",
                                "name": "RunSynthesis",
                                "appkey": self.appkey,
                            },
                            "payload": {"text": txt},
                        }
                        await self.ws.send(json.dumps(run_request))
                        self.last_active_time = time.time()
            return

        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to send TTS text: {str(e)}")
            if self.ws:
                try:
                    await self.ws.close()
                except:
                    pass
                self.ws = None
            raise

    async def start_session(self, task_id):
        logger.bind(tag=TAG).debug("Starting session")
        try:
            # If the previous session is still active, close its connection and open a
            # new one
            if self.activate_session:
                await self.close()

            # Open a new connection
            await self._ensure_connection()

            # Start the listener task
            if self._monitor_task is None or self._monitor_task.done():
                logger.bind(tag=TAG).debug("Starting the listener task...")
                self._monitor_task = asyncio.create_task(self._start_monitor_tts_response())

            # Mark the session active only once the connection is ready, so the old
            # listener task does not reset the flag when it exits
            self.activate_session = True

            start_request = {
                "header": {
                    "message_id": uuid.uuid4().hex,
                    "task_id": self.task_id,
                    "namespace": "FlowingSpeechSynthesizer",
                    "name": "StartSynthesis",
                    "appkey": self.appkey,
                },
                "payload": {
                    "voice": self.voice,
                    "format": self.format,
                    "sample_rate": self.conn.sample_rate,
                    "volume": self.volume,
                    "speech_rate": self.speech_rate,
                    "pitch_rate": self.pitch_rate,
                    "enable_subtitle": True,
                },
            }
            await self.ws.send(json.dumps(start_request))
            self.last_active_time = time.time()
            logger.bind(tag=TAG).debug("Session start request sent")
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to start the session: {str(e)}")
            # Make sure resources are cleaned up
            await self.close()
            raise

    async def finish_session(self):
        logger.bind(tag=TAG).debug(f"Closing session: {self.task_id}")
        try:
            if self.ws:
                stop_request = {
                    "header": {
                        "message_id": uuid.uuid4().hex,
                        "task_id": self.task_id,
                        "namespace": "FlowingSpeechSynthesizer",
                        "name": "StopSynthesis",
                        "appkey": self.appkey,
                    }
                }
                await self.ws.send(json.dumps(stop_request))
                logger.bind(tag=TAG).debug("Session end request sent")
                self.last_active_time = time.time()

        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to close the session: {str(e)}")
            # Make sure resources are cleaned up
            await self.close()
            raise

    async def close(self):
        """Clean up resources"""
        await super().close()
        self.activate_session = False
        await self._cancel_monitor_task()

        if self.ws:
            try:
                await self.ws.close()
            except:
                pass
            self.ws = None
            self.last_active_time = None

    async def _start_monitor_tts_response(self):
        """Listen for TTS responses - long-running"""
        self.ensure_encoder()
        try:
            while not self.conn.stop_event.is_set():
                try:
                    msg = await self.ws.recv()
                    self.last_active_time = time.time()

                    # The turn comes from the session snapshot bound in start_session
                    # (task_id is per connection)
                    turn_id = getattr(self, "session_turn", None)
                    handler = self.opus_handler_for_sentence(turn_id)

                    if isinstance(msg, str):  # Text control message
                        try:
                            data = json.loads(msg)
                            header = data.get("header", {})
                            event_name = header.get("name")
                            task_id = header.get("task_id")

                            # Handle only responses of the active session
                            if task_id and self.task_id != task_id:
                                continue

                            if event_name == "SynthesisStarted":
                                logger.bind(tag=TAG).debug("TTS synthesis started")
                                self.tts_audio_queue.put(
                                    (SentenceType.FIRST, [], None, turn_id)
                                )
                            elif event_name == "SentenceEnd":
                                # Send the buffered data
                                tts_text = self.get_tts_text(turn_id)
                                if tts_text:
                                    logger.bind(tag=TAG).info(
                                        f"Sentence audio generated: {tts_text}"
                                    )
                                    self.tts_audio_queue.put(
                                        (SentenceType.FIRST, [], tts_text, turn_id)
                                    )
                                    self.clear_tts_text(turn_id)
                            elif event_name == "SynthesisCompleted":
                                logger.bind(tag=TAG).debug("Session ended")
                                self.activate_session = False
                                # Synthesis finished. Flush the encoder's partial frame
                                # so the end of the sentence is not lost
                                self.opus_encoder.encode_pcm_to_opus_stream(b"", True, handler)
                                self._process_before_stop_play_files(turn_id)
                        except json.JSONDecodeError:
                            logger.bind(tag=TAG).warning("Received an invalid JSON message")
                    # Binary message (audio data)
                    elif isinstance(msg, (bytes, bytearray)):
                        self.opus_encoder.encode_pcm_to_opus_stream(msg, False, handler)
                except websockets.ConnectionClosed:
                    logger.bind(tag=TAG).warning("WebSocket connection closed")
                    break
                except Exception as e:
                    logger.bind(tag=TAG).error(
                        f"Error while handling the TTS response: {e}\n{traceback.format_exc()}"
                    )
                    break

        # Close the connection and clear the references when the listener task exits
        finally:
            if self.ws:
                try:
                    await self.ws.close()
                except:
                    pass
                self.ws = None
            self._monitor_task = None

    async def _cancel_monitor_task(self):
        """Cancel the listener task"""
        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            except Exception as e:
                logger.bind(tag=TAG).warning(f"Error while canceling the listener task: {e}")
        self._monitor_task = None

    def to_tts(self, text: str) -> list:
        """Non-streaming TTS, for testing and saving audio files"""
        self.ensure_encoder()
        # Temporary encoder, not shared with monitor
        enc = self._new_encoder()
        try:
            # Create a new event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            # Store the audio data
            audio_data = []

            async def _generate_audio():
                # Refresh the token (if needed)
                if self._is_token_expired():
                    self._refresh_token()

                # Open the WebSocket connection
                ws = await websockets.connect(
                    self.ws_url,
                    additional_headers={"X-NLS-Token": self.token},
                    ping_interval=30,
                    ping_timeout=10,
                    close_timeout=10,
                )
                try:
                    # Send the StartSynthesis request
                    start_request = {
                        "header": {
                            "message_id": uuid.uuid4().hex,
                            "task_id": self.task_id,
                            "namespace": "FlowingSpeechSynthesizer",
                            "name": "StartSynthesis",
                            "appkey": self.appkey,
                        },
                        "payload": {
                            "voice": self.voice,
                            "format": self.format,
                            "sample_rate": self.conn.sample_rate,
                            "volume": self.volume,
                            "speech_rate": self.speech_rate,
                            "pitch_rate": self.pitch_rate,
                            "enable_subtitle": True,
                        },
                    }
                    await ws.send(json.dumps(start_request))

                    # Wait for the SynthesisStarted response
                    synthesis_started = False
                    while not synthesis_started:
                        msg = await ws.recv()
                        if isinstance(msg, str):
                            data = json.loads(msg)
                            header = data.get("header", {})
                            if header.get("name") == "SynthesisStarted":
                                synthesis_started = True
                                logger.bind(tag=TAG).debug("TTS synthesis started")
                            elif header.get("name") == "TaskFailed":
                                error_info = data.get("payload", {}).get(
                                    "error_info", {}
                                )
                                error_code = error_info.get("error_code")
                                error_message = error_info.get(
                                    "error_message", "unknown error"
                                )
                                raise Exception(
                                    f"Failed to start synthesis: {error_code} - {error_message}"
                                )

                    # Send the text synthesis request
                    filtered_text = MarkdownCleaner.clean_markdown(text)
                    if self._correct_words_pattern:
                        filtered_text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], filtered_text)
                    run_request = {
                        "header": {
                            "message_id": uuid.uuid4().hex,
                            "task_id": self.task_id,
                            "namespace": "FlowingSpeechSynthesizer",
                            "name": "RunSynthesis",
                            "appkey": self.appkey,
                        },
                        "payload": {"text": filtered_text},
                    }
                    await ws.send(json.dumps(run_request))

                    # Send the stop synthesis request
                    stop_request = {
                        "header": {
                            "message_id": uuid.uuid4().hex,
                            "task_id": self.task_id,
                            "namespace": "FlowingSpeechSynthesizer",
                            "name": "StopSynthesis",
                            "appkey": self.appkey,
                        }
                    }
                    await ws.send(json.dumps(stop_request))

                    # Receive the audio data
                    synthesis_completed = False
                    while not synthesis_completed:
                        msg = await ws.recv()
                        if isinstance(msg, (bytes, bytearray)):
                            enc.encode_pcm_to_opus_stream(
                                msg,
                                end_of_stream=False,
                                callback=lambda opus: audio_data.append(opus)
                            )
                        elif isinstance(msg, str):
                            data = json.loads(msg)
                            header = data.get("header", {})
                            event_name = header.get("name")
                            if event_name == "SynthesisCompleted":
                                synthesis_completed = True
                                # Synthesis finished. Flush the encoder's partial frame
                                # so the end of the sentence is not lost
                                enc.encode_pcm_to_opus_stream(
                                    b"",
                                    end_of_stream=True,
                                    callback=lambda opus: audio_data.append(opus)
                                )
                                logger.bind(tag=TAG).debug("TTS synthesis finished")
                            elif event_name == "TaskFailed":
                                error_info = data.get("payload", {}).get(
                                    "error_info", {}
                                )
                                error_code = error_info.get("error_code")
                                error_message = error_info.get(
                                    "error_message", "unknown error"
                                )
                                raise Exception(
                                    f"Synthesis failed: {error_code} - {error_message}"
                                )
                finally:
                    try:
                        await ws.close()
                    except:
                        pass

            loop.run_until_complete(_generate_audio())
            loop.close()

            return audio_data
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to generate audio data: {str(e)}")
            return []
