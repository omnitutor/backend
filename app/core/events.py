from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from enum import Enum


class EventType(str, Enum):
    SESSION_STARTED = "session.started"
    SESSION_ENDED = "session.ended"
    TRANSCRIPT_RECEIVED = "transcript.received"
    HEALTH_METRIC_LOGGED = "health_metric.logged"
    EMOTION_DETECTED = "emotion.detected"
    BARGE_IN = "barge.in"


@dataclass
class DomainEvent:
    occurred_at: datetime


@dataclass
class SessionEvent(DomainEvent):
    session_id: UUID
    event_type: EventType
    payload: dict


@dataclass
class TranscriptEvent(DomainEvent):
    session_id: UUID
    role: str
    original_text: str
    translated_text: str | None = None


@dataclass
class HealthMetric(DomainEvent):
    session_id: UUID
    latency_ms: int
    vision_fps: int
    audio_sync_level: int


@dataclass
class BargeInEvent(DomainEvent):
    session_id: UUID
    interrupted_text: str | None = None
