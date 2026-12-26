import os
import re
import math
import uuid
import queue
import asyncio
import threading
import traceback

from datetime import datetime
from core.utils import textUtils
from typing import Callable, Any, Optional
from abc import ABC, abstractmethod
from config.logger import setup_logging
from core.utils import opus_encoder_utils
from core.utils import pcm_encoder_utils
from core.utils.tts import MarkdownCleaner, convert_percentage_to_range
from core.utils.output_counter import add_device_output
from core.handle.reportHandle import enqueue_tts_report
from core.handle.sendAudioHandle import sendAudioMessage
from core.utils.util import audio_bytes_to_data_stream, audio_to_data_stream
from core.providers.tts.dto.dto import (
    TTSMessageDTO,
    SentenceType,
    ContentType,
    InterfaceType,
)

TAG = __name__
logger = setup_logging()


class TTSProviderBase(ABC):
    def __init__(self, config, delete_audio_file):
        self.interface_type = InterfaceType.NON_STREAM
        self.conn = None
        self.delete_audio_file = delete_audio_file
        self.audio_file_type = "wav"
        self.output_file = config.get("output_dir", "tmp/")
        self.tts_timeout = float(config.get("tts_timeout", 15))
        if not math.isfinite(self.tts_timeout) or self.tts_timeout <= 0:
            raise ValueError("tts_timeout must be a positive finite number")
        self.tts_text_queue = queue.Queue()
        self.tts_audio_queue = queue.Queue()
        self.tts_audio_first_sentence = True
        self.before_stop_play_files = []
        self.report_on_last = False
        # Mapping from sentence_id to text, so streaming TTS gets the right subtitle
        # text
        self._sentence_text_map = {}
        # Load the replacement words for a single regular expression replacement
        raw_words = config.get("correct_words", [])
        self.correct_words = {}
        for item in raw_words:
            parts = item.split("|", 1)
            if len(parts) == 2:
                self.correct_words[parts[0]] = parts[1]
        # Build the regular expression, longest match first (sorted, escaped, and
        # joined)
        if self.correct_words:
            # Sort by key length in descending order, so short words do not interfere
            # with longer ones
            sorted_keys = sorted(self.correct_words.keys(), key=len, reverse=True)
            pattern_str = "|".join(re.escape(k) for k in sorted_keys)
            self._correct_words_pattern = re.compile(pattern_str)
            # Build the reverse regular expression, which restores the original text
            # from the replaced text returned by the TTS service (for subtitles)
            reverse_map = {v: k for k, v in self.correct_words.items()}
            sorted_reverse_keys = sorted(reverse_map.keys(), key=len, reverse=True)
            reverse_pattern_str = "|".join(re.escape(k) for k in sorted_reverse_keys)
            self._reverse_words_pattern = re.compile(reverse_pattern_str)
            self._reverse_words_map = reverse_map
            # Streaming sliding window: replacement words grouped by first character for
            # fast lookup
            self._words_by_first_char = {}
            for key in sorted_keys:  # Use the keys already sorted by length, so long words match first
                first_char = key[0] if key else ""
                if first_char not in self._words_by_first_char:
                    self._words_by_first_char[first_char] = []
                self._words_by_first_char[first_char].append(key)
        else:
            self._correct_words_pattern = None
            self._reverse_words_pattern = None
            self._reverse_words_map = None

        # Streaming sliding window: text waiting to be matched
        self._pending_prefix = ""
        self.tts_text_buff = []
        self.punctuations = (
            "。",
            "？",
            "?",
            "！",
            "!",
            ".",
            "；",
            ";",
            "：",
        )
        self.first_sentence_punctuations = (
            "，",
            "~",
            "、",
            ",",
            "。",
            "？",
            "?",
            "！",
            "!",
            ".",
            "；",
            ";",
            "：",
        )
        self.processed_chars = 0
        self.is_first_sentence = True

    def generate_filename(self, extension=".wav"):
        return os.path.join(
            self.output_file,
            f"tts-{datetime.now().date()}@{uuid.uuid4().hex}{extension}",
        )

    def is_turn_active(self, sentence_id):
        """Whether the turn is still valid: not interrupted and not replaced by a new
        turn."""
        return not self.conn.client_abort and sentence_id == self.conn.sentence_id

    def opus_handler_for_sentence(self, sentence_id):
        """Capture the source turn. Encoder callbacks must not relabel old audio with
        the shared ID."""
        def handle(opus_data):
            if not self.is_turn_active(sentence_id):
                return
            self.tts_audio_queue.put((SentenceType.MIDDLE, opus_data, None, sentence_id))

        return handle

    def handle_audio_file(self, file_audio: bytes, text):
        self.before_stop_play_files.append((file_audio, text))

    def output_is_opus(self) -> bool:
        return getattr(self.conn, "audio_format", "opus") != "pcm"

    def _new_encoder(self):
        """Create an encoder in the connection's format (replaces the shared
        opus_encoder when separate state is needed)"""
        rate = getattr(self.conn, "sample_rate", 24000)
        if self.output_is_opus():
            return opus_encoder_utils.OpusEncoderUtils(
                sample_rate=rate, channels=1, frame_size_ms=60
            )
        return pcm_encoder_utils.PcmFrameEncoder(
            sample_rate=rate, channels=1, frame_size_ms=60
        )

    def ensure_encoder(self):
        """Return the encoder for the connection's format and sample rate, reused if
        unchanged. The sample rate is conn.sample_rate"""
        rate = getattr(self.conn, "sample_rate", 24000)
        encoder = getattr(self, "opus_encoder", None)
        if (
            encoder is not None
            and isinstance(encoder, pcm_encoder_utils.PcmFrameEncoder)
            == (not self.output_is_opus())
            and encoder.sample_rate == rate
        ):
            return encoder
        self.opus_encoder = self._new_encoder()
        return self.opus_encoder

    def to_tts_stream(self, text, opus_handler: Callable[[bytes], None] = None) -> None:
        self.ensure_encoder()
        # Keep the original text for display and reporting
        original_text = text
        text = MarkdownCleaner.clean_markdown(text)
        # Replace once with a regular expression, to avoid repeated passes and partial
        # matches
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
        max_repeat_time = 5
        if self.delete_audio_file:
            # If the file is to be deleted, convert it directly to audio data
            while max_repeat_time > 0:
                try:
                    audio_bytes = asyncio.run(self.text_to_speak(text, None))
                    if audio_bytes:
                        # Use the original text for display and reporting
                        self.tts_audio_queue.put((SentenceType.FIRST, None, original_text, getattr(self, 'current_sentence_id', None)))
                        audio_bytes_to_data_stream(
                            audio_bytes,
                            file_type=self.audio_file_type,
                            is_opus=self.output_is_opus(),
                            callback=opus_handler,
                            sample_rate=self.conn.sample_rate,
                            opus_encoder=None,
                        )
                        break
                    else:
                        max_repeat_time -= 1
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
            return None
        else:
            tmp_file = self.generate_filename()
            try:
                while not os.path.exists(tmp_file) and max_repeat_time > 0:
                    try:
                        asyncio.run(self.text_to_speak(text, tmp_file))
                    except Exception as e:
                        logger.bind(tag=TAG).warning(
                            f"Speech generation failed (attempt {5 - max_repeat_time + 1}): {original_text}, error: {e}"
                        )
                        # Failed, so delete the file
                        if os.path.exists(tmp_file):
                            os.remove(tmp_file)
                        max_repeat_time -= 1

                if max_repeat_time > 0:
                    logger.bind(tag=TAG).info(
                        f"Speech generated: {original_text}:{tmp_file}, retries: {5 - max_repeat_time}"
                    )
                else:
                    logger.bind(tag=TAG).error(
                        f"Speech generation failed: {original_text}. Check the network and the service"
                    )
                self.tts_audio_queue.put((SentenceType.FIRST, None, original_text, getattr(self, 'current_sentence_id', None)))
                self._process_audio_file_stream(tmp_file, callback=opus_handler)
            except Exception as e:
                logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
                return None
    
    def to_tts(self, text):
        self.ensure_encoder()
        # Keep the original text for logs and display
        original_text = text
        text = MarkdownCleaner.clean_markdown(text)
        if self._correct_words_pattern:
            text = self._correct_words_pattern.sub(lambda m: self.correct_words[m.group(0)], text)
        max_repeat_time = 5
        if self.delete_audio_file:
            # If the file is to be deleted, convert it directly to audio data
            while max_repeat_time > 0:
                try:
                    audio_bytes = asyncio.run(self.text_to_speak(text, None))
                    if audio_bytes:
                        audio_datas = []
                        audio_bytes_to_data_stream(
                            audio_bytes,
                            file_type=self.audio_file_type,
                            is_opus=self.output_is_opus(),
                            callback=lambda data: audio_datas.append(data),
                            sample_rate=self.conn.sample_rate,
                            opus_encoder=None,
                        )
                        return audio_datas
                    else:
                        max_repeat_time -= 1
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
            return None
        else:
            tmp_file = self.generate_filename()
            try:
                while not os.path.exists(tmp_file) and max_repeat_time > 0:
                    try:
                        asyncio.run(self.text_to_speak(text, tmp_file))
                    except Exception as e:
                        logger.bind(tag=TAG).warning(
                            f"Speech generation failed (attempt {5 - max_repeat_time + 1}): {original_text}, error: {e}"
                        )
                        # Failed, so delete the file
                        if os.path.exists(tmp_file):
                            os.remove(tmp_file)
                        max_repeat_time -= 1

                if max_repeat_time > 0:
                    logger.bind(tag=TAG).info(
                        f"Speech generated: {original_text}:{tmp_file}, retries: {5 - max_repeat_time}"
                    )
                else:
                    logger.bind(tag=TAG).error(
                        f"Speech generation failed: {original_text}. Check the network and the service"
                    )

                return tmp_file
            except Exception as e:
                logger.bind(tag=TAG).error(f"Failed to generate TTS file: {e}")
                return None

    @abstractmethod
    async def text_to_speak(self, text, output_file):
        pass

    def audio_to_pcm_data_stream(
        self, audio_file_path, callback: Callable[[Any], Any] = None
    ):
        """Convert an audio file to PCM"""
        return audio_to_data_stream(audio_file_path, is_opus=False, callback=callback, sample_rate=self.conn.sample_rate, opus_encoder=None)

    def audio_to_opus_data_stream(
        self, audio_file_path, callback: Callable[[Any], Any] = None
    ):
        """Convert an audio file to Opus. A new encoder is created each time, so it is
        not shared with the streaming thread"""
        return audio_to_data_stream(audio_file_path, is_opus=True, callback=callback, sample_rate=self.conn.sample_rate)

    def tts_one_sentence(
        self,
        conn,
        content_type,
        content_detail=None,
        content_file=None,
        sentence_id=None,
    ):
        """Send one sentence"""
        if not sentence_id:
            if conn.sentence_id:
                sentence_id = conn.sentence_id
            else:
                sentence_id = str(uuid.uuid4().hex)
                conn.sentence_id = sentence_id
        # Split the text of a single sentence into segments
        segments = re.split(r"([。！？!?；;\n])", content_detail)
        for seg in segments:
            self.tts_text_queue.put(
                TTSMessageDTO(
                    sentence_id=sentence_id,
                    sentence_type=SentenceType.MIDDLE,
                    content_type=content_type,
                    content_detail=seg,
                    content_file=content_file,
                )
            )

    async def open_audio_channels(self, conn):
        self.conn = conn
        # Referenced directly by the bidirectional streaming thread, so create the
        # encoder first
        self.ensure_encoder()

        # TTS consumer thread
        self.tts_priority_thread = threading.Thread(
            target=self.tts_text_priority_thread, daemon=True
        )
        self.tts_priority_thread.start()

        # Audio playback consumer thread
        self.audio_play_priority_thread = threading.Thread(
            target=self._audio_play_priority_thread, daemon=True
        )
        self.audio_play_priority_thread.start()

    def store_tts_text(self, sentence_id, text):
        """Store the text of a sentence_id, so streaming TTS gets the right subtitle
        text

        Args:
            sentence_id: session ID
            text: text to store
        """
        if sentence_id and text:
            self._sentence_text_map[sentence_id] = text
            # Keep only the last 5, to prevent a memory leak
            if len(self._sentence_text_map) > 5:
                oldest = next(iter(self._sentence_text_map))
                del self._sentence_text_map[oldest]

    def get_tts_text(self, sentence_id):
        """Get the text of a sentence_id

        Args:
            sentence_id: session ID

        Returns:
            str: the text, or None if it does not exist
        """
        return self._sentence_text_map.get(sentence_id)

    def clear_tts_text(self, sentence_id):
        """Clear the text of a sentence_id

        Args:
            sentence_id: session ID
        """
        if sentence_id in self._sentence_text_map:
            del self._sentence_text_map[sentence_id]

    def _restore_original_text(self, text):
        if not self._reverse_words_pattern or not text:
            return text
        return self._reverse_words_pattern.sub(
            lambda m: self._reverse_words_map[m.group(0)], text
        )

    # This is the default, non-streaming handling
    # Override it in a subclass for streaming
    def tts_text_priority_thread(self):
        while not self.conn.stop_event.is_set():
            try:
                message = self.tts_text_queue.get(timeout=1)
                if self.conn.client_abort:
                    logger.bind(tag=TAG).info("Interrupted, stopping the TTS text processing thread")
                    continue
                # Filter out old messages: check whether sentence_id matches
                if message.sentence_id != self.conn.sentence_id:
                    continue
                opus_handler = self.opus_handler_for_sentence(message.sentence_id)
                if message.sentence_type == SentenceType.FIRST:
                    self.current_sentence_id = message.sentence_id
                    self.processed_chars = 0
                    self.tts_text_buff = []
                    self.is_first_sentence = True
                    self.tts_audio_first_sentence = True
                    self.before_stop_play_files.clear()
                elif ContentType.TEXT == message.content_type:
                    self.tts_text_buff.append(message.content_detail)
                    while True:
                        segment_text = self._get_segment_text()
                        if not segment_text:
                            break
                        self.to_tts_stream(segment_text, opus_handler=opus_handler)
                elif ContentType.FILE == message.content_type:
                    self._process_remaining_text_stream(opus_handler=opus_handler)
                    tts_file = message.content_file
                    if tts_file and os.path.exists(tts_file):
                        self._process_audio_file_stream(
                            tts_file, callback=opus_handler
                        )
                if message.sentence_type == SentenceType.LAST:
                    self._process_remaining_text_stream(opus_handler=opus_handler)
                    self.tts_audio_queue.put(
                        (message.sentence_type, [], message.content_detail, message.sentence_id)
                    )

            except queue.Empty:
                continue
            except Exception as e:
                logger.bind(tag=TAG).error(
                    f"Failed to process TTS text: {str(e)}, type: {type(e).__name__}, stack: {traceback.format_exc()}"
                )
                continue

    def _audio_play_priority_thread(self):
        # Text and audio list to report
        enqueue_text = None
        enqueue_audio = []
        while not self.conn.stop_event.is_set():
            text = None
            try:
                try:
                    item = self.tts_audio_queue.get(timeout=0.1)
                    if len(item) == 4:
                        sentence_type, audio_datas, text, sentence_id = item
                    else:
                        sentence_type, audio_datas, text = item
                        sentence_id = None
                except queue.Empty:
                    if self.conn.stop_event.is_set():
                        break
                    continue

                if self.conn.client_abort:
                    logger.bind(tag=TAG).debug("Interrupted, skipping the current audio data")
                    enqueue_text, enqueue_audio = None, []
                    continue

                if sentence_id is not None and sentence_id != self.conn.sentence_id:
                    # When dropping leftovers of an old turn, also clear the reporting
                    # buffer, so they do not mix into the next report
                    enqueue_text, enqueue_audio = None, []
                    continue

                # Report when the next text starts or the session ends
                if sentence_type is not SentenceType.MIDDLE:
                    if self.report_on_last:
                        # Accumulation mode: for TTS with a single audio stream
                        # throughout (such as seed-tts-2.0)
                        # FIRST only records the text, audio keeps accumulating, and
                        # everything is reported at LAST
                        if text:
                            enqueue_text = text
                        if sentence_type == SentenceType.LAST:
                            enqueue_tts_report(self.conn, enqueue_text, enqueue_audio)
                            enqueue_audio = []
                            enqueue_text = None
                    else:
                        # Non-accumulation mode: report each sentence separately
                        if enqueue_text is not None:
                            enqueue_tts_report(self.conn, enqueue_text, enqueue_audio)
                        enqueue_audio = []
                        enqueue_text = text

                # Collect the audio data to report
                if isinstance(audio_datas, bytes):
                    enqueue_audio.append(audio_datas)

                # Send the audio
                future = asyncio.run_coroutine_threadsafe(
                    sendAudioMessage(self.conn, sentence_type, audio_datas, text, sentence_id),
                    self.conn.loop,
                )
                future.result()

                # Record the output and report it
                if self.conn.max_output_size > 0 and text:
                    add_device_output(self.conn.headers.get("device-id"), len(text))

            except Exception as e:
                logger.bind(tag=TAG).error(f"audio_play_priority_thread: {text} {e}")

    async def start_session(self, session_id):
        pass

    async def finish_session(self, session_id):
        pass

    async def close(self):
        """Clean up resources"""
        self._sentence_text_map.clear()
        if hasattr(self, "ws") and self.ws:
            await self.ws.close()

    # Right quotation marks and brackets, and their matching left ones
    _QUOTE_PAIRS = (
        ("「", "」"),
        ("『", "』"),
        ("“", "”"),
        ('"', '"'),
        ("（", "）"),
        ("《", "》"),
        ("«", "»"),
        ("„", "“"),
        ("【", "】"),
        ("〈", "〉"),
        ("［", "］"),
        ("[", "]"),
    )
    # Note: “ (U+201C) has two meanings: an opening quotation mark in Chinese (matching
    # ”), and a closing one in German „…“. When they conflict, counting cannot handle
    # both, so German sentences are split conservatively, by moving on whenever the
    # marks are unbalanced (flush handles the rest).
    _CLOSERS = '」』”》）"»“】〉］]'
    _QUOTE_CHARS = "".join(ch for pair in _QUOTE_PAIRS for ch in pair)
    # Separators inside numbers do not end a sentence: the comma in 1,280 / 1，280 and
    # the colon in 15：30.
    _NUMERIC_COMMAS = frozenset(",，")
    _NUMERIC_COLONS = frozenset("：")
    # A period after one of these does not end a sentence
    _ABBREVIATIONS = frozenset(
        ("mr", "mrs", "ms", "dr", "prof", "st", "vs", "no", "approx", "jr", "sr")
    )

    @classmethod
    def _is_numeric_separator(cls, text: str, index: int) -> bool:
        """Commas and colons inside numbers are not sentence breaks.

        Thousands separators (1,280 and 1，280) and times (15：30) must stay in one
        segment for TTS.
        If a separator directly follows a digit and the next character has not arrived
        yet, do not split either, so streaming does not cut 1,280 into "1". Once the
        next character arrives, only a digit confirms that it is a number separator.
        """
        if index <= 0 or not text[index - 1].isdigit():
            return False
        ch = text[index]
        if ch not in cls._NUMERIC_COMMAS and ch not in cls._NUMERIC_COLONS:
            return False
        return index + 1 >= len(text) or text[index + 1].isdigit()

    @classmethod
    def _is_inner_period(cls, text: str, index: int) -> bool:
        """Whether an English period does not end a sentence, as in 3.5, example.com,
        "Dr. Smith", "U.S. team", or the list number "1.".

        A period ends a sentence only if whitespace follows, possibly after a closing
        quotation mark or bracket. If the next character has not arrived yet, wait.
        """
        if text[index] != ".":
            return False
        end = index + 1
        while end < len(text) and text[end] in cls._CLOSERS:
            end += 1
        if end >= len(text) or not text[end].isspace():
            return True
        words = text[:index].split()
        word = words[-1].lstrip("(\"'“‘[") if words else ""
        if word.isdigit():
            return len(words) == 1
        return (
            word.lower() in cls._ABBREVIATIONS
            or (len(word) == 1 and word.isalpha() and word != "I")
            or re.fullmatch(r"(?:[A-Za-z]\.)+[A-Za-z]", word) is not None
        )

    @classmethod
    def _is_inner_punctuation(cls, text: str, index: int) -> bool:
        """Punctuation that belongs to a number, name, or abbreviation, not a sentence
        break."""
        return cls._is_numeric_separator(text, index) or cls._is_inner_period(
            text, index
        )

    @classmethod
    def _quote_safe_cut(cls, text: str, pos: int, punctuations) -> int:
        """Avoid splitting inside quotation marks (such as 「わぁ！」って / “好！”他说).

        Take the right quotation marks and end punctuation right after the candidate
        position along. If the candidate is inside an open quotation, or the sentence
        continues after the right quotation mark, move on to the next punctuation mark.
        If none is safe, return -1 and wait for more text.
        """
        if not any(ch in cls._QUOTE_CHARS for ch in text):
            # The text has no quotation marks or brackets: there is no open quotation
            # and no right mark to take along, so the candidate is always safe
            return pos
        candidates = [pos] + [
            i
            for i, ch in enumerate(text)
            if i > pos and ch in punctuations and not cls._is_inner_punctuation(text, i)
        ]
        for candidate in candidates:
            end = candidate + 1
            carried_closer = False
            while end < len(text) and (
                text[end] in cls._CLOSERS or text[end] in punctuations
            ):
                if text[end] in cls._CLOSERS:
                    carried_closer = True
                end += 1
            segment = text[:end]
            # Quotation marks with different left and right forms (「」 and so on) are
            # checked by comparing counts. Marks with the same form on both sides (")
            # are checked by parity
            balanced = True
            for opener, closer in cls._QUOTE_PAIRS:
                n_open = segment.count(opener)
                if opener == closer:
                    if n_open % 2:
                        balanced = False
                        break
                elif n_open > segment.count(closer):
                    balanced = False
                    break
            if not balanced:
                continue
            if carried_closer and (end == len(text) or not text[end].isspace()):
                # The sentence continues after the right quotation mark (「…」って, “…”他说),
                # or what follows is not visible yet
                continue
            return end - 1
        return -1

    def _get_segment_text(self) -> Optional[str]:
        # Merge all current text and process the part not yet split
        full_text = "".join(self.tts_text_buff)
        current_text = full_text[self.processed_chars :]  # Start from the unprocessed position

        # Choose the punctuation set depending on whether this is the first sentence
        punctuations_to_use = (
            self.first_sentence_punctuations
            if self.is_first_sentence
            else self.punctuations
        )

        # Split at the earliest valid sentence end
        first_punct_pos = -1
        for i, ch in enumerate(current_text):
            if ch in punctuations_to_use and not self._is_inner_punctuation(
                current_text, i
            ):
                first_punct_pos = i
                break

        cut_pos = -1
        if first_punct_pos != -1:
            cut_pos = self._quote_safe_cut(
                current_text, first_punct_pos, punctuations_to_use
            )
        if cut_pos != -1:
            segment_text_raw = current_text[: cut_pos + 1]
            segment_text = textUtils.get_string_no_punctuation_or_emoji(
                segment_text_raw
            )
            self.processed_chars += len(segment_text_raw)  # Update the processed position

            # For the first sentence, set the flag to False after the first comma is
            # found
            if self.is_first_sentence:
                self.is_first_sentence = False

            return segment_text
        else:
            return None

    def _process_audio_file_stream(
        self, tts_file, callback: Callable[[Any], Any]
    ) -> None:
        """Process an audio file and convert it to the given format

        Args:
            tts_file: audio file path
            callback: file handler
        """
        if tts_file.endswith(".p3"):
            # .p3 contains 16k/60ms Opus frames
            with open(tts_file, "rb") as f:
                audio_bytes_to_data_stream(
                    f.read(),
                    file_type="p3",
                    is_opus=self.output_is_opus(),
                    callback=callback,
                    sample_rate=self.conn.sample_rate,
                )
        elif not self.output_is_opus():
            self.audio_to_pcm_data_stream(tts_file, callback=callback)
        else:
            self.audio_to_opus_data_stream(tts_file, callback=callback)

        if (
            self.delete_audio_file
            and tts_file is not None
            and os.path.exists(tts_file)
            and tts_file.startswith(self.output_file)
        ):
            os.remove(tts_file)

    def _process_before_stop_play_files(self, sentence_id=None):
        sentence_id = sentence_id or getattr(self, 'current_sentence_id', None)
        if sentence_id is not None and not self.is_turn_active(sentence_id):
            # Clear expired files waiting to play as well, or they would be played in
            # the next turn with the new turn ID
            self.before_stop_play_files.clear()
            return
        for audio_datas, text in self.before_stop_play_files:
            self.tts_audio_queue.put((SentenceType.MIDDLE, audio_datas, text, sentence_id))
        self.before_stop_play_files.clear()
        self.tts_audio_queue.put((SentenceType.LAST, [], None, sentence_id))

    def _process_remaining_text_stream(
        self, opus_handler: Callable[[bytes], None] = None
    ):
        """Process the remaining text and generate speech

        Returns:
            bool: whether the text was processed
        """
        full_text = "".join(self.tts_text_buff)
        remaining_text = full_text[self.processed_chars :]
        if remaining_text:
            segment_text = textUtils.get_string_no_punctuation_or_emoji(remaining_text)
            if segment_text:
                self.to_tts_stream(segment_text, opus_handler=opus_handler)
                # Only remaining_text was consumed, so move the cursor to the end of the
                # buffered text
                self.processed_chars += len(remaining_text)
                return True
        return False

    def _apply_percentage_params(self, config):
        """Apply percentage parameters in bulk from the subclass's TTS_PARAM_CONFIG"""
        for config_key, attr_name, min_val, max_val, base_val, transform in self.TTS_PARAM_CONFIG:
            if config_key in config:
                val = convert_percentage_to_range(config[config_key], min_val, max_val, base_val)
                setattr(self, attr_name, transform(val) if transform else val)

    def _match_stream_text(self, text):
        """Sliding window matching for streaming text, for replacement words that span
        chunks

        Args:
            text: input text segment

        Returns:
            tuple: (list of confirmed text, remaining prefix still to match)
        """
        if not self.correct_words or not text:
            return [text] if text else [], ""

        result = []
        pending = self._pending_prefix
        i = 0

        while i < len(text):
            char = text[i]

            # Try: does pending + the current character match a replacement word?
            test_text = pending + char

            matched = False
            # Go through the possible replacement words
            candidates = self._words_by_first_char.get(pending[0], []) if pending else self._words_by_first_char.get(char, [])
            for key in candidates:
                if test_text == key:
                    # Complete match: replace it and send
                    result.append(self.correct_words[key])
                    pending = ""
                    matched = True
                    break
                elif key.startswith(test_text):
                    # A prefix of a replacement word: keep waiting
                    pending = test_text
                    matched = True
                    break

            if matched:
                i += 1
                continue

            # No longer word matches, so the content of pending can be sent
            if pending:
                result.append(pending)
                pending = ""

            # Check whether the current character starts a replacement word
            if char in self._words_by_first_char:
                pending = char
            else:
                result.append(char)

            i += 1

        return result, pending

    def reset_stream_state(self):
        """Reset the streaming state at the start of a session"""
        self._pending_prefix = ""
        # Clear leftover PCM in the encoder that does not fill a frame
        if getattr(self, "opus_encoder", None):
            self.opus_encoder.reset_state()
