"""Speech API endpoints."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import base64
import logging

from app.services.speech_input_service import get_speech_input_service
from app.services.speech_output_service import get_speech_output_service

logger = logging.getLogger(__name__)

router = APIRouter()


class TranscribeRequest(BaseModel):
    audio: str  # Base64 encoded audio
    language: str
    format: str = "wav"


class SynthesizeRequest(BaseModel):
    text: str
    language: str
    speed: float = 1.0


class SynthesizeStreamRequest(BaseModel):
    text: str
    language: str


@router.post("/transcribe")
async def transcribe_audio(request: TranscribeRequest):
    """
    Transcribe audio to text.
    
    Args:
        request: Audio data (base64), language, and format
    
    Returns:
        Transcribed text with confidence score
    """
    try:
        # Decode base64 audio
        audio_data = base64.b64decode(request.audio)
        
        # Get service and transcribe
        service = get_speech_input_service()
        result = await service.transcribe(audio_data, request.language)
        
        return {
            "text": result.text,
            "confidence": result.confidence,
            "language": result.language,
            "error": result.error,
            "warning": result.warning,
            "retry_suggested": result.retry_suggested,
            "fallback_to_text": result.fallback_to_text
        }
        
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        return {
            "text": "",
            "confidence": 0,
            "language": request.language,
            "error": "Voice input unavailable - please type your input",
            "fallback_to_text": True
        }


@router.post("/synthesize")
async def synthesize_speech(request: SynthesizeRequest):
    """
    Convert text to speech audio.
    
    Args:
        request: Text, language, and speed
    
    Returns:
        Audio data (base64), format, and duration
    """
    try:
        # Get service and synthesize
        service = get_speech_output_service()
        result = await service.synthesize(
            request.text,
            request.language,
            request.speed
        )
        
        if result.error:
            raise HTTPException(status_code=500, detail=result.error)
        
        # Encode audio to base64
        audio_base64 = base64.b64encode(result.audio).decode('utf-8')
        
        return {
            "audio": audio_base64,
            "format": result.format,
            "duration": result.duration
        }
        
    except Exception as e:
        logger.error(f"TTS synthesis failed: {e}")
        raise HTTPException(status_code=500, detail="Voice output unavailable")


@router.post("/synthesize-stream")
async def synthesize_speech_stream(request: SynthesizeStreamRequest):
    """
    Stream audio for progressive playback.
    
    Args:
        request: Text and language
    
    Returns:
        Streaming audio response
    """
    try:
        service = get_speech_output_service()
        
        async def audio_generator():
            async for chunk in service.stream_synthesize(request.text, request.language):
                yield chunk
        
        return StreamingResponse(
            audio_generator(),
            media_type="audio/wav"
        )
        
    except Exception as e:
        logger.error(f"TTS streaming failed: {e}")
        raise HTTPException(status_code=500, detail="Voice output unavailable")


@router.get("/supported-languages")
async def get_supported_languages():
    """
    Get list of supported languages for speech.
    
    Returns:
        List of language codes and names
    """
    return {
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "kn", "name": "ಕನ್ನಡ"},
            {"code": "hi", "name": "हिंदी"},
            {"code": "te", "name": "తెలుగు"}
        ]
    }
