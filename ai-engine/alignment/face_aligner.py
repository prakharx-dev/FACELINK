"""Landmark-guided face alignment for ArcFace input."""

import cv2
import numpy as np


class FaceAligner:
    """Normalize a detected face to the ArcFace 112x112 crop."""

    size = (112, 112)
    reference = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366], [41.5493, 92.3655], [70.7299, 92.2041]], dtype=np.float32)

    def align(self, image: np.ndarray, bbox: tuple[int, int, int, int], landmarks: np.ndarray | None = None) -> np.ndarray:
        """Return a consistent RGB face crop, using landmarks when present."""

        if landmarks is not None and len(landmarks) >= 5:
            matrix, _ = cv2.estimateAffinePartial2D(landmarks[:5].astype(np.float32), self.reference, method=cv2.LMEDS)
            if matrix is not None:
                return cv2.warpAffine(image, matrix, self.size, borderMode=cv2.BORDER_REPLICATE)
        x1, y1, x2, y2 = bbox
        crop = image[max(0, y1):max(y1 + 1, y2), max(0, x1):max(x1 + 1, x2)]
        return cv2.resize(crop, self.size, interpolation=cv2.INTER_AREA)

