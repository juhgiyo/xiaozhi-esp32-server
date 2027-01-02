import time
import os
from config.logger import setup_logging
from typing import Optional, Tuple, List
from core.providers.asr.dto.dto import InterfaceType
from core.providers.asr.base import ASRProviderBase
from core.providers.asr.http_client import AsyncHttpClientMixin

TAG = __name__
logger = setup_logging()


def _split(value) -> List[str]:
    """Accept a list, or text separated by commas as the console stores it"""
    items = value if isinstance(value, (list, tuple)) else str(value or "").split(",")
    return [str(item).strip() for item in items if str(item).strip()]


class ASRProvider(AsyncHttpClientMixin, ASRProviderBase):
    def __init__(self, config: dict, delete_audio_file: bool):
        self.interface_type = InterfaceType.NON_STREAM
        self.api_key = config.get("api_key")
        self.api_url = config.get("base_url")
        self.model = config.get("model_name")        
        # Hints for the model. Only gpt-transcribe accepts languages and keywords, so
        # they are sent only when they are set
        self.hints = {
            "languages[]": _split(config.get("languages")),
            "keywords[]": _split(config.get("keywords")),
            "prompt": str(config.get("prompt") or "").strip(),
        }
        self.hints = {key: value for key, value in self.hints.items() if value}
        self.output_dir = config.get("output_dir")
        self.delete_audio_file = delete_audio_file

        os.makedirs(self.output_dir, exist_ok=True)

    def requires_file(self) -> bool:
        return True

    async def speech_to_text(self, opus_data: List[bytes], session_id: str, artifacts=None) -> Tuple[Optional[str], Optional[str]]:
        file_path = None
        try:
            if artifacts is None:
                return "", None
            file_path = artifacts.file_path
                
            logger.bind(tag=TAG).info(f"file path: {file_path}")
            headers = {
                "Authorization": f"Bearer {self.api_key}",
            }
            
            # Pass the model name in the data parameter
            data = {
                "model": self.model,
                **self.hints,
            }
            # Only if the user set keywords, because other models reject them
            if self.extra_keywords and "keywords[]" in self.hints:
                data["keywords[]"] = [*self.hints["keywords[]"], *self.extra_keywords]

            # Read a snapshot and upload it, instead of passing the file handle directly
            with open(file_path, "rb") as audio_file:
                files = {"file": (os.path.basename(file_path), audio_file.read())}

            start_time = time.monotonic()
            client = await self._get_http_client()
            response = await client.post(
                self.api_url, files=files, data=data, headers=headers
            )
            logger.bind(tag=TAG).debug(
                f"Speech recognition took: {time.monotonic() - start_time:.3f}s"
            )

            if response.status_code == 200:
                text = response.json().get("text", "")
                return text, file_path
            else:
                raise Exception(f"API request failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.bind(tag=TAG).error(f"Speech recognition failed: {e}")
            return "", None

    async def close(self):
        await self._close_http_client()
