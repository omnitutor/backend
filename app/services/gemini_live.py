import asyncio
import uuid
import time
from typing import AsyncIterator

import structlog
from google import genai
from google.genai import types

from app.core.interfaces import AIProvider
from app.models.schemas import SessionConfig, VisionResult, SessionSummary
from app.core.exceptions import GeminiError

logger = structlog.get_logger(__name__)


class GeminiLiveSession:
    """Wrapper around a single active Gemini live connection."""
    def __init__(self, session_id: str, client_session):
        self.session_id = session_id
        self.client_session = client_session
        self.is_speaking = False
        self.latency_buffer: list[float] = []


class GeminiLiveProvider(AIProvider):
    """
    Implementation of AIProvider using the Google Gemini Live WebSocket API via google-genai.
    """

    def __init__(self, api_key: str):
        self.api_key = api_key
        # Initialize the global google-genai sync/async client
        self.client = genai.Client(api_key=self.api_key)
        
        # Local state dict representing active sessions tracking WS connections mapping API sessions
        self.active_sessions: dict[str, GeminiLiveSession] = {}

    def _get_system_instructions(self) -> types.Content:
        return types.Content(parts=[types.Part.from_text(
            "You are OmniTutor, an AI learning companion. You help students understand concepts "
            "by explaining clearly, asking guiding questions, and adapting to their level. "
            "You can see what the student shares on screen and respond to visual content."
        )])

    async def start_session(self, config: SessionConfig) -> str:
        session_id = f"gemini-session-{uuid.uuid4()}"
        logger.info("Starting Gemini session", subject=config.subject, session_id=session_id)
        try:
            # Establish WS connection using async client.aio.live.connect
            # Note: connect() returns an async context manager in google-genai 0.5.0+
            connect_manager = self.client.aio.live.connect(
                model="gemini-2.5-flash-native-audio-preview-12-2025",
                config=types.LiveConnectConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=config.voice_preset
                            )
                        )
                    ),
                    system_instruction=self._get_system_instructions(),
                    tools=[types.Tool(google_search=types.GoogleSearch())]
                )
            )
            client_session = await connect_manager.__aenter__()
            
            self.active_sessions[session_id] = GeminiLiveSession(
                session_id=session_id,
                client_session=client_session
            )
            return session_id
            
        except Exception as e:
            logger.error("Failed to connect to Gemini Live", error=str(e), session_id=session_id)
            raise GeminiError(f"Connection failed: {str(e)}") from e

    async def send_audio(self, session_id: str, audio_chunk: bytes) -> AsyncIterator[bytes | dict]:
        session = self._get_session(session_id)
        logger.debug("Sending audio chunk to Gemini", size=len(audio_chunk), session_id=session_id)
        
        start_time = time.time()
        
        try:
            # Send raw PCM 16kHz 16-bit mono audio
            await session.client_session.send(input=audio_chunk, end_of_turn=False)
            
            async for response in session.client_session.receive():
                # 1. Handle Transcripts (Student or AI)
                if response.server_content and response.server_content.model_turn:
                    for part in response.server_content.model_turn.parts:
                        if part.text:
                            yield {
                                "type": "transcript",
                                "role": "tutor",
                                "text": part.text,
                                "is_final": True # simple assumption for now
                            }
                        if part.inline_data:
                            # Record latency on first byte back
                            if start_time:
                                latency_ms = (time.time() - start_time) * 1000
                                session.latency_buffer.append(latency_ms)
                                if len(session.latency_buffer) > 50:
                                    session.latency_buffer.pop(0)
                                start_time = 0
                                
                            session.is_speaking = True
                            yield part.inline_data.data
                
                # Turn Complete
                if response.server_content and response.server_content.turn_complete:
                    session.is_speaking = False
                    yield {"type": "turn_complete"}

        except Exception as e:
            logger.error("Error streaming audio to/from Gemini", error=str(e), session_id=session_id)
            raise GeminiError(f"Stream error: {str(e)}") from e

    async def send_frame(self, session_id: str, frame: bytes) -> VisionResult:
        session = self._get_session(session_id)
        logger.debug("Sending video frame to Gemini", size=len(frame), session_id=session_id)
        
        try:
            # Note: in Gemini Live, images are sent as parts alongside the live session turn.
            # We use it asynchronously to track user screen.
            await session.client_session.send(
                input={"parts": [types.Part.from_bytes(data=frame, mime_type="image/jpeg")]}, 
                end_of_turn=False
            )
            
            # Since Vision in live stream mostly alters the LLM context, we mock the discrete VisionResult
            # as requested, as the actual live connection weaves screen awareness into conversational audio.
            return VisionResult(objects_detected=["screen_share"], references_screen=True)
            
        except Exception as e:
            logger.error("Error sending frame to Gemini", error=str(e), session_id=session_id)
            raise GeminiError(f"Vision error: {str(e)}") from e

    async def interrupt(self, session_id: str) -> None:
        session = self._get_session(session_id)
        logger.info("Interrupting Gemini session (Barge-in)", session_id=session_id)
        
        if session.is_speaking:
            try:
                 # Standard way to barge into Gemini Live involves sending end_of_turn or an explicit interrupt 
                await session.client_session.send(end_of_turn=True)
                session.is_speaking = False
            except Exception as e:
                logger.error("Error interrupting Gemini session", error=str(e), session_id=session_id)
                raise GeminiError(f"Interrupt error: {str(e)}") from e

    async def end_session(self, session_id: str) -> SessionSummary:
        session = self._get_session(session_id)
        logger.info("Ending Gemini session", session_id=session_id)
        
        try:
            # We must exit the context manager correctly
            await session.client_session.__aexit__(None, None, None)
        except Exception as e:
             logger.warning("Error closing Gemini session cleanly", error=str(e), session_id=session_id)
             
        # Cleanup
        self.active_sessions.pop(session_id, None)
        
        # We would typically retrieve a final synthesized summary. Mocking for now:
        return SessionSummary(
            session_id=session_id,
            subject="Completed Session",
            key_topics=["Topic 1", "Topic 2"],
            ai_notes="Session managed completely via async Gemini Live."
        )

    def get_latency(self, session_id: str) -> float:
        """Returns the rolling average latency in milliseconds."""
        session = self._get_session(session_id)
        if not session.latency_buffer:
            return 0.0
        return sum(session.latency_buffer) / len(session.latency_buffer)

    def _get_session(self, session_id: str) -> GeminiLiveSession:
        session = self.active_sessions.get(session_id)
        if not session:
             raise GeminiError(f"Session {session_id} is not active in this provider.")
        return session
