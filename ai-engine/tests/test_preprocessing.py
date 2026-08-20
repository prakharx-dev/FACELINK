"""Image-preprocessing tests."""

import cv2
import numpy as np

from config.settings import Settings
from preprocessing.image import decode_image


def test_decode_image_rejects_invalid_bytes():
    import pytest
    from core.errors import InvalidMediaError

    with pytest.raises(InvalidMediaError):
        decode_image(b"not-an-image", Settings())


def test_decode_image_round_trip():
    image = np.zeros((20, 20, 3), dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", image)
    assert ok
    assert decode_image(encoded.tobytes(), Settings()).shape == (20, 20, 3)

