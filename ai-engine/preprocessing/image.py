"""Safe image decoding shared by all media pipelines."""

from io import BytesIO

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

from config.settings import Settings
from core.errors import InvalidMediaError


def decode_image(data: bytes, settings: Settings) -> np.ndarray:
    """Decode bytes as a BGR OpenCV image and cap its largest dimension."""

    if not data:
        raise InvalidMediaError("Image payload is empty")
    try:
        image = np.asarray(Image.open(BytesIO(data)).convert("RGB"))
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidMediaError("Image payload is corrupted or unsupported") from exc
    frame = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    height, width = frame.shape[:2]
    longest = max(height, width)
    if longest > settings.max_image_dimension:
        scale = settings.max_image_dimension / longest
        frame = cv2.resize(frame, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)
    return frame


def normalize_embedding(vector: np.ndarray) -> np.ndarray:
    """Return a finite float32 unit vector suitable for cosine search."""

    value = np.asarray(vector, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(value))
    if not np.isfinite(norm) or norm == 0:
        raise ValueError("Embedding is empty or non-finite")
    return value / norm

