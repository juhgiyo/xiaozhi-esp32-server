import asyncio
import time
import aiohttp
import requests
from urllib.parse import urlparse, parse_qs
from typing import Optional, Dict, NamedTuple
from config.logger import setup_logging
from core.utils.cache.manager import cache_manager
from core.utils.cache.config import CacheType

TAG = __name__
logger = setup_logging()

# Display name used when no voiceprint matches. It is only passed to the LLM and never
# treated as a real identity.
UNKNOWN_SPEAKER_NAME = "Unknown speaker"


class SpeakerIdentification(NamedTuple):
    """The result of one voiceprint recognition. speaker_id is set only if a configured
    speaker matches."""

    speaker_id: Optional[str]
    name: str


def resolve_speaker_identification(
    speaker_id: Optional[str],
    score: float,
    speaker_map: Dict[str, Dict[str, str]],
    similarity_threshold: float,
) -> SpeakerIdentification:
    """Parse the speaker_id / score returned by the voiceprint API into a display name,
    and keep the matching id."""
    if score < similarity_threshold:
        return SpeakerIdentification(None, UNKNOWN_SPEAKER_NAME)
    if speaker_id and speaker_id in speaker_map:
        return SpeakerIdentification(speaker_id, speaker_map[speaker_id]["name"])
    return SpeakerIdentification(None, UNKNOWN_SPEAKER_NAME)


class VoiceprintProvider:
    """Voiceprint recognition provider"""
    
    def __init__(self, config: dict):
        self.original_url = config.get("url", "")
        self.speakers = config.get("speakers", [])
        self.speaker_map = self._parse_speakers()
        # Voiceprint similarity threshold, 0.4 by default
        self.similarity_threshold = float(config.get("similarity_threshold", 0.4))
        
        # Parse the API address and key
        self.api_url = None
        self.api_key = None
        self.speaker_ids = []
        
        if not self.original_url:
            logger.bind(tag=TAG).warning("Voiceprint recognition URL is not configured, voiceprint recognition will be disabled")
            self.enabled = False
        else:
            # Parse the URL and key
            parsed_url = urlparse(self.original_url)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            
            # Extract key from the query parameters
            query_params = parse_qs(parsed_url.query)
            self.api_key = query_params.get('key', [''])[0]
            
            if not self.api_key:
                logger.bind(tag=TAG).error("No key parameter found in the URL, voiceprint recognition will be disabled")
                self.enabled = False
            else:
                # Build the identify endpoint address
                self.api_url = f"{base_url}/voiceprint/identify"
                
                # Extract speaker_ids
                for speaker_str in self.speakers:
                    try:
                        parts = speaker_str.split(",", 2)
                        if len(parts) >= 1:
                            speaker_id = parts[0].strip()
                            self.speaker_ids.append(speaker_id)
                    except Exception:
                        continue
                
                # Check for a valid speaker configuration
                if not self.speaker_ids:
                    logger.bind(tag=TAG).warning("No valid speakers configured, voiceprint recognition will be disabled")
                    self.enabled = False
                else:
                    # Run a health check to verify that the server is available
                    if self._check_server_health():
                        self.enabled = True
                        logger.bind(tag=TAG).info(f"Voiceprint recognition enabled: API={self.api_url}, speakers={len(self.speaker_ids)}, similarity threshold={self.similarity_threshold}")
                    else:
                        self.enabled = False
                        logger.bind(tag=TAG).warning(f"Voiceprint recognition server is not available, voiceprint recognition disabled: {self.api_url}")
    
    def _parse_speakers(self) -> Dict[str, Dict[str, str]]:
        """Parse the speaker configuration"""
        speaker_map = {}
        for speaker_str in self.speakers:
            try:
                parts = speaker_str.split(",", 2)
                if len(parts) >= 3:
                    speaker_id, name, description = parts[0].strip(), parts[1].strip(), parts[2].strip()
                    speaker_map[speaker_id] = {
                        "name": name,
                        "description": description
                    }
            except Exception as e:
                logger.bind(tag=TAG).warning(f"Failed to parse the speaker configuration: {speaker_str}, error: {e}")
        return speaker_map
    
    def _check_server_health(self) -> bool:
        """Check the health of the voiceprint recognition server"""
        if not self.api_url or not self.api_key:
            return False
    
        cache_key = f"{self.api_url}:{self.api_key}"
        
        # Check the cache
        cached_result = cache_manager.get(CacheType.VOICEPRINT_HEALTH, cache_key)
        if cached_result is not None:
            logger.bind(tag=TAG).debug(f"Using the cached health status: {cached_result}")
            return cached_result
        
        # The cache has expired or does not exist
        logger.bind(tag=TAG).info("Running a voiceprint server health check")
        
        try:
            # Health check URL
            parsed_url = urlparse(self.api_url)
            health_url = f"{parsed_url.scheme}://{parsed_url.netloc}/voiceprint/health?key={self.api_key}"
            
            # Send the health check request
            response = requests.get(health_url, timeout=3)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("status") == "healthy":
                    logger.bind(tag=TAG).info("Voiceprint recognition server passed the health check")
                    is_healthy = True
                else:
                    logger.bind(tag=TAG).warning(f"Voiceprint recognition server is in an abnormal state: {result}")
                    is_healthy = False
            else:
                logger.bind(tag=TAG).warning(f"Voiceprint recognition server health check failed: HTTP {response.status_code}")
                is_healthy = False
                
        except requests.exceptions.ConnectTimeout:
            logger.bind(tag=TAG).warning("Voiceprint recognition server connection timed out")
            is_healthy = False
        except requests.exceptions.ConnectionError:
            logger.bind(tag=TAG).warning("Voiceprint recognition server refused the connection")
            is_healthy = False
        except Exception as e:
            logger.bind(tag=TAG).warning(f"Voiceprint recognition server health check error: {e}")
            is_healthy = False
        
        # Cache the result with the global cache manager
        cache_manager.set(CacheType.VOICEPRINT_HEALTH, cache_key, is_healthy)
        logger.bind(tag=TAG).info(f"Health check result cached: {is_healthy}")
        
        return is_healthy
    
    async def identify_speaker(self, audio_data: bytes, session_id: str) -> Optional[str]:
        """Recognize the speaker and return the display name. Use
        identify_speaker_detail if you need speaker_id."""
        identified = await self.identify_speaker_detail(audio_data, session_id)
        if identified is None:
            return None
        return identified.name

    async def identify_speaker_detail(
        self, audio_data: bytes, session_id: str
    ) -> Optional[SpeakerIdentification]:
        """Recognize the speaker and return both the voiceprint ID and the display name."""
        if not self.enabled or not self.api_url or not self.api_key:
            logger.bind(tag=TAG).debug("Voiceprint recognition is disabled or not configured, skipping")
            return None
            
        try:
            api_start_time = time.monotonic()
            
            # Prepare the request headers
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Accept': 'application/json'
            }
            
            # Prepare the multipart/form-data
            data = aiohttp.FormData()
            data.add_field('speaker_ids', ','.join(self.speaker_ids))
            data.add_field('file', audio_data, filename='audio.wav', content_type='audio/wav')
            
            timeout = aiohttp.ClientTimeout(total=10)
            
            # Network request
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(self.api_url, headers=headers, data=data) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        speaker_id = result.get("speaker_id")
                        score = result.get("score", 0)
                        total_elapsed_time = time.monotonic() - api_start_time
                        
                        logger.bind(tag=TAG).info(f"Voiceprint recognition took: {total_elapsed_time:.3f}s")
                        
                        identified = resolve_speaker_identification(
                            speaker_id, score, self.speaker_map, self.similarity_threshold
                        )
                        # Three outcomes: match / below the threshold / id not in the
                        # configuration
                        if identified.speaker_id:
                            logger.bind(tag=TAG).info(
                                f"Voiceprint recognized: {identified.name} (id: {identified.speaker_id}, similarity: {score:.3f})"
                            )
                        elif score < self.similarity_threshold:
                            logger.bind(tag=TAG).warning(f"Voiceprint similarity {score:.3f} is below the threshold {self.similarity_threshold}")
                        else:
                            logger.bind(tag=TAG).warning(f"Unknown speaker ID: {speaker_id}")
                        return identified
                    else:
                        logger.bind(tag=TAG).error(f"Voiceprint recognition API error: HTTP {response.status}")
                        return None
                        
        except asyncio.TimeoutError:
            elapsed = time.monotonic() - api_start_time
            logger.bind(tag=TAG).error(f"Voiceprint recognition timed out: {elapsed:.3f}s")
            return None
        except Exception as e:
            elapsed = time.monotonic() - api_start_time
            logger.bind(tag=TAG).error(f"Voiceprint recognition failed: {e}")
            return None

