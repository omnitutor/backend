from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from app.infrastructure.db.session import sessionmanager
from app.infrastructure.external.supabase_client import supabase_manager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Manage application lifecycle.

    Startup:
      - Initialise async SQLAlchemy connection pool (Supabase Postgres).
      - Supabase clients are lazily initialised on first use.

    Shutdown:
      - Close DB pool and Supabase client sessions gracefully.
    """
    # DB pool (SQLAlchemy → Supabase Postgres via asyncpg)
    await sessionmanager.init()

    yield

    # Tear down
    await sessionmanager.close()
    await supabase_manager.close()
