import os
import time
import queue
import audioop
import aiohttp
import asyncio
import requests
import traceback
from config.logger import setup_logging
from core.utils.tts import MarkdownCleaner
from core.providers.tts.base import TTSProviderBase
from core.utils import textUtils
from core.providers.tts.dto.dto import SentenceType, ContentType, InterfaceType

TAG = __name__
logger = setup_logging()


class TTSProvider(TTSProviderBase):
    def __init__(self, config, delete_audio_file):
        super().__init__(config, delete_audio_file)
        self.interface_type = InterfaceType.SINGLE_STREAM
        self.voice = config.get("voice", "xiao_he")
        if config.get("private_voice"):
            self.voice = config.get("private_voice")
        else:
            self.voice = config.get("voice", "xiao_he")
        self.api_url = config.get("api_url", "http://8.138.114.124:11996/tts")
        self.audio_format = "pcm"
        self.before_stop_play_files = []

        # PCM buffer
        self.pcm_buffer = bytearray()
        # Resampling leftovers and ratecv state
        self._resample_state = (b"", None)

    def _resample_to_conn(self, pcm: bytes, state):
        """The API always returns 24k, so resample to conn.sample_rate. Returns (data,
        new state)"""
        rate = getattr(self.conn, "sample_rate", 24000)
        if rate == 24000:
            return pcm, state
        pending, rstate = state
        data = pending + pcm
        data, pending = data[: len(data) // 2 * 2], data[len(data) // 2 * 2 :]
        data, rstate = audioop.ratecv(data, 2, 1, 24000, rate, rstate)
        return data, (pending, rstate)

    def tts_text_priority_thread(self):
        """Streaming text processing thread"""
        while not self.conn.stop_event.is_set():
            try:
                message = self.tts_text_queue.get(timeout=1)

                if self.conn.client_abort:
                    logger.bind(tag=TAG).info("Interrupted, stopping the TTS text processing thread")
                    continue

                # Filter out leftover text of old turns, and record the source turn as a
                # label for callbacks
                if message.sentence_id != self.conn.sentence_id:
                    continue
                self.current_sentence_id = message.sentence_id

                if message.sentence_type == SentenceType.FIRST:
                    # Initialize parameters, and clear the encoder's partial frame and
                    # prefixes that span chunks
                    self.reset_stream_state()
                    self.processed_chars = 0
                    self.tts_text_buff = []
                    self.before_stop_play_files.clear()
                elif ContentType.TEXT == message.content_type:
                    self.tts_text_buff.append(message.content_detail)
                    while True:
                        segment_text = self._get_segment_text()
                        if not segment_text:
                            break
                        self.to_tts_single_stream(segment_text)

                elif ContentType.FILE == message.content_type:
                    logger.bind(tag=TAG).info(
                        f"Added an audio file to the playback list: {message.content_file}"
                    )
                    if message.content_file and os.path.exists(message.content_file):
                        # Process the file audio data first
                        self._process_audio_file_stream(message.content_file, callback=lambda audio_data: self.handle_audio_file(audio_data, message.content_detail))

                if message.sentence_type == SentenceType.LAST:
                    # Process the remaining text
                    self._process_remaining_text_stream(True)

            except queue.Empty:
                continue
            except Exception as e:
                logger.bind(tag=TAG).error(
                    f"Failed to process TTS text: {str(e)}, type: {type(e).__name__}, stack: {traceback.format_exc()}"
                )

    def _process_remaining_text_stream(self, is_last=False):
        """Process the remaining text and generate speech
        Returns:
            bool: whether the text was processed
        """
        turn_id = getattr(self, "current_sentence_id", None)
        full_text = "".join(self.tts_text_buff)
        remaining_text = full_text[self.processed_chars :]
        if remaining_text:
            segment_text = textUtils.get_string_no_punctuation_or_emoji(remaining_text)
            if segment_text:
                self.to_tts_single_stream(segment_text, is_last)
                # Only remaining_text was consumed, so move the cursor to the end of the
                # buffered text
                self.processed_chars += len(remaining_text)
            else:
                self._process_before_stop_play_files(turn_id)
        else:
            self._process_before_stop_play_files(turn_id)

    def to_tts_single_stream(self, text, is_last=False):
        try:
            max_repeat_time = 5
            original_text = text
            text = MarkdownCleaner.clean_markdown(text)
            if self._correct_words_pattern:
                text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
            try:
                asyncio.run(self.text_to_speak(text, is_last))
            except Exception as e:
                logger.bind(tag=TAG).warning(
                    f"Speech generation failed (attempt {5 - max_repeat_time + 1}): {original_text}, error: {e}"
                )
                max_repeat_time -= 1

            if max_repeat_time > 0:
                logger.bind(tag=TAG).info(
                    f"Speech generated: {original_text}, retries: {5 - max_repeat_time}"
                )
            else:
                logger.bind(tag=TAG).error(
                    f"Speech generation failed: {original_text}. Check the network and the service"
                )
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
        finally:
            return None

    async def text_to_speak(self, text, is_last):
        """Process TTS audio as a stream, pushing the audio list once per sentence"""
        self.ensure_encoder()
        payload = {"text": text, "character": self.voice}

        turn_id = getattr(self, "current_sentence_id", None)
        handler = self.opus_handler_for_sentence(turn_id)

        frame_bytes = int(
            self.opus_encoder.sample_rate
            * self.opus_encoder.channels  # 1
            * self.opus_encoder.frame_size_ms
            / 1000
            * 2
        )  # 16-bit = 2 bytes
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.api_url, json=payload, timeout=self.tts_timeout
                ) as resp:

                    if resp.status != 200:
                        logger.bind(tag=TAG).error(
                            f"TTS request failed: {resp.status}, {await resp.text()}"
                        )
                        self.tts_audio_queue.put((SentenceType.LAST, [], None, turn_id))
                        return

                    self.pcm_buffer.clear()
                    self._resample_state = (b"", None)
                    self.tts_audio_queue.put((SentenceType.FIRST, [], text, turn_id))

                    # Process the audio stream
                    async for chunk in resp.content.iter_any():
                        # Exit on an interruption or new turn, and release the HTTP
                        # stream
                        if not self.is_turn_active(turn_id):
                            return
                        data = chunk[0] if isinstance(chunk, (list, tuple)) else chunk
                        if not data:
                            continue

                        data, self._resample_state = self._resample_to_conn(
                            data, self._resample_state
                        )
                        self.pcm_buffer.extend(data)

                        while len(self.pcm_buffer) >= frame_bytes:
                            frame = bytes(self.pcm_buffer[:frame_bytes])
                            del self.pcm_buffer[:frame_bytes]

                            self.opus_encoder.encode_pcm_to_opus_stream(
                                frame,
                                end_of_stream=False,
                                callback=handler
                            )

                    # Flush the data that does not fill a frame
                    if self.pcm_buffer:
                        self.opus_encoder.encode_pcm_to_opus_stream(
                            bytes(self.pcm_buffer),
                            end_of_stream=True,
                            callback=handler
                        )
                        self.pcm_buffer.clear()

                    # If this is the last segment, signal that all audio has been
                    # received
                    if is_last:
                        self._process_before_stop_play_files(turn_id)

        except Exception as e:
            logger.bind(tag=TAG).error(f"TTS request error: {e}")
            self.tts_audio_queue.put((SentenceType.LAST, [], None, turn_id))

    async def close(self):
        """Clean up resources"""
        await super().close()
        if hasattr(self, "opus_encoder"):
            self.opus_encoder.close()

    def to_tts(self, text: str) -> list:
        """Non-streaming TTS, for testing and saving audio files
        Args:
            text: text to convert
        Returns:
            list: audio data in frames of the connection's format (Opus frames or raw
            PCM frames)
        """
        start_time = time.time()
        text = MarkdownCleaner.clean_markdown(text)
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)

        payload = {"text": text, "character": self.voice}

        try:
            with requests.post(
                self.api_url, json=payload, timeout=self.tts_timeout
            ) as response:
                if response.status_code != 200:
                    logger.bind(tag=TAG).error(
                        f"TTS request failed: {response.status_code}, {response.text}"
                    )
                    return []

                logger.info(f"TTS request succeeded: {text}, took: {time.time() - start_time}s")

                # Separate encoder and resampling state
                encoder = self._new_encoder()
                opus_datas = []
                pcm_data, _ = self._resample_to_conn(response.content, (b"", None))

                # Compute the number of bytes per frame
                frame_bytes = int(
                    encoder.sample_rate
                    * encoder.channels
                    * encoder.frame_size_ms
                    / 1000
                    * 2
                )

                # Process the PCM data frame by frame
                for i in range(0, len(pcm_data), frame_bytes):
                    frame = pcm_data[i : i + frame_bytes]
                    if len(frame) < frame_bytes:
                        # The last frame may be short, so pad it with zeros
                        frame = frame + b"\x00" * (frame_bytes - len(frame))

                    encoder.encode_pcm_to_opus_stream(
                        frame,
                        end_of_stream=(i + frame_bytes >= len(pcm_data)),
                        callback=lambda opus: opus_datas.append(opus)
                    )

                return opus_datas

        except Exception as e:
            logger.bind(tag=TAG).error(f"TTS request error: {e}")
            return []
