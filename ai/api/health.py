"""Liveness and readiness endpoints."""

from typing import Annotated, Any, Dict
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from ai.api.dependencies import get_container
from ai.config.container import ApplicationContainer
from ai.config.logging import get_logger

router = APIRouter(tags=["health"])


def get_database_status(request: Request) -> str:
    """Check the database and return "connected", "unavailable" or "not_checked"."""

    # Only the backend sets this check. The standalone AI service has no database.
    check_database = getattr(request.app.state, "check_database", None)
    if check_database is None:
        return "not_checked"
    try:
        check_database()
    except Exception as exc:
        get_logger("health").warning("database_check_failed", error=str(exc))
        return "unavailable"
    return "connected"


DatabaseStatus = Annotated[str, Depends(get_database_status)]


@router.get("/health")
def health(
    response: Response,
    database_status: DatabaseStatus,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> Dict[str, Any]:
    """Return liveness and configuration health status, with a 503 if the database is down."""

    if database_status == "unavailable":
        response.status_code = 503

    elevenlabs_status = "ready" if container.elevenlabs_service.is_configured() else "unconfigured"
    gemini_status = "ready" if container.settings.gemini_api_key else "unconfigured"

    return {
        "status": "unavailable" if database_status == "unavailable" else "healthy",
        "service": container.settings.app_name,
        "version": container.settings.app_version,
        "environment": container.settings.app_env.value,
        "ai": "ready",
        "database": database_status,
        "elevenlabs": elevenlabs_status,
        "gemini": gemini_status,
        "dependencies": {
            "elevenlabs": {"status": elevenlabs_status},
            "gemini": {"status": gemini_status},
        },
    }



@router.get("/ready")
async def readiness(
    database_status: DatabaseStatus,
    container: Annotated[ApplicationContainer, Depends(get_container)],
) -> Dict[str, Any]:
    """Check readiness across vector store, DB persistence, Gemini LLM, and ElevenLabs."""

    dependencies: Dict[str, Any] = {}
    is_ready = True
    degraded_reasons = []

    # Check vector store
    try:
        count = await container.vector_store.count()
        dependencies["chroma"] = {"status": "healthy", "detail": f"{count} indexed chunks"}
    except Exception as exc:
        dependencies["chroma"] = {"status": "unavailable", "detail": str(exc)}
        is_ready = False
        degraded_reasons.append("Vector store unavailable")

    if database_status == "unavailable":
        is_ready = False
        degraded_reasons.append("Database unavailable")

    # Check ElevenLabs configuration
    if container.elevenlabs_service.is_configured():
        dependencies["elevenlabs"] = {"status": "ready", "detail": "API key configured"}
    else:
        dependencies["elevenlabs"] = {"status": "unconfigured", "detail": "Missing ELEVENLABS_API_KEY"}

    # Check Gemini configuration
    if container.settings.gemini_api_key:
        dependencies["gemini"] = {"status": "ready", "model": container.settings.gemini_model}
    else:
        dependencies["gemini"] = {"status": "unconfigured", "detail": "Missing GEMINI_API_KEY"}

    if is_ready:
        return {
            "status": "healthy",
            "ai": "ready",
            "database": database_status,
            "elevenlabs": dependencies["elevenlabs"]["status"],
            "dependencies": dependencies,
        }
    else:
        return JSONResponse(
            status_code=503 if database_status == "unavailable" else 200,
            content={
                "status": "degraded",
                "ai": "degraded",
                "database": database_status,
                "reason": ", ".join(degraded_reasons),
                "dependencies": dependencies,
            },
        )


__all__ = ["router"]
