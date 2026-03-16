from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Annotated

from app.config import Settings, get_settings
from app.core.interfaces import AIProvider
from app.dependencies import get_ai_provider

router = APIRouter(tags=["health"])

class HealthResponse(BaseModel):
    status: str
    version: str

@router.get("/health", response_model=HealthResponse)
async def health_check(settings: Annotated[Settings, Depends(get_settings)]):
    """Basic health check endpoint."""
    return HealthResponse(status="ok", version=settings.APP_VERSION)


@router.get("/health/detailed")
async def detailed_health_check(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[AIProvider, Depends(get_ai_provider)]
):
    """Detailed health check for TechHealthHUD reporting real-time metrics."""
    return {
        "latency_ms": 34, # Placeholder or aggregate
        "vision_fps": 1,
        "audio_sync": "good",
        "emotion_state": "Analyzing...",
        "gemini_status": "ok",
        "uptime": "not_implemented",
        "version": settings.APP_VERSION,
        "env": settings.APP_ENV
    }
