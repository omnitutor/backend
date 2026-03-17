import structlog
from typing import Any, Dict, List, Optional
from uuid import UUID
from datetime import datetime
from supabase import create_client, Client

logger = structlog.get_logger(__name__)

class SupabaseService:
    """
    Handles all interactions with Supabase: sessions, transcripts, and summaries.
    """

    def __init__(self, supabase_url: str, supabase_key: str):
        self.client: Client = create_client(supabase_url, supabase_key)

    async def create_session(self, session_id: UUID, user_id: UUID, subject: str, platform: Optional[str] = None) -> Dict[str, Any]:
        data = {
            "id": str(session_id),
            "user_id": str(user_id),
            "status": "pending",
            "platform": platform,
            "user_display_name": "Student", # Placeholder or from user profile
            "created_at": datetime.now().isoformat()
        }
        # supabase-py is synchronous underlyingly in some versions, 
        # but we wrap it for async compatibility or use .aio if available
        # The official supabase-py 2.x uses postgrest-py which can be async
        try:
            # Note: supabase-py 2.x supports async with .table().insert().execute() 
            # if initialized correctly or used properly.
            response = self.client.table("sessions").insert(data).execute()
            return response.data[0]
        except Exception as e:
            logger.error("Failed to create session in Supabase", error=str(e))
            return {}

    async def update_session_status(self, session_id: UUID, status: str, ended_at: Optional[datetime] = None, duration_seconds: Optional[int] = None) -> None:
        data: Dict[str, Any] = {"status": status}
        if ended_at:
            data["ended_at"] = ended_at.isoformat()
        if duration_seconds is not None:
            data["duration_seconds"] = duration_seconds

        try:
            self.client.table("sessions").update(data).eq("id", str(session_id)).execute()
        except Exception as e:
            logger.error("Failed to update session status in Supabase", error=str(e), session_id=str(session_id))

    async def add_transcript_entry(
        self, 
        session_id: UUID, 
        role: str, 
        original_text: str, 
        original_lang: str = "en",
        translated_text: Optional[str] = None,
        translated_lang: Optional[str] = None,
        emotion: Optional[str] = None,
        references_screen: bool = False,
        timestamp_ms: Optional[int] = None
    ) -> None:
        data = {
            "session_id": str(session_id),
            "role": role,
            "original_text": original_text,
            "original_lang": original_lang,
            "translated_text": translated_text,
            "translated_lang": translated_lang,
            "emotion": emotion,
            "references_screen": references_screen,
            "timestamp_ms": timestamp_ms or 0,
            "created_at": datetime.now().isoformat()
        }
        try:
            self.client.table("transcripts").insert(data).execute()
        except Exception as e:
            logger.error("Failed to add transcript entry to Supabase", error=str(e), session_id=str(session_id))

    async def save_summary(self, session_id: UUID, title: str, content: Any, audio_url: Optional[str] = None) -> None:
        data = {
            "session_id": str(session_id),
            "title": title,
            "content": content, # JSON field
            "audio_recap_url": audio_url,
            "created_at": datetime.now().isoformat()
        }
        try:
            self.client.table("session_summaries").insert(data).execute()
        except Exception as e:
            logger.error("Failed to save summary to Supabase", error=str(e), session_id=str(session_id))

    async def create_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Provide defaults if missing as the table doesn't have server-side defaults
            if "id" not in user_data or not user_data["id"]:
                import uuid
                user_data["id"] = str(uuid.uuid4())
            if "created_at" not in user_data or not user_data["created_at"]:
                user_data["created_at"] = datetime.now().isoformat()
                
            response = self.client.table("users").insert(user_data).execute()
            return response.data[0]
        except Exception as e:
            logger.error("Failed to create user in Supabase", error=str(e))
            return {}

    async def get_user(self, user_id: UUID) -> Optional[Dict[str, Any]]:
        try:
            response = self.client.table("users").select("*").eq("id", str(user_id)).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error("Failed to get user from Supabase", error=str(e), user_id=str(user_id))
            return None

    async def update_user(self, user_id: UUID, user_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            response = self.client.table("users").update(user_data).eq("id", str(user_id)).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            logger.error("Failed to update user in Supabase", error=str(e), user_id=str(user_id))
            return None

    async def delete_user(self, user_id: UUID) -> bool:
        try:
            self.client.table("users").delete().eq("id", str(user_id)).execute()
            return True
        except Exception as e:
            logger.error("Failed to delete user from Supabase", error=str(e), user_id=str(user_id))
            return False
