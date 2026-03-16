import time
import json
import structlog
import traceback

from google import genai
from google.genai import types

from app.core.interfaces import VisionAnalyzer
from app.models.schemas import VisionResult
from app.core.exceptions import VisionError

logger = structlog.get_logger(__name__)


class GeminiVisionAnalyzer(VisionAnalyzer):
    """
    Analyzes student video frames or screen shares using Gemini Vision.
    Rate limited to 1 FPS.
    """

    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)
        self.last_analysis_time = 0.0
        self.rate_limit_seconds = 1.0

    async def analyze_frame(self, frame: bytes, context: str) -> VisionResult:
        now = time.time()
        if now - self.last_analysis_time < self.rate_limit_seconds:
            # Drop frame due to rate limit constraints
            return VisionResult(
                analysis="Frame skipped (Rate limited)",
                references_screen=True
            )
            
        self.last_analysis_time = now
        logger.debug("Analyzing video frame via Gemini", size=len(frame), context=context)

        prompt = (
            "The student is sharing their screen/homework. Describe what you see and identify "
            "any problems, equations, or concepts that need explanation.\n\n"
            "Respond ONLY with a valid JSON object matching this schema:\n"
            "{\n"
            "  \"analysis\": \"<string>\",\n"
            "  \"objects_detected\": [\"<list of strings>\"],\n"
            "  \"suggestions\": [\"<list of pedagogical suggestions>\"]\n"
            "}"
        )

        try:
             response = await self.client.aio.models.generate_content(
                model="gemini-3-flash-preview",
                contents=[
                    types.Part.from_bytes(data=frame, mime_type="image/jpeg"),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2
                )
             )
             
             if not response.text:
                 raise VisionError("Empty response from Vision model")
                 
             data = json.loads(response.text)
             
             return VisionResult(
                 analysis=data.get("analysis", ""),
                 objects_detected=data.get("objects_detected", []),
                 suggestions=data.get("suggestions", []),
                 educational_context=data.get("analysis", ""),
                 references_screen=True
             )
             
        except Exception as e:
            logger.error("Error analyzing frame", error=str(e), trace=traceback.format_exc())
            return VisionResult(
                analysis="Error processing screen share.",
                references_screen=True
            )
