from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

# Ensure you have UUID support in postgres models if using direct DB types
from uuid import UUID

# Shared enums or types if needed.
PlatformType = Literal["zoom", "meet", "teams"]
SessionStatus = Literal["pending", "connecting", "knocking", "denied", "restricted", "connected", "active", "completed", "failed"]


class SessionConfig(BaseModel):
    # NOTE: Allow arbitrary user identifiers (e.g. 'anonymous' from localStorage)
    # instead of enforcing a UUID format, so the frontend can start sessions
    # without first creating a persisted User record.
    user_id: str
    platform: PlatformType | None = None
    subject: str = Field(..., description="Subject for the tutoring session")
    tutor_name: str | None = None
    meeting_link: str | None = None
    language: str = "en"
    target_language: str | None = None
    enable_vision: bool = False
    voice_preset: str = "Aoede"
    join_mode: str = "guest"


class VisionResult(BaseModel):
    analysis: str | None = None
    objects_detected: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    educational_context: str | None = None
    references_screen: bool = False

class EmotionResult(BaseModel):
    primary_emotion: str
    confidence: float
    timestamp: float

class SessionSummary(BaseModel):
    session_id: str
    duration_seconds: int = 0
    transcript_word_count: int = 0
    key_topics: list[str] = Field(default_factory=list)
    ai_notes: str | None = None

class SummarySection(BaseModel):
    type: Literal["text", "diagram", "key_moment", "quiz"]
    content: str
    image_url: str | None = None
    timestamp: float | None = None

class CreativeSummary(BaseModel):
    title: str
    sections: list[SummarySection]
    audio_recap_url: str | None = None


class UserBase(BaseModel):
    email: str
    display_name: str | None = None
    avatar_url: str | None = None

class UserCreate(UserBase):
    pass

class UserUpdate(BaseModel):
    email: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None

class UserPublic(UserBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True
