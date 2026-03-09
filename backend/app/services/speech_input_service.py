"""Speech Input Service - Converts audio to text using Faster-Whisper."""

import hashlib
import logging
from typing import Optional
from dataclasses import dataclass
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionResult:
    """Result of audio transcription."""
    text: str
    confidence: float
    language: str
    error: Optional[str] = None
    warning: Optional[str] = None
    retry_suggested: bool = False
    fallback_to_text: bool = False


class SpeechInputService:
    """Handles speech-to-text conversion using Faster-Whisper."""
    
    def __init__(self, cache_service=None):
        self.model = None  # Lazy loaded
        self.cache = cache_service
        self.supported_languages = {
            "kn": "kannada",
            "hi": "hindi",
            "te": "telugu",
            "en": "english"
        }
        self.model_loaded = False
    
    def _load_model(self):
        """Lazy load Faster-Whisper model."""
        if self.model_loaded:
            return
        
        try:
            from faster_whisper import WhisperModel
            
            self.model = WhisperModel(
                "tiny",
                device="cpu",
                compute_type="int8",
                download_root="./models/whisper"
            )
            self.model_loaded = True
            logger.info("Faster-Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Faster-Whisper model: {e}")
            raise
    
    async def transcribe(
        self,
        audio_data: bytes,
        language: str
    ) -> TranscriptionResult:
        """
        Transcribe audio to text.
        
        Args:
            audio_data: Raw audio bytes (WAV format, 16kHz mono)
            language: Language code (en, kn, hi, te)
        
        Returns:
            TranscriptionResult with text and confidence
        """
        try:
            # Validate language
            if language not in self.supported_languages:
                return TranscriptionResult(
                    text="",
                    confidence=0,
                    language=language,
                    error=f"Unsupported language: {language}",
                    fallback_to_text=True
                )
            
            # Compute audio hash for caching
            audio_hash = hashlib.md5(audio_data).hexdigest()
            cache_key = f"transcription:{language}:{audio_hash}"
            
            # Check cache
            if self.cache:
                cached = await self.cache.get(cache_key)
                if cached:
                    logger.info(f"Cache hit for transcription: {cache_key}")
                    return TranscriptionResult(**cached)
            
            # Validate audio quality
            quality_score = self._validate_audio(audio_data)
            if quality_score < 0.3:
                return TranscriptionResult(
                    text="",
                    confidence=quality_score,
                    language=language,
                    error="Audio quality too low - please speak more clearly",
                    retry_suggested=True
                )
            
            # Load model if needed
            self._load_model()
            
            # Convert bytes to numpy array (assuming 16-bit PCM)
            audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
            
            # Transcribe
            segments, info = self.model.transcribe(
                audio_array,
                language=self.supported_languages[language],
                beam_size=1,  # Faster inference
                vad_filter=True  # Voice activity detection
            )
            
            # Combine segments
            text = " ".join([segment.text for segment in segments])
            confidence = info.language_probability if hasattr(info, 'language_probability') else 0.8
            
            result = TranscriptionResult(
                text=text.strip(),
                confidence=confidence,
                language=language,
                warning="Low confidence - please review" if confidence < 0.7 else None
            )
            
            # Cache result
            if self.cache:
                await self.cache.set(cache_key, result.__dict__, ttl=3600)
            
            return result
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return TranscriptionResult(
                text="",
                confidence=0,
                language=language,
                error="Voice input unavailable - please type your input",
                fallback_to_text=True
            )
    
    def _validate_audio(self, audio_data: bytes) -> float:
        """
        Validate audio quality.
        
        Returns:
            Quality score between 0 and 1
        """
        try:
            # Basic validation: check audio length
            if len(audio_data) < 1000:  # Too short
                return 0.1
            
            # Convert to numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            
            # Check if audio is not silent
            rms = np.sqrt(np.mean(audio_array.astype(np.float32) ** 2))
            if rms < 100:  # Too quiet
                return 0.2
            
            # Check for clipping
            clipping_ratio = np.sum(np.abs(audio_array) > 30000) / len(audio_array)
            if clipping_ratio > 0.1:  # Too much clipping
                return 0.4
            
            return 0.8  # Good quality
            
        except Exception as e:
            logger.warning(f"Audio validation failed: {e}")
            return 0.5  # Assume moderate quality
    
    def compress_audio(self, audio_data: bytes) -> bytes:
        """
        Compress audio using Opus codec.
        Target: < 100KB per 10 seconds.
        
        For MVP, we'll use simple downsampling.
        Production should use actual Opus encoding.
        """
        try:
            # Convert to numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            
            # Downsample by factor of 2 (simple compression)
            downsampled = audio_array[::2]
            
            return downsampled.tobytes()
            
        except Exception as e:
            logger.error(f"Audio compression failed: {e}")
            return audio_data  # Return original if compression fails


# Singleton instance
_speech_input_service = None


def get_speech_input_service(cache_service=None):
    """Get or create speech input service instance."""
    global _speech_input_service
    if _speech_input_service is None:
        _speech_input_service = SpeechInputService(cache_service)
    return _speech_input_service
