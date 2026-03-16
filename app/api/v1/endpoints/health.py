from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.shared.schemas import BaseResponse

router = APIRouter()
settings = get_settings()


class HealthData(BaseResponse[dict[str, str]]):
    pass


@router.get(
    "/health",
    summary="Health check",
    description="Returns service status and version. Used by load balancers and monitoring.",
    response_model=BaseResponse[dict[str, str]],
)
async def health_check() -> BaseResponse[dict[str, str]]:
    return BaseResponse(
        data={
            "status": "ok",
            "version": settings.APP_VERSION,
            "environment": settings.APP_ENV,
        }
    )
