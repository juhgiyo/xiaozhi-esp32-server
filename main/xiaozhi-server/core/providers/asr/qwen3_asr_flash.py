import asyncio
import os
from typing import Optional, Tuple, List
import dashscope
from config.logger import setup_logging
from core.providers.asr.base import ASRProviderBase
from core.providers.asr.dto.dto import InterfaceType

tag = __name__
logger = setup_logging()
RECOGNIZE_TIMEOUT = 30.0


class ASRProvider(ASRProviderBase):
    def __init__(self, config: dict, delete_audio_file: bool):
        super().__init__()
        # Audio file upload with streaming text output
        self.interface_type = InterfaceType.NON_STREAM
        """Qwen3-ASR-Flash ASR initialization"""
        
        # Configuration parameters
        self.api_key = config.get("api_key")
        if not self.api_key:
            raise ValueError("Qwen3-ASR-Flash requires api_key")
            
        self.model_name = config.get("model_name", "qwen3-asr-flash")
        self.output_dir = config.get("output_dir", "./audio_output")
        self.delete_audio_file = delete_audio_file
        
        # ASR options
        self.enable_lid = config.get("enable_lid", True)  # Automatic language detection
        self.enable_itn = config.get("enable_itn", True)  # Inverse text normalization
        self.language = config.get("language", None)  # Specific language, detected automatically by default
        self.context = config.get("context", "")  # Context that improves recognition accuracy
        
        # Make sure the output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

    def prefers_temp_file(self) -> bool:
        return True

    def requires_file(self) -> bool:
        return True

    async def _recognize(self, messages, asr_options) -> str:
        # Send the streaming request
        response = await dashscope.AioMultiModalConversation.call(
            model=self.model_name,
            messages=messages,
            result_format="message",
            asr_options=asr_options,
            stream=True,
            api_key=self.api_key,
        )

        # Handle the streaming response
        full_text = ""
        async for chunk in response:
            try:
                text = chunk["output"]["choices"][0]["message"].content[0]["text"]
                # Update to the latest complete text
                full_text = text.strip()
            except Exception:
                pass
        return full_text

    async def speech_to_text(
        self, opus_data: List[bytes], session_id: str, artifacts=None
    ) -> Tuple[Optional[str], Optional[str]]:
        """Convert speech data to text"""
        temp_file_path = None
        file_path = None
        try:
            if artifacts is None:
                return "", None
            temp_file_path = artifacts.temp_path
            file_path = artifacts.file_path
            if not temp_file_path:
                return "", file_path
            # Build the request messages
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"audio": temp_file_path}
                    ]
                }
            ]
            
            # If there is context, add a system message
            if self.context:
                messages.insert(0, {
                    "role": "system", 
                    "content": [
                        {"text": self.context}
                    ]
                })
            
            # Prepare the ASR options
            asr_options = {
                "enable_lid": self.enable_lid,
                "enable_itn": self.enable_itn
            }
            
            # If a language is specified, add it to the options
            if self.language:
                asr_options["language"] = self.language
            
            full_text = await asyncio.wait_for(
                self._recognize(messages, asr_options), timeout=RECOGNIZE_TIMEOUT
            )
            return full_text, file_path
                
        except Exception as e:
            logger.bind(tag=tag).error(f"Speech recognition failed: {str(e) or type(e).__name__}")
            return "", file_path
