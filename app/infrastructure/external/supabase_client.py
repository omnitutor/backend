from __future__ import annotations

from functools import lru_cache

from supabase import AsyncClient, acreate_client

from app.config import get_settings


async def create_supabase_client(*, use_service_role: bool = False) -> AsyncClient:
    """
    Create and return an async Supabase client.

    Args:
        use_service_role: If True, uses the service-role key (bypasses RLS).
                          Use only in trusted server-side code.
                          If False, uses the anon key (respects RLS).
    """
    settings = get_settings()
    key = settings.SUPABASE_SERVICE_ROLE_KEY if use_service_role else settings.SUPABASE_ANON_KEY
    return await acreate_client(settings.SUPABASE_URL, key)


class SupabaseClientManager:
    """
    Lazily initialises async Supabase clients on first access.

    Usage (in FastAPI deps or use-cases):
        client = await supabase_manager.anon()    # respects RLS
        client = await supabase_manager.admin()   # bypasses RLS
    """

    def __init__(self) -> None:
        self._anon: AsyncClient | None = None
        self._admin: AsyncClient | None = None

    async def anon(self) -> AsyncClient:
        """Return the anon-key client (obeys Row-Level Security)."""
        if self._anon is None:
            self._anon = await create_supabase_client(use_service_role=False)
        return self._anon

    async def admin(self) -> AsyncClient:
        """Return the service-role client (bypasses Row-Level Security)."""
        if self._admin is None:
            self._admin = await create_supabase_client(use_service_role=True)
        return self._admin

    async def close(self) -> None:
        """Close open client sessions."""
        if self._anon:
            await self._anon.auth.close()
        if self._admin:
            await self._admin.auth.close()
        self._anon = None
        self._admin = None


# Module-level singleton — imported by lifespan and FastAPI deps.
supabase_manager = SupabaseClientManager()
