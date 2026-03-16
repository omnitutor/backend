from abc import ABC, abstractmethod
from typing import AsyncIterator

from app.models.schemas import SessionConfig, VisionResult, SessionSummary, EmotionResult


class AIProvider(ABC):
    @abstractmethod
    async def start_session(self, config: SessionConfig) -> str:
        """Initialize an AI tutoring session and return provider session ID."""
        pass

    @abstractmethod
    async def send_audio(self, session_id: str, audio_chunk: bytes) -> AsyncIterator[bytes | dict]:
        """Stream audio in and receive AI response audio/transcripts out."""
        pass

    @abstractmethod
    async def send_frame(self, session_id: str, frame: bytes) -> VisionResult:
        """Send a screen/video frame for analysis."""
        pass

    @abstractmethod
    async def interrupt(self, session_id: str) -> None:
        """Perform user barge-in to stop current AI speaking."""
        pass

    @abstractmethod
    async def end_session(self, session_id: str) -> SessionSummary:
        """Terminate session and return synthesis/summary."""
        pass


class TranslationService(ABC):
    @abstractmethod
    async def translate_stream(self, text_stream: AsyncIterator[str], source: str, target: str) -> AsyncIterator[str]:
        """Translate conversational text in real-time."""
        pass


class EmotionDetector(ABC):
    @abstractmethod
    async def analyze_tone(self, audio_chunk: bytes) -> EmotionResult:
        """Analyze vocal tone to detect student/tutor emotions."""
        pass


class VisionAnalyzer(ABC):
    @abstractmethod
    async def analyze_frame(self, frame: bytes, context: str) -> VisionResult:
        """Interpret screen components in the context of tutoring."""
        pass
