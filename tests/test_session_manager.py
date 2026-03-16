import pytest
import uuid

from app.services.session_manager import SessionManager
from app.core.exceptions import SessionError

@pytest.fixture
def manager():
    return SessionManager()

@pytest.mark.asyncio
async def test_session_lifecycle(manager):
    user_id = uuid.uuid4()
    
    # Create
    session_id = await manager.create_session(user_id)
    assert manager.active_sessions[session_id] == "pending"
    
    # Knock
    await manager.knock(session_id)
    assert manager.active_sessions[session_id] == "knocking"
    
    # Connect
    await manager.connect(session_id)
    assert manager.active_sessions[session_id] == "connected"
    
    # End
    await manager.end(session_id)
    assert manager.active_sessions[session_id] == "ended"

@pytest.mark.asyncio
async def test_invalid_transition(manager):
    user_id = uuid.uuid4()
    session_id = await manager.create_session(user_id)
    
    # Try to connect without knocking
    with pytest.raises(SessionError) as exc_info:
        await manager.connect(session_id)
    assert "Expected knocking" in str(exc_info.value)
