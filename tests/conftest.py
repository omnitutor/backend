from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import create_app
from app.infrastructure.db.session import sessionmanager


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest_asyncio.fixture(scope="session")
async def app():
    """
    Create a fresh FastAPI app for the session.
    Uses an in-memory SQLite DB so no real Postgres is needed.
    """
    import os
    os.environ.setdefault(
        "DATABASE_URL", "sqlite+aiosqlite:///:memory:"
    )
    # Manually initialise the session manager pointing to SQLite.
    await sessionmanager.init()
    application = create_app()
    yield application
    await sessionmanager.close()


@pytest_asyncio.fixture
async def client(app) -> AsyncClient:
    """Async HTTP test client bound to the FastAPI app."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
