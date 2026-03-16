from __future__ import annotations

from datetime import datetime
from uuid import UUID as PyUUID
from typing import Literal

from sqlalchemy import String, DateTime, ForeignKey, Integer, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID

from app.infrastructure.db.base import Base


class Transcript(Base):
    __tablename__ = "transcripts"

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    session_id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False) # tutor, student, ai
    original_lang: Mapped[str | None] = mapped_column(String(10))
    original_text: Mapped[str | None] = mapped_column(Text)
    translated_text: Mapped[str | None] = mapped_column(Text)
    translated_lang: Mapped[str | None] = mapped_column(String(10))
    emotion: Mapped[str | None] = mapped_column(String(50))
    references_screen: Mapped[bool] = mapped_column(Boolean, default=False)
    timestamp_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Transcript(id={self.id}, session_id={self.session_id}, role={self.role})>"
