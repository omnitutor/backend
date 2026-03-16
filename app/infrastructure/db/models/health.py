from __future__ import annotations

from datetime import datetime
from uuid import UUID as PyUUID

from sqlalchemy import String, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID

from app.infrastructure.db.base import Base


class HealthSnapshot(Base):
    __tablename__ = "health_snapshots"

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    session_id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    vision_fps: Mapped[int | None] = mapped_column(Integer)
    vision_resolution: Mapped[str | None] = mapped_column(String(50))
    audio_sync_level: Mapped[int | None] = mapped_column(Integer)
    emotion_state: Mapped[str | None] = mapped_column(String(50))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<HealthSnapshot(id={self.id}, session_id={self.session_id})>"
