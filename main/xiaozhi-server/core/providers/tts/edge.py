import os
import re
import uuid
import edge_tts
from datetime import datetime
from core.providers.tts.base import TTSProviderBase


# Letters that show the language of a phrase. Japanese and Korean come before Chinese,
# because their text can contain Chinese characters, and English comes last, because
# phrases in the other languages often contain English words
LANGUAGE_LETTERS = (
    ("ko", re.compile(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7a3]")),
    ("ja", re.compile(r"[\u3040-\u30ff]")),
    ("zh", re.compile(r"[\u4e00-\u9fff]")),
    ("en", re.compile(r"[A-Za-z]")),
)


class TTSProvider(TTSProviderBase):
    TTS_PARAM_CONFIG = [
        ("ttsVolume", "volume", 0, 100, 50, int),
        ("ttsRate", "speech_rate", -100, 100, 0, int),
        ("ttsPitch", "pitch_rate", -100, 100, 0, int),
    ]

    def __init__(self, config, delete_audio_file):
        super().__init__(config, delete_audio_file)
        if config.get("private_voice"):
            self.voice = config.get("private_voice")
        else:
            self.voice = config.get("voice")
        # Several voices separated by commas, one per language, such as
        # "ko-KR-SunHiNeural,en-US-JennyNeural"
        self.voices = [v.strip() for v in (self.voice or "").split(",") if v.strip()]
        # For languages that none of them speaks. A voice for one language can return no
        # audio for another
        self.fallback_voice = config.get("voice") or self.voice
        if "," in (self.fallback_voice or ""):
            self.fallback_voice = "en-US-AvaMultilingualNeural"
        self.last_voice = self.voices[0] if self.voices else self.voice
        self.audio_file_type = config.get("format", "mp3")

        volume = config.get("volume", "50")
        self.volume = int(volume) if volume else 50

        speech_rate = config.get("rate", "0")
        self.speech_rate = int(speech_rate) if speech_rate else 0

        pitch_rate = config.get("pitch", "0")
        self.pitch_rate = int(pitch_rate) if pitch_rate else 0

        # Apply the percentage adjustments
        self._apply_percentage_params(config)

        self.edge_rate = f"{self.speech_rate:+}%"
        self.edge_volume = f"{self.volume:+}%"
        self.edge_pitch = f"{self.pitch_rate:+}Hz"

    def generate_filename(self, extension=".mp3"):
        return os.path.join(
            self.output_file,
            f"tts-{datetime.now().date()}@{uuid.uuid4().hex}{extension}",
        )

    def voice_for(self, text):
        """Return the voice that speaks the language of the text"""
        if len(self.voices) < 2:
            return self.voice
        for language, letters in LANGUAGE_LETTERS:
            if letters.search(text):
                self.last_voice = next(
                    (v for v in self.voices if v.startswith(language + "-")),
                    self.fallback_voice,
                )
                break
        else:
            # Other alphabets, such as Russian. Text without letters, such as "123",
            # keeps the voice of the phrase before it
            if any(c.isalpha() for c in text):
                self.last_voice = self.fallback_voice
        return self.last_voice

    async def text_to_speak(self, text, output_file):
        try:
            communicate = edge_tts.Communicate(
                text,
                voice=self.voice_for(text),
                rate=self.edge_rate,
                volume=self.edge_volume,
                pitch=self.edge_pitch,
            )
            if output_file:
                # Make sure the directory exists and create an empty file
                os.makedirs(os.path.dirname(output_file), exist_ok=True)
                with open(output_file, "wb") as f:
                    pass

                # Write the audio data as it streams in
                with open(output_file, "ab") as f:  # Append mode, to avoid overwriting
                    async for chunk in communicate.stream():
                        if chunk["type"] == "audio":  # Process only audio chunks
                            f.write(chunk["data"])
            else:
                # Return the binary audio data
                audio_bytes = b""
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_bytes += chunk["data"]
                return audio_bytes
        except Exception as e:
            error_msg = f"Edge TTS request failed: {e}"
            raise Exception(error_msg)  # Raise the exception for the caller to catch
