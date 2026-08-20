"""Validation models for live surveillance cameras and detection controls."""

from typing import Literal

from pydantic import Field

from app.schemas.common import APIModel


class CameraCreate(APIModel):
    name: str = Field(min_length=2, max_length=120)
    camera_type: Literal["webcam", "usb", "ip_camera", "rtsp"]
    source: str = Field(min_length=1, max_length=500)
    location: dict = Field(default_factory=dict)


class CameraUpdate(APIModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    source: str | None = Field(default=None, min_length=1, max_length=500)
    location: dict | None = None


class SurveillanceSettings(APIModel):
    recognition_threshold: float | None = Field(default=None, ge=0.45, le=1)
    frame_skip: int | None = Field(default=None, ge=1, le=120)
    cooldown_seconds: int | None = Field(default=None, ge=1, le=3600)
    max_faces_per_frame: int | None = Field(default=None, ge=1, le=20)
    max_concurrent_cameras: int | None = Field(default=None, ge=1, le=32)
