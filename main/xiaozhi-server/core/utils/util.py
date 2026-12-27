import re
import os
import json
import copy
import wave
import struct
import socket
import sys
import asyncio
import threading
import requests
from urllib.parse import urlparse
import subprocess
import numpy as np
import opuslib_next
from io import BytesIO
from contextlib import contextmanager
from config.placeholder import is_placeholder
from core.utils.pcm_encoder_utils import PcmFrameEncoder
from pydub import AudioSegment
from typing import Callable, Any, List

TAG = __name__


# Work around reduced ffmpeg/ffprobe builds that IDEs (such as Trae CN) put on the PATH:
# during the call, prepend the bin directory next to the Python interpreter to PATH, so
# pydub.utils.which() finds the complete build of the conda env first. The original PATH
# is restored afterwards, so nothing global changes after import.
# Set the environment variable XIAOZHI_PYDUB_OVERRIDE_FFMPEG=0 to turn this off.
#
# Reference count + lock: when several threads enter and leave the with block
# concurrently, only the first one records the original PATH and changes it, and it is
# restored when ref_count reaches zero. This way, saves and restores out of order cannot
# leave the bin prefix behind, and threads cannot override each other's try/finally.
_ffmpeg_path_lock = threading.Lock()
_ffmpeg_ref_count = 0
_ffmpeg_original_path: str | None = None


@contextmanager
def _ffmpeg_path_override():
    if os.environ.get("XIAOZHI_PYDUB_OVERRIDE_FFMPEG", "1") != "1":
        yield
        return
    bin_dir = os.path.dirname(sys.executable)
    ffprobe = os.path.join(bin_dir, "ffprobe")
    ffmpeg = os.path.join(bin_dir, "ffmpeg")
    if not (os.path.isfile(ffprobe) or os.path.isfile(ffmpeg)):
        yield
        return

    global _ffmpeg_ref_count, _ffmpeg_original_path
    with _ffmpeg_path_lock:
        if _ffmpeg_ref_count == 0:
            _ffmpeg_original_path = os.environ.get("PATH", "")
            os.environ["PATH"] = bin_dir + os.pathsep + _ffmpeg_original_path
        _ffmpeg_ref_count += 1
    try:
        yield
    finally:
        with _ffmpeg_path_lock:
            _ffmpeg_ref_count -= 1
            if _ffmpeg_ref_count == 0 and _ffmpeg_original_path is not None:
                os.environ["PATH"] = _ffmpeg_original_path
                _ffmpeg_original_path = None


# Delegates to util.ffmpeg_path_override, so callers need just one line after importing
# util
ffmpeg_path_override = _ffmpeg_path_override


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Connect to Google's DNS servers
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception as e:
        return "127.0.0.1"


def is_private_ip(ip_addr):
    """
    Check if an IP address is a private IP address (compatible with IPv4 and IPv6).

    @param {string} ip_addr - The IP address to check.
    @return {bool} True if the IP address is private, False otherwise.
    """
    try:
        # Validate IPv4 or IPv6 address format
        if not re.match(
            r"^(\d{1,3}\.){3}\d{1,3}$|^([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}$", ip_addr
        ):
            return False  # Invalid IP address format

        # IPv4 private address ranges
        if "." in ip_addr:  # IPv4 address
            ip_parts = list(map(int, ip_addr.split(".")))
            if ip_parts[0] == 10:
                return True  # 10.0.0.0/8 range
            elif ip_parts[0] == 172 and 16 <= ip_parts[1] <= 31:
                return True  # 172.16.0.0/12 range
            elif ip_parts[0] == 192 and ip_parts[1] == 168:
                return True  # 192.168.0.0/16 range
            elif ip_addr == "127.0.0.1":
                return True  # Loopback address
            elif ip_parts[0] == 169 and ip_parts[1] == 254:
                return True  # Link-local address 169.254.0.0/16
            else:
                return False  # Not a private IPv4 address
        else:  # IPv6 address
            ip_addr = ip_addr.lower()
            if ip_addr.startswith("fc00:") or ip_addr.startswith("fd00:"):
                return True  # Unique Local Addresses (FC00::/7)
            elif ip_addr == "::1":
                return True  # Loopback address
            elif ip_addr.startswith("fe80:"):
                return True  # Link-local unicast addresses (FE80::/10)
            else:
                return False  # Not a private IPv6 address

    except (ValueError, IndexError):
        return False  # IP address format error or insufficient segments


def get_ip_info(ip_addr, logger):
    try:
        # Import the global cache manager
        from core.utils.cache.manager import cache_manager, CacheType

        # Try the cache first
        cached_ip_info = cache_manager.get(CacheType.IP_INFO, ip_addr)
        if cached_ip_info is not None:
            return cached_ip_info

        # Not cached, so call the API
        if is_private_ip(ip_addr):
            ip_addr = ""
        url = f"https://whois.pconline.com.cn/ipJson.jsp?json=true&ip={ip_addr}"
        resp = requests.get(url, timeout=5).json()
        ip_info = {"city": resp.get("city")}

        # Store it in the cache
        cache_manager.set(CacheType.IP_INFO, ip_addr, ip_info)
        return ip_info
    except Exception as e:
        logger.bind(tag=TAG).error(f"Error getting client ip info: {e}")
        return {}


def write_json_file(file_path, data):
    """Write data to a JSON file"""
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def remove_punctuation_and_length(text):
    # Unicode ranges of full-width and half-width symbols
    full_width_punctuations = (
        "！＂＃＄％＆＇（）＊＋，－。／：；＜＝＞？＠［＼］＾＿｀｛｜｝～"
    )
    half_width_punctuations = r'!"#$%&\'()*+,-./:;<=>?@[\]^_`{|}~'
    space = " "  # Half-width space
    full_width_space = "　"  # Full-width space

    # Remove full-width and half-width symbols and spaces
    result = "".join(
        [
            char
            for char in text
            if char not in full_width_punctuations
            and char not in half_width_punctuations
            and char not in space
            and char not in full_width_space
        ]
    )

    if result == "Yeah":
        return 0, ""
    return len(result), result


def is_openai_api(config) -> bool:
    """Return True if the selected LLM is OpenAI itself, not a compatible service."""
    llm_type, url = _selected_llm(config)
    return llm_type == "openai" and is_openai_url(url)


def _selected_llm(config):
    """Return (type, address) of the selected LLM."""
    name = (config.get("selected_module") or {}).get("LLM")
    llm = (config.get("LLM") or {}).get(name) or {}
    return llm.get("type") or name, llm.get("base_url") or llm.get("url")


def is_gemini_api(config) -> bool:
    """Return True if the selected LLM is Google Gemini."""
    llm_type, url = _selected_llm(config)
    if llm_type == "gemini":
        return True
    # Gemini also has an OpenAI-compatible address
    return llm_type == "openai" and (
        urlparse(str(url or "")).hostname == "generativelanguage.googleapis.com"
    )


def avoids_third_parties(config) -> bool:
    """Return True if only the LLM may get data about the user.

    With OpenAI and Gemini, the server does not send the IP address or location of the
    device to the lookup and weather services.
    """
    return is_openai_api(config) or is_gemini_api(config)


def is_openai_url(url) -> bool:
    """Return True if url is the address of OpenAI itself, not a compatible service."""
    if not url:
        return True  # The openai package uses api.openai.com by default
    host = urlparse(str(url)).hostname or ""
    # Regional addresses look like eu.api.openai.com
    return host == "api.openai.com" or host.endswith(".api.openai.com")


def uses_openai_search(config) -> bool:
    """Return True if questions about current things go to OpenAI's built-in search.

    On by default for OpenAI. Turned off with web_search: false in the LLM settings.
    """
    if not is_openai_api(config):
        return False
    llm = config["LLM"][config["selected_module"]["LLM"]]
    # The console saves the setting as text, and as "" if it was never set
    value = str(llm.get("web_search", "")).strip().lower()
    return value not in ("false", "0", "no", "off")


def get_location_setting(config, key) -> str:
    """Return location.<key> (city or timezone), or "" if it is not set.

    The console cannot save an empty parameter, so "null" also means not set.
    """
    value = str((config.get("location") or {}).get(key) or "").strip()
    return "" if value.lower() == "null" else value


def matches_phrase(text, phrases) -> bool:
    """Return True if text is one of phrases, ignoring case, spaces, and punctuation.

    Speech recognition returns "Hello, Xiaozhi." for the wake word "Hello Xiaozhi",
    so both sides are normalized before comparing.
    """

    def normalize(value):
        return remove_punctuation_and_length(str(value))[1].casefold()

    target = normalize(text)
    return bool(target) and any(normalize(p) == target for p in phrases or [])


def check_model_key(modelType, modelKey):
    """Check whether the API key is still the placeholder it shipped with.

    modelKey may be None or empty: the configuration sent by the console may not have an
    api_key field (local LLM setups often leave it empty too). An ``in`` check on None
    would raise a TypeError and turn the simple error "not configured" into a crash
    while creating the provider.
    """
    if not modelKey:
        return f"Configuration error: the API key of {modelType} is not set"
    if is_placeholder(modelKey):
        return f"Configuration error: the API key of {modelType} is not set, current value: {modelKey}"
    return None


def parse_string_to_list(value, separator=";"):
    """
    Convert an input value to a list
    Args:
        value: input value, which can be None, a string, or a list
        separator: separator, a semicolon by default
    Returns:
        list: the resulting list
    """
    if value is None or value == "":
        return []
    elif isinstance(value, str):
        return [item.strip() for item in value.split(separator) if item.strip()]
    elif isinstance(value, list):
        return value
    return []


def check_ffmpeg_installed() -> bool:
    """
    Check whether ffmpeg is installed correctly and can run.

    Returns:
        bool: True if ffmpeg works, otherwise raises ValueError.

    Raises:
        ValueError: raised with a detailed message if ffmpeg is not installed or
        dependencies are missing.
    """
    try:
        # Try to run ffmpeg
        result = subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,  # A non-zero exit code raises CalledProcessError
        )

        output = (result.stdout + result.stderr).lower()
        if "ffmpeg version" in output:
            return True

        # Missing version information also counts as an error
        raise ValueError("No valid ffmpeg version output was detected.")

    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        # Extract the error output
        stderr_output = ""
        if isinstance(e, subprocess.CalledProcessError):
            stderr_output = (e.stderr or "").strip()
        else:
            stderr_output = str(e).strip()

        # Build the basic error message
        error_msg = [
            "❌ ffmpeg cannot run correctly.\n",
            "We suggest that you:",
            "1. Make sure the conda environment is activated.",
            "2. See the installation docs for how to install ffmpeg in the conda environment.\n",
        ]

        # 🎯 Add hints for specific errors
        if "libiconv.so.2" in stderr_output:
            error_msg.append("⚠️ Missing library: libiconv.so.2")
            error_msg.append("To fix it, run this in the current conda environment:")
            error_msg.append("   conda install -c conda-forge libiconv\n")
        elif (
            "no such file or directory" in stderr_output
            and "ffmpeg" in stderr_output.lower()
        ):
            error_msg.append("⚠️ No ffmpeg executable was found on this system.")
            error_msg.append("To fix it, run this in the current conda environment:")
            error_msg.append("   conda install -c conda-forge ffmpeg\n")
        else:
            error_msg.append("Error details:")
            error_msg.append(stderr_output or "Unknown error.")

        # Raise an exception with the details
        raise ValueError("\n".join(error_msg)) from e


def extract_json_from_string(input_string):
    """Extract the JSON part of a string"""
    pattern = r"(\{.*\})"
    match = re.search(pattern, input_string, re.DOTALL)  # Add re.DOTALL
    if match:
        return match.group(1)  # Return the extracted JSON string
    return None


def audio_to_data_stream(
    audio_file_path, is_opus=True, callback: Callable[[Any], Any] = None, sample_rate=16000, opus_encoder=None
) -> None:
    with _ffmpeg_path_override():
        _audio_to_data_stream_inner(
            audio_file_path, is_opus, callback, sample_rate, opus_encoder
        )


def _audio_to_data_stream_inner(
    audio_file_path, is_opus, callback, sample_rate, opus_encoder
):
    file_type = os.path.splitext(audio_file_path)[1]
    if file_type:
        file_type = file_type.lstrip(".")
    # -nostdin: keeps ffmpeg from blocking on stdin
    audio = AudioSegment.from_file(
        audio_file_path, format=file_type, parameters=["-nostdin"]
    )
    audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)
    pcm_to_data_stream(audio.raw_data, is_opus, callback, sample_rate, opus_encoder)


async def audio_to_data(
    audio_file_path: str,
    is_opus: bool = True,
    use_cache: bool = True,
    sample_rate: int = 16000,
) -> list[bytes]:
    """
    Convert an audio file to a list of Opus/PCM frames
    Args:
        audio_file_path: audio file path
        is_opus: whether to encode to Opus
        use_cache: whether to use the cache
        sample_rate: output sample rate (must match conn.sample_rate for PCM downlink)
    """
    from core.utils.cache.manager import cache_manager
    from core.utils.cache.config import CacheType

    # The cache key includes mtime and the format/sample rate
    try:
        mtime = os.path.getmtime(audio_file_path)
        cache_key = f"{audio_file_path}:{mtime}:{is_opus}:{sample_rate}"
    except OSError:
        cache_key = f"{audio_file_path}:{is_opus}:{sample_rate}"

    # Try to get the result from the cache
    if use_cache:
        cached_result = cache_manager.get(CacheType.AUDIO_DATA, cache_key)
        if cached_result is not None:
            return cached_result

    def _sync_audio_to_data():
        # Get the file extension
        file_type = os.path.splitext(audio_file_path)[1]
        if file_type:
            file_type = file_type.lstrip(".")
        # Read the audio file. -nostdin: do not read from standard input, or FFmpeg
        # would block
        with _ffmpeg_path_override():
            audio = AudioSegment.from_file(
                audio_file_path, format=file_type, parameters=["-nostdin"]
            )

        # Convert to mono, the target sample rate, and 16-bit little-endian
        audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)

        # Get the raw PCM data (16-bit little-endian)
        raw_data = audio.raw_data

        # No encoder is created in PCM mode
        encoder = None
        if is_opus:
            encoder = opuslib_next.Encoder(
                sample_rate, 1, opuslib_next.APPLICATION_AUDIO
            )

        # Encoding parameters
        frame_duration = 60  # 60ms per frame
        frame_size = int(sample_rate * frame_duration / 1000)  # Samples per frame

        datas = []
        # Process all audio data frame by frame (the last frame may be padded with
        # zeros)
        for i in range(0, len(raw_data), frame_size * 2):  # 16bit=2bytes/sample
            # Get the binary data of the current frame
            chunk = raw_data[i : i + frame_size * 2]

            # Pad the last frame with zeros if it is short
            if len(chunk) < frame_size * 2:
                chunk += b"\x00" * (frame_size * 2 - len(chunk))

            if is_opus:
                # Convert to a numpy array
                np_frame = np.frombuffer(chunk, dtype=np.int16)
                # Encode to Opus
                frame_data = encoder.encode(np_frame.tobytes(), frame_size)
            else:
                frame_data = chunk if isinstance(chunk, bytes) else bytes(chunk)

            datas.append(frame_data)

        return datas

    loop = asyncio.get_running_loop()
    # Run the synchronous audio processing in a separate thread
    result = await loop.run_in_executor(None, _sync_audio_to_data)

    # Store the result in the cache with the configured TTL (10 minutes)
    if use_cache:
        cache_manager.set(CacheType.AUDIO_DATA, cache_key, result)

    return result


async def audio_to_conn_data(conn, audio_file_path: str, use_cache: bool = True) -> list[bytes]:
    """Output frames in the connection's format: 16k Opus packets for opus clients, a
    raw stream at conn.sample_rate for pcm clients"""
    is_opus = getattr(conn, "audio_format", "opus") != "pcm"
    return await audio_to_data(
        audio_file_path,
        is_opus=is_opus,
        use_cache=use_cache,
        sample_rate=16000 if is_opus else getattr(conn, "sample_rate", 24000),
    )


def audio_bytes_to_data_stream(
    audio_bytes, file_type, is_opus, callback: Callable[[Any], Any], sample_rate=16000, opus_encoder=None
) -> None:
    """
    Convert binary audio data directly to opus/pcm. Supports wav, mp3, and p3
    """
    if file_type == "p3":
        # p3 container: per frame [1B type, 1B reserved, 2B length] + 16k/60ms Opus data
        opus_datas = []
        f = BytesIO(audio_bytes)
        while True:
            header = f.read(4)
            if not header:
                break
            _, _, data_len = struct.unpack(">BBH", header)
            packet = f.read(data_len)
            if len(packet) != data_len:
                raise ValueError(f"The p3 data length does not match: {len(packet)} != {data_len}")
            opus_datas.append(packet)
        # Only 16k opus clients can receive it unchanged. For others, decode at 16k and
        # re-encode at the connection's sample rate
        if is_opus and sample_rate == 16000:
            for packet in opus_datas:
                callback(packet)
            return
        # Decode at 16k → resample → re-encode in the connection's format
        decoder = opuslib_next.Decoder(16000, 1)
        pcm_data = b"".join(decoder.decode(packet, 960) for packet in opus_datas)
        if sample_rate != 16000:
            pcm_data = AudioSegment(
                data=pcm_data, sample_width=2, frame_rate=16000, channels=1
            ).set_frame_rate(sample_rate).raw_data
        if not is_opus:
            pcm_to_data_stream(pcm_data, False, callback, sample_rate, None)
            return
        # Encode to 60 ms Opus frames at the connection's sample rate
        encoder = opuslib_next.Encoder(sample_rate, 1, opuslib_next.APPLICATION_AUDIO)
        frame_size = int(sample_rate * 60 / 1000)
        for i in range(0, len(pcm_data), frame_size * 2):
            chunk = pcm_data[i : i + frame_size * 2]
            if len(chunk) < frame_size * 2:
                chunk += b"\x00" * (frame_size * 2 - len(chunk))
            callback(encoder.encode(np.frombuffer(chunk, dtype=np.int16).tobytes(), frame_size))
        return
    else:
        # Use pydub for other formats
        with _ffmpeg_path_override():
            audio = AudioSegment.from_file(
                BytesIO(audio_bytes), format=file_type, parameters=["-nostdin"]
            )
        audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)
        raw_data = audio.raw_data
        pcm_to_data_stream(raw_data, is_opus, callback, sample_rate, opus_encoder)


def pcm_to_data_stream(raw_data, is_opus=True, callback: Callable[[Any], Any] = None, sample_rate=16000, opus_encoder=None):
    """
    Encode PCM data to Opus as a stream, or output PCM directly

    Args:
        raw_data: raw PCM data
        is_opus: whether to encode to Opus
        callback: callback
        sample_rate: sample rate
        opus_encoder: used only for opus, created if None; ignored for PCM
    """
    if not is_opus:
        PcmFrameEncoder(sample_rate).encode_pcm_to_opus_stream(
            bytes(raw_data), end_of_stream=True, callback=callback
        )
        return

    using_temp_encoder = opus_encoder is None
    if using_temp_encoder:
        encoder = opuslib_next.Encoder(sample_rate, 1, opuslib_next.APPLICATION_AUDIO)

    frame_size = int(sample_rate * 60 / 1000)  # Number of samples in a 60 ms frame
    for i in range(0, len(raw_data), frame_size * 2):  # 16bit=2bytes/sample
        chunk = raw_data[i : i + frame_size * 2]
        if len(chunk) < frame_size * 2:
            chunk += b"\x00" * (frame_size * 2 - len(chunk))

        if using_temp_encoder:
            np_frame = np.frombuffer(chunk, dtype=np.int16)
            callback(encoder.encode(np_frame.tobytes(), frame_size))
        else:
            is_last = i + frame_size * 2 >= len(raw_data)
            opus_encoder.encode_pcm_to_opus_stream(chunk, end_of_stream=is_last, callback=callback)


def tail_bytes(frames: List[bytes], preroll_ms: int = 600, sample_rate: int = 16000) -> List[bytes]:
    """Keep the last preroll_ms milliseconds, cut again into 60 ms frames (uplink
    s16le/mono, with the given sample rate)"""
    if preroll_ms <= 0:
        return []
    frame_bytes = sample_rate * 2 * 60 // 1000
    preroll_bytes = sample_rate * 2 * preroll_ms // 1000
    # ceil avoids getting 0 when preroll_ms<60 (frames[-0:] would return all frames)
    preroll_frames = (preroll_bytes + frame_bytes - 1) // frame_bytes
    tail = frames[-preroll_frames:]
    # If the frame length matches, slice the list directly instead of copying everything
    if all(len(frame) == frame_bytes for frame in tail):
        return tail
    data = b"".join(frames)[-preroll_bytes:]
    return [data[i : i + frame_bytes] for i in range(0, len(data), frame_bytes)]


def opus_datas_to_wav_bytes(opus_datas, sample_rate=16000, channels=1):
    """
    Decode a list of Opus frames to a WAV byte stream
    """
    decoder = opuslib_next.Decoder(sample_rate, channels)
    try:
        pcm_datas = []

        frame_duration = 60  # ms
        frame_size = int(sample_rate * frame_duration / 1000)  # 960

        for opus_frame in opus_datas:
            # Decode to PCM (returns bytes, 2 bytes per sample)
            pcm = decoder.decode(opus_frame, frame_size)
            pcm_datas.append(pcm)

        pcm_bytes = b"".join(pcm_datas)

        # Write the WAV byte stream
        wav_buffer = BytesIO()
        with wave.open(wav_buffer, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(2)  # 16bit
            wf.setframerate(sample_rate)
            wf.writeframes(pcm_bytes)
        return wav_buffer.getvalue()
    finally:
        if decoder is not None:
            try:
                del decoder
            except Exception:
                pass


def audio_file_to_wav_bytes(audio_file_path, sample_rate=16000):
    """Convert an audio file directly to a WAV byte stream at the target sample rate,
    without Opus, to avoid quality loss"""
    file_type = os.path.splitext(audio_file_path)[1]
    if file_type:
        file_type = file_type.lstrip(".")
    with _ffmpeg_path_override():
        audio = AudioSegment.from_file(
            audio_file_path, format=file_type, parameters=["-nostdin"]
        )
    audio = audio.set_channels(1).set_frame_rate(sample_rate).set_sample_width(2)
    buffer = BytesIO()
    audio.export(buffer, format="wav")
    return buffer.getvalue()


def check_vad_update(before_config, new_config):
    if (
        new_config.get("selected_module") is None
        or new_config["selected_module"].get("VAD") is None
    ):
        return False
    update_vad = False
    current_vad_module = before_config["selected_module"]["VAD"]
    new_vad_module = new_config["selected_module"]["VAD"]
    current_vad_type = (
        current_vad_module
        if "type" not in before_config["VAD"][current_vad_module]
        else before_config["VAD"][current_vad_module]["type"]
    )
    new_vad_type = (
        new_vad_module
        if "type" not in new_config["VAD"][new_vad_module]
        else new_config["VAD"][new_vad_module]["type"]
    )
    update_vad = current_vad_type != new_vad_type
    return update_vad


def check_asr_update(before_config, new_config):
    if (
        new_config.get("selected_module") is None
        or new_config["selected_module"].get("ASR") is None
    ):
        return False
    update_asr = False
    current_asr_module = before_config["selected_module"]["ASR"]
    new_asr_module = new_config["selected_module"]["ASR"]

    # If the module names differ, an update is needed
    if current_asr_module != new_asr_module:
        return True

    # If the module names are the same, compare the types
    current_asr_type = (
        current_asr_module
        if "type" not in before_config["ASR"][current_asr_module]
        else before_config["ASR"][current_asr_module]["type"]
    )
    new_asr_type = (
        new_asr_module
        if "type" not in new_config["ASR"][new_asr_module]
        else new_config["ASR"][new_asr_module]["type"]
    )
    update_asr = current_asr_type != new_asr_type
    return update_asr


def filter_sensitive_info(config: dict) -> dict:
    """
    Filter sensitive information out of the configuration
    Args:
        config: original configuration dictionary
    Returns:
        The filtered configuration dictionary
    """
    sensitive_keys = [
        "api_key",
        "personal_access_token",
        "access_token",
        "token",
        "secret",
        "access_key_secret",
        "secret_key",
    ]

    def _filter_dict(d: dict) -> dict:
        filtered = {}
        for k, v in d.items():
            if any(sensitive in k.lower() for sensitive in sensitive_keys):
                filtered[k] = "***"
            elif isinstance(v, dict):
                filtered[k] = _filter_dict(v)
            elif isinstance(v, list):
                filtered[k] = [_filter_dict(i) if isinstance(i, dict) else i for i in v]
            elif isinstance(v, str):
                try:
                    json_data = json.loads(v)
                    if isinstance(json_data, dict):
                        filtered[k] = json.dumps(
                            _filter_dict(json_data), ensure_ascii=False
                        )
                    else:
                        filtered[k] = v
                except (json.JSONDecodeError, TypeError):
                    filtered[k] = v
            else:
                filtered[k] = v
        return filtered

    return _filter_dict(copy.deepcopy(config))


def get_vision_url(config: dict) -> str:
    """Get the vision URL

    Args:
        config: configuration dictionary

    Returns:
        str: vision URL
    """
    server_config = config["server"]
    vision_explain = server_config.get("vision_explain", "")
    if is_placeholder(vision_explain):
        local_ip = get_local_ip()
        port = int(server_config.get("http_port", 8003))
        vision_explain = f"http://{local_ip}:{port}/mcp/vision/explain"
    return vision_explain


def is_valid_image_file(file_data: bytes) -> bool:
    """
    Check whether file data is a valid image

    Args:
        file_data: binary file data

    Returns:
        bool: True if it is a valid image, otherwise False
    """
    # Magic numbers of common image formats (file headers)
    image_signatures = {
        b"\xff\xd8\xff": "JPEG",
        b"\x89PNG\r\n\x1a\n": "PNG",
        b"GIF87a": "GIF",
        b"GIF89a": "GIF",
        b"BM": "BMP",
        b"II*\x00": "TIFF",
        b"MM\x00*": "TIFF",
        b"RIFF": "WEBP",
    }

    # Check whether the file header matches a known image format
    for signature in image_signatures:
        if file_data.startswith(signature):
            return True

    return False


def sanitize_tool_name(name: str) -> str:
    """Sanitize tool names for OpenAI compatibility."""
    # Allows Chinese characters, letters, digits, underscores, and hyphens
    return re.sub(r"[^a-zA-Z0-9_\-\u4e00-\u9fff]", "_", name)


def validate_mcp_endpoint(mcp_endpoint: str) -> bool:
    """
    Validate the MCP access point format

    Args:
        mcp_endpoint: MCP access point string

    Returns:
        bool: whether it is valid
    """
    # 1. Check that it starts with ws
    if not mcp_endpoint.startswith("ws"):
        return False

    # 2. Check whether it contains key or call
    if "key" in mcp_endpoint.lower() or "call" in mcp_endpoint.lower():
        return False

    # 3. Check that it contains /mcp/
    if "/mcp/" not in mcp_endpoint:
        return False

    return True

DEFAULT_OUTPUT_LANGUAGE = "English"
DEFAULT_END_PROMPT = "Start with \"Time flies\", and end this conversation with warm words that show how reluctant you are to say goodbye!"
# Marks messages that the server sends to the LLM in the role of the user.
# agent-base-prompt.txt refers to it
SYSTEM_NOTICE = "[System notice]"
# TTS language that makes the assistant reply in the language the user speaks
AUTO_OUTPUT_LANGUAGE = "auto"


def _get_tts_language(config: dict) -> str:
    """Get the language set for the selected TTS, or an empty string"""
    tts_name = (config.get("selected_module") or {}).get("TTS", "")
    tts_config = (config.get("TTS") or {}).get(tts_name) or {}
    return str(tts_config.get("language") or "").strip()


def is_auto_language(config: dict) -> bool:
    """Check whether the assistant replies in the language the user speaks"""
    return _get_tts_language(config).lower() == AUTO_OUTPUT_LANGUAGE


def get_output_language(config: dict) -> str:
    """Get the language of the assistant's replies, worded for use in a prompt: the
    language of the selected TTS, or English if it is not set"""
    if is_auto_language(config):
        return "the language the user speaks"
    return _get_tts_language(config) or DEFAULT_OUTPUT_LANGUAGE


def get_end_prompt(config: dict) -> str:
    """Get the prompt for the closing words when the user has been silent for too long"""
    prompt = (config.get("end_prompt") or {}).get("prompt") or DEFAULT_END_PROMPT
    if is_auto_language(config):
        # The prompt is sent as a user message, so its own language must not count
        prompt = (
            f"{SYSTEM_NOTICE} {prompt.strip()} Say all of it in the language of the "
            "conversation so far, and translate the quoted words into that language too."
        )
    return prompt


def get_system_error_response(config: dict) -> str:
    """Get the reply for system errors

    Args:
        config: configuration dictionary

    Returns:
        str: reply for system errors
    """
    return config.get("system_error_response", "Xiaozhi is a little busy right now. Let's try again later.")