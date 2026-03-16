import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import Annotated, List

from app.models.schemas import SessionConfig, SessionSummary, CreativeSummary
from app.core.interfaces import AIProvider
from app.services.session_manager import SessionManager, Session
from app.services.summary_generator import CreativeSummaryGenerator
from app.services.database import SupabaseService
from app.dependencies import get_ai_provider, get_session_manager, get_summary_generator, get_supabase_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=dict)
async def create_session(
    config: SessionConfig,
    request: Request,
    provider: Annotated[AIProvider, Depends(get_ai_provider)],
    manager: Annotated[SessionManager, Depends(get_session_manager)],
    db: Annotated[SupabaseService, Depends(get_supabase_service)]
):
    """Create a new session, return ID, state, and WebSocket URL."""
    session = await manager.create_session(config.user_id, config, db=db)
    
    # Provider initialization
    _ = await provider.start_session(config)
    
    # Construct WebSocket URL
    from app.config import get_settings
    settings = get_settings()
    
    if settings.WS_BASE_URL:
        ws_url = f"{settings.WS_BASE_URL.rstrip('/')}/api/v1/ws/session/{session.id}"
    else:
        base_url = str(request.base_url).replace("http://", "ws://").replace("https://", "wss://")
        ws_url = f"{base_url}api/v1/ws/session/{session.id}"
    
    return {
        "id": str(session.id),
        "state": session.state,
        "ws_url": ws_url
    }


@router.get("/{session_id}")
async def get_session(
    session_id: uuid.UUID,
    manager: Annotated[SessionManager, Depends(get_session_manager)],
    provider: Annotated[AIProvider, Depends(get_ai_provider)]
):
    """Retrieve session details and state."""
    session = await manager.get_session(session_id)
    
    # Get health/latency if available
    latency = 0
    if hasattr(provider, "get_latency"):
        try:
            latency = provider.get_latency(str(session_id))
        except:
            pass
            
    return {
        "id": str(session.id),
        "state": session.state,
        "user_id": str(session.user_id),
        "started_at": session.started_at,
        "health": {
            "latency_ms": latency,
            "status": "healthy" if session.state != "ended" else "closed"
        }
    }


@router.delete("/{session_id}")
async def delete_session(
    session_id: uuid.UUID,
    provider: Annotated[AIProvider, Depends(get_ai_provider)],
    manager: Annotated[SessionManager, Depends(get_session_manager)],
    db: Annotated[SupabaseService, Depends(get_supabase_service)]
):
    """End a session explicitly."""
    summary = await provider.end_session(str(session_id))
    final_summary = await manager.end_session(session_id, summary, db=db)
    
    return {
        "status": "ended",
        "summary": final_summary.model_dump()
    }


@router.get("/{session_id}/transcript")
async def get_transcript(
    session_id: uuid.UUID,
    manager: Annotated[SessionManager, Depends(get_session_manager)]
):
    """Get full transcript history for the session."""
    session = await manager.get_session(session_id)
    return {"session_id": str(session_id), "transcript": session.transcript}


@router.get("/{session_id}/summary")
async def get_summary(
    session_id: uuid.UUID,
    manager: Annotated[SessionManager, Depends(get_session_manager)]
):
    """Get AI-generated session summary."""
    session = await manager.get_session(session_id)
    return session.summary


@router.post("/{session_id}/generate-summary", response_model=CreativeSummary)
async def generate_creative_summary(
    session_id: uuid.UUID,
    manager: Annotated[SessionManager, Depends(get_session_manager)],
    generator: Annotated[CreativeSummaryGenerator, Depends(get_summary_generator)]
):
    """Trigger AI generation of a creative, interleaved session summary."""
    session = await manager.get_session(session_id)
    creative_summary = await generator.generate_summary(session)
    
    # Store it back in the session state for later retrieval
    session.summary = creative_summary
    
    return creative_summary
