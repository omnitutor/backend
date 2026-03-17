from __future__ import annotations
import structlog
from uuid import UUID, uuid4
from enum import Enum
from datetime import datetime
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from app.services.database import SupabaseService

from app.core.exceptions import SessionError
from app.models.schemas import SessionConfig, SessionSummary

logger = structlog.get_logger(__name__)

class SessionState(str, Enum):
    PENDING = "pending"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    INTERRUPTED = "interrupted"
    ENDED = "ended"

class Session:
    def __init__(self, user_id: str, config: SessionConfig):
        self.id = uuid4()
        self.user_id = user_id
        self.config = config
        self.state = SessionState.PENDING
        self.started_at = datetime.now()
        self.ended_at: Optional[datetime] = None
        self.transcript: list[dict] = []
        self.summary: Optional[SessionSummary] = None

    def add_transcript_entry(self, role: str, text: str):
        self.transcript.append({
            "role": role,
            "text": text,
            "timestamp": datetime.now().isoformat()
        })

class SessionManager:
    """
    Manages the lifecycle and state transitions of a tutoring session.
    """

    def __init__(self):
        # In memory state store.
        self.sessions: dict[UUID, Session] = {}
        
    async def create_session(self, user_id: str, config: SessionConfig, db: Optional[SupabaseService] = None) -> Session:
        session = Session(user_id=user_id, config=config)
        self.sessions[session.id] = session
        
        if db:
            await db.create_session(
                session_id=session.id,
                user_id=str(user_id),
                subject=config.subject,
                platform=config.platform
            )
            
        logger.info("Session created", session_id=str(session.id), state=session.state)
        return session

    async def get_session(self, session_id: UUID) -> Session:
        if session_id not in self.sessions:
            raise SessionError(f"Session {session_id} not found.")
        return self.sessions[session_id]

    async def transition(self, session_id: UUID, new_state: SessionState, db: Optional[SupabaseService] = None) -> None:
        session = await self.get_session(session_id)
        
        # Simple validation: cannot transition from ENDED
        if session.state == SessionState.ENDED:
            raise SessionError(f"Cannot transition from ENDED state.")
            
        old_state = session.state
        session.state = new_state
        
        if db:
            await db.update_session_status(session_id, new_state.value)
            
        logger.info("Session state transition", 
                    session_id=str(session_id), 
                    old_state=old_state, 
                    new_state=new_state)

    async def end_session(self, session_id: UUID, summary: Optional[SessionSummary] = None, db: Optional[SupabaseService] = None) -> SessionSummary:
        session = await self.get_session(session_id)
        session.state = SessionState.ENDED
        session.ended_at = datetime.now()
        session.summary = summary
        
        duration = int((session.ended_at - session.started_at).total_seconds())
        final_summary = summary or SessionSummary(
            session_id=str(session_id),
            duration_seconds=duration,
            transcript_word_count=sum(len(e["text"].split()) for e in session.transcript)
        )
        
        if db:
            await db.update_session_status(
                session_id, 
                SessionState.ENDED.value, 
                ended_at=session.ended_at,
                duration_seconds=duration
            )
            
        logger.info("Session ended", session_id=str(session_id))
        return final_summary

    async def get_active_sessions(self) -> list[Session]:
        return [s for s in self.sessions.values() if s.state != SessionState.ENDED]
