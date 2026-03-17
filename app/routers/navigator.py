import base64
import json
from typing import Annotated, Literal, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from google.genai import types

from app.core.interfaces import VisionAnalyzer
from app.dependencies import get_vision_analyzer
from app.services.vision import GeminiVisionAnalyzer


logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/navigator", tags=["navigator"])


class NavigatorRequest(BaseModel):
    image: str = Field(..., description="Base64-encoded PNG screenshot of the current UI.")
    context: str = Field(..., description="High-level UI context, e.g. 'google-meet-join'.")


NavigatorStatus = Literal["joined", "pending", "continue"]


class NavigatorResponse(BaseModel):
    status: NavigatorStatus
    point: Optional[tuple[int, int]] = Field(
        default=None,
        description="(x, y) coordinates to click next, relative to the image.",
    )
    label: Optional[str] = Field(
        default=None,
        description="Semantic label for the UI target, e.g. 'join_button', 'name_input'.",
    )


@router.post("/calculate-action", response_model=NavigatorResponse)
async def calculate_action(
    payload: NavigatorRequest,
    vision: Annotated[VisionAnalyzer, Depends(get_vision_analyzer)],
) -> NavigatorResponse:
    """
    Decide the next UI action for an automation agent given a screenshot.

    The caller sends a base64-encoded PNG of the current Meet (or other) screen,
    and we delegate to the Gemini Vision backend to:
    - Recognize the current screen state.
    - Decide whether the meeting is already joined.
    - If not, choose a pixel to click and label it with a semantic tag.
    """
    try:
        image_bytes = base64.b64decode(payload.image)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid base64 image.")

    prompt = (
        "You are controlling an automated UI agent that needs to join a Google Meet.\n"
        "You are given a screenshot of the current screen.\n\n"
        "Return ONLY a JSON object with this exact schema:\n"
        "{\n"
        '  \"status\": \"joined\" | \"pending\" | \"continue\",\n'
        '  \"point\": [x, y] | null,\n'
        '  \"label\": \"<short_snake_case_label_or_null>\"\n'
        "}\n\n"
        "Definitions:\n"
        "  - status = \"joined\" if the participant is already inside the meeting.\n"
        "  - status = \"pending\" if some blocking dialog or loading screen is visible and\n"
        "    there is no obvious clickable element yet.\n"
        "  - status = \"continue\" if the agent should click something to progress\n"
        "    (for example a \"Join now\" button, a name input, an \"Ask to join\" button,\n"
        "    or a microphone/camera permission dialog).\n\n"
        "\"point\": If status == \"continue\", choose the single most important pixel\n"
        "  (x, y) that the agent should click next, measured from the top-left corner\n"
        "  of the image.\n"
        "\"label\": A short snake_case name for the target element, such as\n"
        "  \"join_button\", \"ask_to_join_button\", \"name_input\", \"permissions_allow_button\".\n\n"
        "Make your best guess even if you are uncertain.\n"
    )

    if isinstance(vision, GeminiVisionAnalyzer):
        try:
            response = await vision.client.aio.models.generate_content(
                model="gemini-3-flash-preview",
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                    prompt,
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            if not response.text:
                raise ValueError("Empty response from model")

            data = json.loads(response.text)
        except Exception as e:
            logger.error("Navigator vision call failed", error=str(e))
            raise HTTPException(status_code=502, detail="Navigator vision model error.")
    else:
        analysis = await vision.analyze_frame(image_bytes, payload.context)
        logger.info("Navigator fallback vision analysis", analysis=analysis.analysis)
        return NavigatorResponse(status="pending", point=None, label=None)

    status = data.get("status", "pending")
    point = data.get("point")
    label = data.get("label")

    if status not in ("joined", "pending", "continue"):
        status = "pending"

    if not isinstance(point, list) or len(point) != 2:
        point_tuple: Optional[tuple[int, int]] = None
    else:
        try:
            point_tuple = (int(point[0]), int(point[1]))
        except Exception:
            point_tuple = None

    if label is not None:
        label = str(label)

    return NavigatorResponse(status=status, point=point_tuple, label=label)

