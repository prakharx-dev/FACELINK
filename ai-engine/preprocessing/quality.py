"""Input-quality checks used to prevent unreliable recognition."""

import cv2
import numpy as np
from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class FaceQuality:
    """Explainable image-quality signals used before embedding."""

    usable: bool
    reason: str
    width: int
    height: int
    blur: float
    brightness: float
    contrast: float

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def blur_score(image: np.ndarray) -> float:
    """Return the variance of the Laplacian as a simple sharpness signal."""

    if image is None or image.size == 0:
        return 0.0
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def is_usable_face(image: np.ndarray, minimum_blur_score: float = 35.0) -> bool:
    """Reject tiny or materially blurred crops before embedding."""

    return assess_face_quality(image, minimum_blur_score=minimum_blur_score).usable


def assess_face_quality(
    image: np.ndarray,
    *,
    minimum_blur_score: float = 35.0,
    minimum_brightness: float = 25.0,
    maximum_brightness: float = 235.0,
    minimum_contrast: float = 12.0,
    minimum_size: int = 40,
) -> FaceQuality:
    """Return a reasoned quality decision for a face crop."""

    if image is None or image.size == 0 or image.ndim not in {2, 3}:
        return FaceQuality(False, "empty_or_invalid", 0, 0, 0.0, 0.0, 0.0)
    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    sharpness = blur_score(image)
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))
    if min(height, width) < minimum_size:
        reason = "face_too_small"
    elif brightness < minimum_brightness:
        reason = "lighting_too_dark"
    elif brightness > maximum_brightness:
        reason = "lighting_too_bright"
    elif contrast < minimum_contrast:
        reason = "low_contrast"
    elif sharpness < minimum_blur_score:
        reason = "face_too_blurred"
    else:
        reason = "usable"
    return FaceQuality(reason == "usable", reason, width, height, round(sharpness, 2), round(brightness, 2), round(contrast, 2))


def assess_reference_face_quality(
    image: np.ndarray,
    *,
    minimum_blur_score: float,
    minimum_brightness: float,
    maximum_brightness: float,
    minimum_contrast: float,
    minimum_size: int,
) -> FaceQuality:
    """Assess a registration photo with its controlled enrollment thresholds.

    Registration images can be older or compressed, unlike the continuously
    sampled live frames. Callers must continue using ``assess_face_quality``
    for live recognition so this tolerance never lowers surveillance safety.
    """

    return assess_face_quality(
        image,
        minimum_blur_score=minimum_blur_score,
        minimum_brightness=minimum_brightness,
        maximum_brightness=maximum_brightness,
        minimum_contrast=minimum_contrast,
        minimum_size=minimum_size,
    )
