"""Speech Output Service - Converts text to speech using Piper TTS."""

import hashlib
import logging
from typing import Optional, AsyncIterator
from dataclasses import dataclass
import io

logger = logging.getLogger(__name__)


@dataclass
class AudioResult:
    """Result of text-to-speech synthesis."""
    audio: bytes
    format: str
    duration: float
    error: Optional[str] = None


class SpeechOutputService:
    """Handles text-to-speech conversion using Piper TTS."""
    
    def __init__(self, cache_service=None):
        self.voices = {}  # Loaded voices per language
        self.cache = cache_service
        self.voice_configs = {
            "kn": "kn_IN-female-medium",
            "hi": "hi_IN-female-medium",
            "te": "te_IN-female-medium",
            "en": "en_US-female-medium"
        }
        self.models_loaded = {}
    
    def _load_voice(self, language: str):
        """Lazy load Piper voice for language."""
        if language in self.models_loaded:
            return
        
        try:
            # For MVP, we'll use a mock implementation
            # Production should use actual Piper TTS
            logger.info(f"Loading Piper voice for {language}")
            
            # Mock: In production, load actual Piper model
            # from piper import PiperVoice
            # self.voices[language] = PiperVoice.load(
            #     model_path=f"./models/piper/{self.voice_configs[language]}.onnx"
            # )
            
            self.voices[language] = f"mock_voice_{language}"
            self.models_loaded[language] = True
            logger.info(f"Piper voice loaded for {language}")
            
        except Exception as e:
            logger.error(f"Failed to load Piper voice for {language}: {e}")
            raise
    
    async def synthesize(
        self,
        text: str,
        language: str,
        speed: float = 1.0
    ) -> AudioResult:
        """
        Convert text to speech audio.
        
        Args:
            text: Text to synthesize
            language: Language code (en, kn, hi, te)
            speed: Playback speed multiplier (0.75, 1.0, 1.25, 1.5)
        
        Returns:
            AudioResult with audio data
        """
        try:
            # Validate language
            if language not in self.voice_configs:
                return AudioResult(
                    audio=b"",
                    format="wav",
                    duration=0,
                    error=f"Unsupported language: {language}"
                )
            
            # Compute text hash for caching
            text_hash = hashlib.md5(f"{text}:{language}:{speed}".encode()).hexdigest()
            cache_key = f"tts:{language}:{speed}:{text_hash}"
            
            # Check cache
            if self.cache:
                cached = await self.cache.get(cache_key)
                if cached:
                    logger.info(f"Cache hit for TTS: {cache_key}")
                    return AudioResult(**cached)
            
            # Load voice if needed
            self._load_voice(language)
            
            # Synthesize audio
            # For MVP, generate mock audio
            # Production should use actual Piper synthesis
            audio_data = self._generate_mock_audio(text, language, speed)
            
            # Calculate duration (rough estimate: 150 words per minute)
            word_count = len(text.split())
            duration = (word_count / 150) * 60 / speed
            
            result = AudioResult(
                audio=audio_data,
                format="wav",
                duration=duration
            )
            
            # Cache result
            if self.cache:
                await self.cache.set(cache_key, result.__dict__, ttl=3600)
            
            return result
            
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            return AudioResult(
                audio=b"",
                format="wav",
                duration=0,
                error="Voice output unavailable"
            )
    
    async def stream_synthesize(
        self,
        text: str,
        language: str
    ) -> AsyncIterator[bytes]:
        """
        Stream audio for progressive playback.
        
        Args:
            text: Text to synthesize
            language: Language code
        
        Yields:
            Audio chunks
        """
        try:
            # For MVP, synthesize full audio and chunk it
            result = await self.synthesize(text, language)
            
            if result.error:
                return
            
            # Chunk audio into 4KB pieces for streaming
            chunk_size = 4096
            audio_data = result.audio
            
            for i in range(0, len(audio_data), chunk_size):
                yield audio_data[i:i + chunk_size]
                
        except Exception as e:
            logger.error(f"TTS streaming failed: {e}")
            return
    
    def _generate_mock_audio(self, text: str, language: str, speed: float) -> bytes:
        """
        Generate mock audio for MVP.
        Production should use actual Piper synthesis.
        """
        # Generate simple WAV header + silence
        # This is just for MVP - replace with actual Piper TTS
        
        sample_rate = 22050
        duration_seconds = len(text.split()) / 150 * 60 / speed
        num_samples = int(sample_rate * duration_seconds)
        
        # WAV header (44 bytes)
        wav_header = bytearray([
            0x52, 0x49, 0x46, 0x46,  # "RIFF"
            0x00, 0x00, 0x00, 0x00,  # File size (placeholder)
            0x57, 0x41, 0x56, 0x45,  # "WAVE"
            0x66, 0x6D, 0x74, 0x20,  # "fmt "
            0x10, 0x00, 0x00, 0x00,  # Subchunk size
            0x01, 0x00,              # Audio format (PCM)
            0x01, 0x00,              # Num channels (mono)
            0x22, 0x56, 0x00, 0x00,  # Sample rate (22050)
            0x44, 0xAC, 0x00, 0x00,  # Byte rate
            0x02, 0x00,              # Block align
            0x10, 0x00,              # Bits per sample (16)
            0x64, 0x61, 0x74, 0x61,  # "data"
            0x00, 0x00, 0x00, 0x00   # Data size (placeholder)
        ])
        
        # Generate silence (zeros)
        audio_data = bytes(num_samples * 2)  # 16-bit samples
        
        # Update file size in header
        file_size = len(wav_header) + len(audio_data) - 8
        wav_header[4:8] = file_size.to_bytes(4, 'little')
        wav_header[40:44] = len(audio_data).to_bytes(4, 'little')
        
        return bytes(wav_header) + audio_data


# Singleton instance
_speech_output_service = None


def get_speech_output_service(cache_service=None):
    """Get or create speech output service instance."""
    global _speech_output_service
    if _speech_output_service is None:
        _speech_output_service = SpeechOutputService(cache_service)
    return _speech_output_service
