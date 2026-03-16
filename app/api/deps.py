from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from supabase import AsyncClient

from app.infrastructure.db.session import get_session
from app.infrastructure.external.supabase_client import supabase_manager

# ── SQLAlchemy session ────────────────────────────────────────────────────────
# Usage: async def my_endpoint(db: DbSession) -> ...
DbSession = Annotated[AsyncSession, Depends(get_session)]


# ── Supabase clients ──────────────────────────────────────────────────────────
async def _get_supabase_anon() -> AsyncClient:
    """Anon-key Supabase client — respects Row-Level Security."""
    return await supabase_manager.anon()


async def _get_supabase_admin() -> AsyncClient:
    """Service-role Supabase client — bypasses Row-Level Security."""
    return await supabase_manager.admin()


# Usage: async def my_endpoint(supa: SupabaseClient) -> ...
SupabaseClient = Annotated[AsyncClient, Depends(_get_supabase_anon)]

# Usage: async def admin_endpoint(supa: SupabaseAdmin) -> ...
SupabaseAdmin = Annotated[AsyncClient, Depends(_get_supabase_admin)]
