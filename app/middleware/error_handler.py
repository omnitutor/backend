from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import structlog

from app.core.exceptions import OmniTutorError, SessionError, ValidationError

logger = structlog.get_logger(__name__)

def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ValidationError)
    async def validation_error_handler(request: Request, exc: ValidationError):
        logger.warning("Validation error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=400,
            content={"error": "validation_error", "message": str(exc)},
        )

    @app.exception_handler(SessionError)
    async def session_error_handler(request: Request, exc: SessionError):
        logger.error("Session error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=409,
            content={"error": "session_error", "message": str(exc)},
        )

    @app.exception_handler(OmniTutorError)
    async def global_domain_error_handler(request: Request, exc: OmniTutorError):
        logger.error("Domain logic error", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=422,
            content={"error": "domain_error", "message": str(exc)},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled exception", error=str(exc), path=request.url.path)
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error", "message": "An unexpected error occurred."},
        )
