"""Typed domain objects shared by detection, recognition, and services."""

from dataclasses import dataclass, field
from typing import Any

import numpy as np


@dataclass(slots=True)
class DetectedFace:
    """A detected face and its source-image geometry."""

    bbox: tuple[int, int, int, int]
    confidence: float
    crop: np.ndarray
    landmarks: np.ndarray | None = None


@dataclass(slots=True)
class MatchResult:
    """A similarity result returned to the backend integration boundary."""

    embedding_id: str
    person_id: str
    score: float
    confidence: float
    confidence_band: str
    distance: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class FaceObservation:
    """One face observation from an image, frame, or stream."""

    bbox: tuple[int, int, int, int]
    matches: list[MatchResult]
    frame_number: int | None = None
    timestamp_seconds: float | None = None

