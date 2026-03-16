import pytest
import uuid

from app.models.schemas import SessionConfig
from app.services.gemini_live import GeminiLiveProvider

@pytest.fixture
def provider():
    return GeminiLiveProvider(api_key="mock_key")

@pytest.mark.asyncio
async def test_start_session(provider):
    config = SessionConfig(
        user_id=uuid.uuid4(),
        platform="zoom",
        subject="Math Calculus"
    )
    
    provider_id = await provider.start_session(config)
    assert "gemini-session-" in provider_id

@pytest.mark.asyncio
async def test_send_audio(provider):
    chunks = []
    async for response in provider.send_audio("mock_session", b"test_audio_data"):
        chunks.append(response)
        
    assert len(chunks) > 0
    assert chunks[0] == b"mock AI audio response"
