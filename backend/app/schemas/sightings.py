"""Sighting schemas."""

from datetime import datetime

from pydantic import Field

from app.schemas.cases import Location
from app.schemas.common import APIModel


class SightingCreate(APIModel):
    location: Location
    description: str | None = Field(default=None, max_length=4000)
    is_anonymous: bool = True
    contact: dict | None = None
    captured_at: datetime | None = None
    source: str = Field(default="public", pattern="^(public|officer|cctv|live_surveillance)$")


class SightingUpdate(APIModel):
    status: str = Field(pattern="^(received|processing|processed|reviewed|closed|rejected)$")
