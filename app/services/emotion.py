import time
import structlog
import traceback

from google import genai
from google.genai import types

from app.core.interfaces import EmotionDetector
from app.models.schemas import EmotionResult
from app.core.exceptions import GeminiError

logger = structlog.get_logger(__name__)


class GeminiEmotionDetector(EmotionDetector):
    """
    Analyzes teaching tone via Gemini text/audio capabilities using rate limiting.
    """

    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.last_analysis_time = 0.0
        # 3 seconds rate limit to prevent flooding
        self.rate_limit_seconds = 3.0

    async def analyze_tone(self, audio_chunk: bytes) -> EmotionResult:
        now = time.time()
        if now - self.last_analysis_time < self.rate_limit_seconds:
             # Fast fail rate limit for emotion detector
             return EmotionResult(primary_emotion="Pending", confidence=0.0, timestamp=now)
             
        self.last_analysis_time = now
        logger.debug("Analyzing audio emotion via Gemini", chunk_size=len(audio_chunk))
        
        prompt = (
            "Classify the speaker's teaching tone from this segment into one of: "
            "[Confident, Questioning, Encouraging, Explaining, Confused, Enthusiastic]. "
            "Return ONLY the label and nothing else."
        )

        try:
             # Using Gemini 3 Flash Preview for reasoning-based audio analysis
             response = await self.client.aio.models.generate_content(
                model="gemini-3-flash-preview",
                contents=[
                    types.Part.from_bytes(data=audio_chunk, mime_type="audio/pcm"),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    temperature=0.1
                )
             )
             
             tone_detected = response.text.strip() if response.text else "neutral"
             
             return EmotionResult(
                 primary_emotion=tone_detected,
                 confidence=0.85, # In a more complex setup, we'd request logprobs
                 timestamp=now
             )
        except Exception as e:
            logger.error("Error analyzing tone", error=str(e), trace=traceback.format_exc())
            # Return neutral fallback rather than crashing the WebSocket
            return EmotionResult(
                 primary_emotion="neutral",
                 confidence=0.0,
                 timestamp=now
            )
