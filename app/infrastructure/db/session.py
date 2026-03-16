from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings


class DatabaseSessionManager:
    """
    Manages the async SQLAlchemy engine and session factory.

    Usage:
        await sessionmanager.init()   # on startup
        await sessionmanager.close()  # on shutdown

    Per-request sessions are obtained via the `get_session` dependency.
    """

    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    async def init(self) -> None:
        settings = get_settings()
        self._engine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.DEBUG,
            pool_pre_ping=True,
        )
        self._session_factory = async_sessionmaker(
            self._engine,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

    async def close(self) -> None:
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        if not self._session_factory:
            raise RuntimeError("DatabaseSessionManager not initialised. Call init() first.")
        async with self._session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[AsyncConnection]:
        if not self._engine:
            raise RuntimeError("DatabaseSessionManager not initialised. Call init() first.")
        async with self._engine.begin() as connection:
            yield connection


# Module-level singleton — imported by lifespan and deps.
sessionmanager = DatabaseSessionManager()


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency that yields a per-request async DB session."""
    async with sessionmanager.session() as session:
        yield session
