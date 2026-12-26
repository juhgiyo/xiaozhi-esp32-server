import os
import json
import time
from typing import Optional, Tuple, List
from .base import ASRProviderBase
from core.providers.asr.executor import run_in_cpu_pool
from config.logger import setup_logging
from core.providers.asr.dto.dto import InterfaceType
import vosk

TAG = __name__
logger = setup_logging()

class ASRProvider(ASRProviderBase):
    def __init__(self, config: dict, delete_audio_file: bool = True):
        super().__init__()
        self.interface_type = InterfaceType.LOCAL
        self.model_path = config.get("model_path")
        self.output_dir = config.get("output_dir", "tmp/")
        self.delete_audio_file = delete_audio_file
        
        # Initialize the VOSK model
        self.model = None
        self.recognizer = None
        self._load_model()
        
        # Make sure the output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

    def _load_model(self):
        """Load the VOSK model"""
        try:
            if not os.path.exists(self.model_path):
                raise FileNotFoundError(f"VOSK model path does not exist: {self.model_path}")
                
            logger.bind(tag=TAG).info(f"Loading VOSK model: {self.model_path}")
            self.model = vosk.Model(self.model_path)

            # Initialize the VOSK recognizer (the sample rate must be 16 kHz)
            self.recognizer = vosk.KaldiRecognizer(self.model, 16000)

            logger.bind(tag=TAG).info("VOSK model loaded")
        except Exception as e:
            logger.bind(tag=TAG).error(f"Failed to load the VOSK model: {e}")
            raise

    def _recognize(self, pcm_bytes: bytes) -> str:
        """Synchronous recognition"""
        start_time = time.time()
        # Recognize (VOSK recommends feeding 2000 bytes at a time)
        chunk_size = 2000
        text_result = ""

        for i in range(0, len(pcm_bytes), chunk_size):
            chunk = pcm_bytes[i:i + chunk_size]
            if self.recognizer.AcceptWaveform(chunk):
                result = json.loads(self.recognizer.Result())
                text = result.get("text", "")
                if text:
                    text_result += text + " "

        # Get the final result
        final_result = json.loads(self.recognizer.FinalResult())
        final_text = final_result.get("text", "")
        if final_text:
            text_result += final_text

        text_result = text_result.strip()
        logger.bind(tag=TAG).debug(
            f"VOSK speech recognition took: {time.time() - start_time:.3f}s | result: {text_result}"
        )
        return text_result

    async def speech_to_text(
        self, opus_data: List[bytes], session_id: str, artifacts=None
    ) -> Tuple[Optional[str], Optional[str]]:
        """Convert speech data to text"""
        try:
            # Check whether the model is loaded
            if not self.model:
                logger.bind(tag=TAG).error("VOSK model is not loaded, cannot recognize speech")
                return "", None

            if artifacts is None:
                return "", None
            if not artifacts.pcm_bytes:
                logger.bind(tag=TAG).warning("The merged PCM data is empty")
                return "", None

            text_result = await run_in_cpu_pool(self._recognize, artifacts.pcm_bytes)
            return text_result, artifacts.file_path
            
        except Exception as e:
            logger.bind(tag=TAG).error(f"VOSK speech recognition failed: {e}")
            return "", None
