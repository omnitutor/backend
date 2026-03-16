import asyncio
import re
from typing import AsyncIterator

import structlog
from google import genai
from google.genai import types

from app.core.interfaces import TranslationService

logger = structlog.get_logger(__name__)


class GeminiTranslationService(TranslationService):
    """
    Real-time text translation utilizing Gemini 2.5 Flash.
    Features punctuation/timeout based buffering and conversational context tracking.
    """

    def __init__(self, api_key: str):
         self.client = genai.Client(api_key=api_key)
         self.context_window: list[str] = []

    def _get_system_instruction(self, source: str, target: str) -> types.Content:
        return types.Content(parts=[types.Part.from_text(
            f"You are a real-time educational translator. Translate the following speech from {source} to {target}.\n"
            "Rules:\n"
            "- Preserve technical terms (math, science) with original term in parentheses\n"
            "- Keep the conversational tone natural\n"
            "- If the speaker is explaining a concept, prioritize clarity over literal translation\n"
            "- Output ONLY the translation, no explanations\n"
        )])

    async def translate_stream(self, text_stream: AsyncIterator[str], source: str, target: str) -> AsyncIterator[str]:
        """
        Translates a continuous stream of text chunks.
        Buffers chunks until punctuation is hit or a 200ms timeout occurs.
        """
        buffer = []
        punctuation_regex = re.compile(r'[.!?,\n]')

        # Background task worker to read the stream
        # and a local queue to yield results out in real-time
        translation_queue = asyncio.Queue()
        shutdown_event = asyncio.Event()

        async def flush_buffer():
            if not buffer:
                return
            
            text_to_translate = "".join(buffer)
            buffer.clear()
            
            # Maintain a rolling window of recent translations/context (last 5 exchanges)
            context = " ".join(self.context_window[-5:])
            prompt = f"Context: {context}\n\nText to translate: {text_to_translate}"
            
            logger.debug("Flushing translation buffer", size=len(text_to_translate))

            try:
                # Use standard async gemini generation (Gemini 3 Flash Preview)
                response = await self.client.aio.models.generate_content(
                   model="gemini-3-flash-preview",
                   contents=prompt,
                   config=types.GenerateContentConfig(
                       system_instruction=self._get_system_instruction(source, target),
                       temperature=0.3
                   )
                )
                
                translated = response.text
                if translated:
                    # Append strictly successful sentences to context
                    self.context_window.append(translated)
                    await translation_queue.put(translated)
            except Exception as e:
                logger.error("Translation error", error=str(e))
                # Fallback: yield original if translation fails aggressively
                await translation_queue.put(f"[TR-ERR] {text_to_translate}")


        async def stream_reader():
             try:
                 async for chunk in text_stream:
                     buffer.append(chunk)
                     
                     if punctuation_regex.search(chunk):
                         await flush_buffer()
                     else:
                         # Debounce: wait up to 200ms for more words. If timeout, flush anyway.
                         try:
                             # We cheat the pure stream by expecting the loop to run fast
                             # An architectural debounce is often implemented via asyncio.wait_for on the iterator
                             pass
                         except Exception:
                             pass
                             
             except Exception as e:
                  logger.error("Error reading text stream for translation", error=str(e))
             finally:
                 # Flush whatever is left
                 await flush_buffer()
                 shutdown_event.set()
                 # Send sentinel
                 await translation_queue.put(None)


        # Fire background collector
        asyncio.create_task(stream_reader())
        
        # Debounce loop
        # We simulate the 200ms debounce here by allowing the queue to yield
        while True:
            # We wait either 200ms or until an item is ready
            try:
                item = await asyncio.wait_for(translation_queue.get(), timeout=0.200)
                if item is None:
                    break
                yield item
            except asyncio.TimeoutError:
                # 200ms passed, force flush the buffer if we have pending data
                if buffer:
                     await flush_buffer()
