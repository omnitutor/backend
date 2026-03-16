import json
import structlog
from typing import List, Optional, Any
from google import genai
from google.genai import types

from app.models.schemas import CreativeSummary, SummarySection
from app.services.session_manager import Session
from app.services.database import SupabaseService

logger = structlog.get_logger(__name__)

class CreativeSummaryGenerator:
    """
    Generates a creative, multimodal session summary using Gemini.
    Interleaves narrative, diagrams, key moments, and quizzes.
    """

    def __init__(self, api_key: str, db: Optional[SupabaseService] = None):
        self.client = genai.Client(api_key=api_key)
        self.db = db

    async def generate_summary(self, session: Session) -> CreativeSummary:
        """
        Uses the session transcript and vision context to generate a creative summary.
        """
        logger.info("Generating creative summary", session_id=str(session.id))

        # Prepare context: Transcript and a selection of captured frames (mocked for now)
        transcript_text = "\n".join([f"{e['role']}: {e['text']}" for e in session.transcript])
        
        # System instruction for creative storyteller
        system_instruction = (
            "You are a Creative Storyteller and Educator. Your goal is to summarize a tutoring session "
            "into an engaging, interleaved multimodal report.\n\n"
            "Output a JSON object with the following structure:\n"
            "{\n"
            "  \"title\": \"Engaging title for the session\",\n"
            "  \"sections\": [\n"
            "    {\n"
            "      \"type\": \"text\" | \"diagram\" | \"key_moment\" | \"quiz\",\n"
            "      \"content\": \"Markdown text for narrative OR description of the diagram OR the quiz content\",\n"
            "      \"image_prompt\": \"If type is diagram, provide a detailed prompt for generating this illustration\"\n"
            "    }\n"
            "  ]\n"
            "}\n\n"
            "Include:\n"
            "1. A narrative recap of what was learned.\n"
            "2. At least one conceptual diagram description.\n"
            "3. A 'Key Moment' highlighting a breakthrough.\n"
            "4. A 3-question mini-quiz."
        )

        prompt = f"Session Subject: {session.config.subject}\n\nTranscript:\n{transcript_text}"

        try:
            # Use Gemini 2.0 Pro or Flash for high-quality structured output
            response = await self.client.aio.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    temperature=0.7
                )
            )

            if not response.text:
                raise Exception("Empty response from Gemini")

            data = json.loads(response.text)
            
            sections = []
            for s in data.get("sections", []):
                # Map prompt to image_url placeholder for now
                image_url = None
                if s.get("type") == "diagram":
                     # In a real app, you'd trigger an Image Gen model here
                     image_url = f"https://placehold.co/600x400?text=Diagram:+{s.get('image_prompt', 'Concept')[:20]}"
                
                sections.append(SummarySection(
                    type=s.get("type"),
                    content=s.get("content"),
                    image_url=image_url,
                    timestamp=None
                ))

            # Audio recap URL - in a real app, generate TTS for the narrative
            audio_recap_url = f"https://api.omnitutor.ai/v1/sessions/{session.id}/recap.mp3"

            summary = CreativeSummary(
                title=data.get("title", "Session Recap"),
                sections=sections,
                audio_recap_url=audio_recap_url
            )

            if self.db:
                await self.db.save_summary(
                    session_id=session.id,
                    title=summary.title,
                    content=data, # Save the raw JSON structure
                    audio_url=audio_recap_url
                )

            return summary

        except Exception as e:
            logger.error("Error generating creative summary", error=str(e))
            # Fallback summary
            return CreativeSummary(
                title=f"Recap: {session.config.subject}",
                sections=[
                    SummarySection(type="text", content="We couldn't generate a creative summary this time, but keep on learning!")
                ]
            )
