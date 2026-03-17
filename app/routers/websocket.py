import asyncio
import json
import uuid
import base64
from typing import Annotated, Optional

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends

from app.core.interfaces import AIProvider, TranslationService, EmotionDetector, VisionAnalyzer
from app.services.session_manager import SessionManager
from app.dependencies import (
    get_ai_provider, get_session_manager, get_translation_service, 
    get_emotion_detector, get_vision_analyzer, get_supabase_service
)
from app.services.database import SupabaseService

logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/ws", tags=["websocket"])


async def session_websocket_core(
    websocket: WebSocket, 
    session_id: str,
    provider: AIProvider,
    manager: SessionManager,
    translation_svc: TranslationService,
    emotion_det: EmotionDetector,
    vision_analyzer: VisionAnalyzer,
    db: SupabaseService,
):
    """
    Core bidirectional WebSocket handler for real-time audio and events.
    This function is shared by both the legacy /ws/session/{id} endpoint
    and the newer /sessions/{id}/ws endpoint exposed via the sessions router.
    """

    try:
        session_uuid = uuid.UUID(session_id)
        # Advance state. In production, we ensure we don't connect a closed session
        session = manager.sessions.get(session_uuid)
        if not session:
            await websocket.close(code=1008, reason="Session not found")
            return
            
        from app.services.session_manager import SessionState
        if session.state == SessionState.PENDING:
            await manager.transition(session_uuid, SessionState.CONNECTING, db=db)
            await manager.transition(session_uuid, SessionState.CONNECTED, db=db)
            
    except ValueError:
        await websocket.close(code=1008, reason="Invalid session UUID")
        return
        
    await websocket.accept()
    logger.info("Client connected via WebSocket", session_id=session_id)
    
    # Store provider's internal session ID references
    gemini_session_id: Optional[str] = None

    # Conversation / translation state
    current_language: str = session.config.language
    target_language: Optional[str] = session.config.target_language
    mic_on: bool = True
    speaking: bool = False
    listening: bool = True
    barge_in_active: bool = False

    # We will use an asyncio.Queue to ferry audio yielded by the AIProvider back to the client
    audio_queue: asyncio.Queue[bytes] = asyncio.Queue()

    # Event tracking cancellation
    shutdown_event = asyncio.Event()

    # --- 1. RECEIVER TASK ---
    async def receiver_task():
        nonlocal gemini_session_id
        try:
            while not shutdown_event.is_set():
                # We can receive either JSON strings or raw binary PCM
                message = await websocket.receive()
                
                if message.get("type") == "websocket.disconnect":
                    logger.info("Client disconnected WS protocol", session_id=session_id)
                    shutdown_event.set()
                    break

                if "bytes" in message:
                    # Raw PCM audio frame
                    if not mic_on:
                        continue

                    if gemini_session_id:
                        # Feed the audio stream directly to the provider. 
                        async for response in provider.send_audio(gemini_session_id, message["bytes"]):
                            if isinstance(response, bytes):
                                await audio_queue.put(response)
                            elif isinstance(response, dict):
                                if response.get("type") == "transcript":
                                    # Forward transcript to client
                                    await websocket.send_json(response)
                                    # Save to Session and Database
                                    session.add_transcript_entry(response["role"], response["text"])
                                    await db.add_transcript_entry(
                                        session_id=session_uuid,
                                        role=response["role"],
                                        original_text=response["text"]
                                    )
                            
                        # Also spawn background emotion detection
                        asyncio.create_task(detect_emotion(message["bytes"]))
                            
                elif "text" in message:
                    try:
                        data = json.loads(message["text"])
                        msg_type = data.get("type")
                        
                        if msg_type == "start":
                            from app.models.schemas import SessionConfig
                            config = SessionConfig(
                                user_id=session_uuid,
                                subject="Tutor Session", # from db theoretically
                                language=data.get("config", {}).get("language", "en"),
                                target_language=data.get("config", {}).get("target_language"),
                                enable_vision=data.get("config", {}).get("enable_vision", False)
                            )
                            gemini_session_id = await provider.start_session(config)
                            
                        elif msg_type == "audio":
                            if not mic_on:
                                continue
                            if gemini_session_id:
                                raw_audio = base64.b64decode(data["data"])
                                async for response in provider.send_audio(gemini_session_id, raw_audio):
                                    if isinstance(response, bytes):
                                        await audio_queue.put(response)
                                    elif isinstance(response, dict) and response.get("type") == "transcript":
                                        await websocket.send_json(response)
                                        session.add_transcript_entry(response["role"], response["text"])
                                        await db.add_transcript_entry(
                                            session_id=session_uuid,
                                            role=response["role"],
                                            original_text=response["text"]
                                        )
                                asyncio.create_task(detect_emotion(raw_audio))
                                    
                        elif msg_type == "interrupt" or msg_type == "barge_in":
                            if gemini_session_id:
                                await provider.interrupt(gemini_session_id)
                                import time
                                barge_in_active_local = True
                                await websocket.send_json({
                                    "type": "state",
                                    "speaking": False,
                                    "listening": True,
                                    "barge_in": True
                                })
                                
                        elif msg_type == "frame":
                            if gemini_session_id:
                                frame_data = base64.b64decode(data["data"])
                                # Send to vision analyzer AND Gemini if enabled
                                # They operate concurrently
                                v_result = await vision_analyzer.analyze_frame(frame_data, "tutoring context")
                                await provider.send_frame(gemini_session_id, frame_data)
                                
                                await websocket.send_json({
                                    "type": "vision",
                                    "analysis": v_result.educational_context or "Analyzing screen...",
                                    "highlights": v_result.objects_detected
                                })
                                
                        elif msg_type == "mic_on":
                            mic_on = True
                            listening = True
                            await websocket.send_json({
                                "type": "state",
                                "speaking": speaking,
                                "listening": listening,
                                "barge_in": barge_in_active
                            })

                        elif msg_type == "mic_off":
                            mic_on = False
                            listening = False
                            await websocket.send_json({
                                "type": "state",
                                "speaking": False,
                                "listening": listening,
                                "barge_in": barge_in_active
                            })

                        elif msg_type == "set_language":
                            new_lang = data.get("language")
                            if isinstance(new_lang, str):
                                current_language = new_lang
                            await websocket.send_json({
                                "type": "state",
                                "speaking": speaking,
                                "listening": listening,
                                "barge_in": barge_in_active
                            })

                        elif msg_type == "end":
                            shutdown_event.set()
                            
                    except json.JSONDecodeError:
                        logger.warning("Invalid JSON received", session_id=session_id)
                        
        except WebSocketDisconnect:
            logger.info("Client disconnected WS explicitly", session_id=session_id)
            shutdown_event.set()
        except Exception as e:
            logger.exception("Receiver task error", error=str(e), session_id=session_id)
            shutdown_event.set()

    # Helper for background emotion detection
    async def detect_emotion(audio_chunk: bytes):
        try:
            result = await emotion_det.analyze_tone(audio_chunk)
            if not shutdown_event.is_set():
                await websocket.send_json({
                    "type": "emotion",
                     "tone": result.primary_emotion,
                     "confidence": result.confidence
                })
        except Exception as e:
             logger.debug("Emotion task error", error=str(e))


    # --- 2. SENDER TASK ---
    async def sender_task():
        while not shutdown_event.is_set():
            try:
                chunk = await asyncio.wait_for(audio_queue.get(), timeout=1.0)
                # Send the Gemini output audio as base64 JSON as per protocol requirements,
                await websocket.send_json({
                    "type": "audio",
                    "data": base64.b64encode(chunk).decode("utf-8")
                })
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                if not shutdown_event.is_set():
                    logger.exception("Sender task error", error=str(e))
                break

    # --- 3. HEALTH + STATE EMITTER TASK ---
    async def health_task():
        try:
            while not shutdown_event.is_set():
                await asyncio.sleep(2.0)
                
                # Retrieve specific Gemini latency if session started
                latency = 0
                gemini_status = "idle"
                if gemini_session_id:
                    # Specific to GeminiLiveProvider but via interface if cast
                    if hasattr(provider, "get_latency"):
                        latency = provider.get_latency(gemini_session_id)
                    gemini_status = "ok"
                        
                await websocket.send_json({
                    "type": "health",
                    "latency_ms": int(latency),
                    "vision_fps": 1, # placeholder
                    "audio_sync": "good",
                    "emotion_state": "analyzing",
                    "gemini_status": gemini_status
                })

                # Emit current conversational state snapshot expected by HUD/Studio
                await websocket.send_json({
                    "type": "state",
                    "speaking": speaking,
                    "listening": listening,
                    "barge_in": barge_in_active
                })
        except Exception as e:
            if not shutdown_event.is_set():
                 logger.exception("Health emitter task error", error=str(e))

    # --- RUN CONCURRENTLY ---
    tasks = [
        asyncio.create_task(receiver_task()),
        asyncio.create_task(sender_task()),
        asyncio.create_task(health_task())
    ]
    
    try:
        # Wait until one of the tasks returns/errors, or shutdown_event breaks them
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        
        # Shutdown others
        shutdown_event.set()
        for t in pending:
            t.cancel()
            
    except Exception as e:
         logger.error("Error in websocket task gather", error=str(e))
         
    finally:
        # CLEANUP
        logger.info("Cleaning up WebSocket session", session_id=session_id)
        if gemini_session_id:
            try:
                summary = await provider.end_session(gemini_session_id)
                await manager.end_session(session_uuid, summary, db=db)
                
                # Attempt to send final summary before hard close
                try:
                    await websocket.send_json({
                        "type": "session_ended",
                        "summary": summary.model_dump()
                    })
                except:
                    pass
            except Exception as e:
                logger.error("Cleanup error", error=str(e))
                
        try:
            await websocket.close()
        except Exception:
            pass


@router.websocket("/session/{session_id}")
async def session_websocket(
    websocket: WebSocket, 
    session_id: str,
    provider: Annotated[AIProvider, Depends(get_ai_provider)],
    manager: Annotated[SessionManager, Depends(get_session_manager)],
    translation_svc: Annotated[TranslationService, Depends(get_translation_service)],
    emotion_det: Annotated[EmotionDetector, Depends(get_emotion_detector)],
    vision_analyzer: Annotated[VisionAnalyzer, Depends(get_vision_analyzer)],
    db: Annotated[SupabaseService, Depends(get_supabase_service)]
):
    """
    Backwards-compatible WebSocket entrypoint under /api/v1/ws/session/{id}.
    """
    await session_websocket_core(
        websocket=websocket,
        session_id=session_id,
        provider=provider,
        manager=manager,
        translation_svc=translation_svc,
        emotion_det=emotion_det,
        vision_analyzer=vision_analyzer,
        db=db,
    )
