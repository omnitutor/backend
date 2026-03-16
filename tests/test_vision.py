import pytest

from app.services.vision import GeminiVisionAnalyzer
from app.models.schemas import VisionResult

@pytest.fixture
def analyzer():
    return GeminiVisionAnalyzer()

@pytest.mark.asyncio
async def test_analyze_frame(analyzer):
    result = await analyzer.analyze_frame(b"fake_image_data", "Context")
    
    assert isinstance(result, VisionResult)
    assert result.references_screen is True
    assert "textbook" in result.objects_detected
