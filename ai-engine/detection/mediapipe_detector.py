"""MediaPipe face detector with an OpenCV fallback for local development."""

from typing import Any

import cv2
import numpy as np

from config.settings import Settings
from core.errors import InvalidMediaError
from core.types import DetectedFace


class FaceDetector:
    """Detect multiple faces without reinitializing the detector per request."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._mediapipe: Any = None
        try:
            import mediapipe as mp

            self._mediapipe = mp.solutions.face_detection.FaceDetection(
                model_selection=1, min_detection_confidence=settings.detector_min_confidence
            )
        except (ImportError, AttributeError, RuntimeError):
            self._mediapipe = None
        cascade = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._fallback = cv2.CascadeClassifier(cascade)

    def detect(self, image: np.ndarray) -> list[DetectedFace]:
        """Return face boxes, crops, confidence, and available landmarks."""

        if image is None or image.size == 0 or image.ndim != 3:
            raise InvalidMediaError("Invalid image frame")
        height, width = image.shape[:2]
        results: list[DetectedFace] = []
        if self._mediapipe is not None:
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            detections = self._mediapipe.process(rgb).detections or []
            for detection in detections:
                box = detection.location_data.relative_bounding_box
                x1 = max(0, int(box.xmin * width)); y1 = max(0, int(box.ymin * height))
                x2 = min(width, int((box.xmin + box.width) * width)); y2 = min(height, int((box.ymin + box.height) * height))
                if x2 > x1 and y2 > y1:
                    landmarks = np.array([[mark.x * width, mark.y * height] for mark in detection.location_data.relative_keypoints], dtype=np.float32)
                    results.append(DetectedFace((x1, y1, x2, y2), float(detection.score[0]), image[y1:y2, x1:x2].copy(), landmarks))
            return results
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        for x, y, w, h in self._fallback.detectMultiScale(gray, 1.1, 5, minSize=(40, 40)):
            results.append(DetectedFace((x, y, x + w, y + h), 0.70, image[y:y + h, x:x + w].copy()))
        return results

