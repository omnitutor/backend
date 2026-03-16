from functools import lru_cache

from fastapi import Depends

from app.config import Settings, get_settings
from app.core.interfaces import AIProvider, EmotionDetector, TranslationService, VisionAnalyzer
from app.services.gemini_live import GeminiLiveProvider
from app.services.session_manager import SessionManager
from app.services.vision import GeminiVisionAnalyzer
from app.services.database import SupabaseService
from app.services.summary_generator import CreativeSummaryGenerator

# Singleton state manager
_session_manager = SessionManager()

@lru_cache()
def get_supabase_service(settings: Settings = Depends(get_settings)) -> SupabaseService:
    """Provides a SupabaseService instance."""
    return SupabaseService(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_ANON_KEY
    )

@lru_cache()
def get_ai_provider(settings: Settings = Depends(get_settings)) -> AIProvider:
    """Provides a concrete AIProvider (Gemini Live)."""
    return GeminiLiveProvider(api_key=settings.GEMINI_API_KEY)

@lru_cache()
def get_translation_service(settings: Settings = Depends(get_settings)) -> TranslationService:
    """Provides a concrete TranslationService."""
    from app.services.translation import GeminiTranslationService
    return GeminiTranslationService(api_key=settings.GEMINI_API_KEY)

@lru_cache()
def get_emotion_detector(settings: Settings = Depends(get_settings)) -> EmotionDetector:
    """Provides a concrete EmotionDetector."""
    from app.services.emotion import GeminiEmotionDetector
    return GeminiEmotionDetector(api_key=settings.GEMINI_API_KEY)

@lru_cache()
def get_vision_analyzer(settings: Settings = Depends(get_settings)) -> VisionAnalyzer:
    """Provides a concrete VisionAnalyzer (Gemini Vision)."""
    from app.services.vision import GeminiVisionAnalyzer
    return GeminiVisionAnalyzer(api_key=settings.GEMINI_API_KEY)

@lru_cache()
def get_summary_generator(
    settings: Settings = Depends(get_settings),
    db: SupabaseService = Depends(get_supabase_service)
) -> CreativeSummaryGenerator:
    """Provides a CreativeSummaryGenerator instance."""
    return CreativeSummaryGenerator(api_key=settings.GEMINI_API_KEY, db=db)

def get_session_manager() -> SessionManager:
    """Provides the singleton SessionManager."""
    return _session_manager
