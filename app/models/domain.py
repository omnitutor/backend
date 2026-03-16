from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field
from typing import Literal

PlatformType = Literal["zoom", "meet", "teams"]
SessionStatus = Literal["pending", "connecting", "knocking", "denied", "restricted", "connected", "active", "completed", "failed"]

# Domain entities representing database tables

class User(BaseModel):
    id: UUID
    email: str
    display_name: str | None = None
    avatar_url: str | None = None
    created_at: datetime


class Session(BaseModel):
    id: UUID
    user_id: UUID
    meeting_link: str | None = None
    platform: PlatformType | None = None
    user_display_name: str | None = None
    status: SessionStatus = "pending"
    started_at: datetime | None = None
    ended_at: datetime | None = None
    duration_seconds: int | None = None
    created_at: datetime


class Transcript(BaseModel):
    id: UUID
    session_id: UUID
    role: Literal["tutor", "student", "ai"]
    original_lang: str | None = None
    original_text: str | None = None
    translated_text: str | None = None
    translated_lang: str | None = None
    emotion: Literal["encouraging", "urgent", "confused", "excited", "neutral"] | None = None
    references_screen: bool = False
    timestamp_ms: int | None = None
    created_at: datetime


class HealthSnapshot(BaseModel):
    id: UUID
    session_id: UUID
    latency_ms: int | None = None
    vision_fps: int | None = None
    vision_resolution: str | None = None
    audio_sync_level: int | None = None
    emotion_state: str | None = None
    recorded_at: datetime
