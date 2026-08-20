"""Shared response models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class APIModel(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class Page(APIModel):
    items: list[dict[str, Any]]
    page: int
    page_size: int
    total: int


class Message(APIModel):
    message: str


class HealthResponse(APIModel):
    status: str
    database: str
    timestamp: datetime
