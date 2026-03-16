import pytest
from fastapi.testclient import TestClient
from websockets.exceptions import ConnectionClosed

from app.main import create_app
from app.dependencies import get_ai_provider, get_session_manager

import asyncio
from unittest.mock import AsyncMock, MagicMock
import json
import base64
import uuid


@pytest.fixture
def mock_provider():
    provider = AsyncMock()
    provider.start_session = AsyncMock(return_value="mock-gemini-session")
    
    async def mock_send_audio(session_id, chunk):
        yield b"mock response"
    provider.send_audio = mock_send_audio
    return provider


@pytest.fixture
def app_client(mock_provider):
    app = create_app()
    app.dependency_overrides[get_ai_provider] = lambda: mock_provider
    return TestClient(app)


def test_websocket_connects_and_starts(app_client, mock_provider):
    # Real session manager instance
    manager = get_session_manager()
    session_id = str(uuid.uuid4())
    
    # Pre-populate state 
    manager.active_sessions[uuid.UUID(session_id)] = "pending"
    
    with app_client.websocket_connect(f"/api/v1/ws/session/{session_id}") as websocket:
        # Send a JSON start message
        start_msg = {
            "type": "start",
            "config": {"language": "en"}
        }
        websocket.send_json(start_msg)
        
        # Verify provider.start_session was called via the mock
        mock_provider.start_session.assert_called_once()
        
        # Health metric should periodically run, so wait slightly and check
        response = websocket.receive_json()
        assert response["type"] == "health"
        assert "latency_ms" in response
