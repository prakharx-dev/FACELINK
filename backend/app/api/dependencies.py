"""FastAPI dependency providers."""

from collections.abc import AsyncIterator

from fastapi import Depends, Header, HTTPException, status

from app.core.database import get_database
from app.core.security import decode_token
from app.repositories.mongo import MongoRepository
from app.services.ai_engine import AIEngineClient
from app.services.services import AuthService, AnalyticsService, CaseService, MapService, MatchService, NotificationService, SightingService
from app.services.surveillance import LiveSurveillanceService
from app.core.config import get_settings

_surveillance_service: LiveSurveillanceService | None = None


async def get_current_officer(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    payload = decode_token(authorization.split(" ", 1)[1])
    officer = await AuthService(MongoRepository(get_database(), "officers")).current_officer(payload["sub"])
    return officer


async def get_optional_officer(authorization: str | None = Header(default=None)) -> dict | None:
    """Return an officer when a bearer token is supplied, otherwise allow public access."""
    if not authorization:
        return None
    return await get_current_officer(authorization)


def require_roles(*roles: str):
    async def dependency(current_officer: dict = Depends(get_current_officer)) -> dict:
        if current_officer.get("role") not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return current_officer
    return dependency


async def get_case_service() -> AsyncIterator[CaseService]:
    settings = get_settings()
    yield CaseService(
        MongoRepository(get_database(), "missing_persons"),
        AIEngineClient(settings.ai_engine_url, timeout=settings.ai_engine_timeout_seconds, api_key=settings.ai_engine_api_key),
    )


async def get_sighting_service() -> AsyncIterator[SightingService]:
    settings = get_settings()
    yield SightingService(
        MongoRepository(get_database(), "sightings"),
        AIEngineClient(settings.ai_engine_url, timeout=settings.ai_engine_timeout_seconds, api_key=settings.ai_engine_api_key),
    )


async def get_match_service() -> AsyncIterator[MatchService]:
    yield MatchService(MongoRepository(get_database(), "matches"))


async def get_notification_service() -> AsyncIterator[NotificationService]:
    yield NotificationService(MongoRepository(get_database(), "notifications"))


def get_auth_service() -> AuthService:
    return AuthService(MongoRepository(get_database(), "officers"))


def get_analytics_service() -> AnalyticsService:
    return AnalyticsService(get_database())


def get_map_service() -> MapService:
    return MapService(get_database())


def get_surveillance_service() -> LiveSurveillanceService:
    global _surveillance_service
    settings = get_settings()
    if _surveillance_service is None:
        _surveillance_service = LiveSurveillanceService(
            get_database(),
            AIEngineClient(settings.ai_engine_url, timeout=settings.ai_engine_timeout_seconds, api_key=settings.ai_engine_api_key),
            settings.storage_root,
            settings,
        )
    return _surveillance_service
