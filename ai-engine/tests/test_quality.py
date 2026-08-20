"""Face-quality guard tests."""

import numpy as np

from preprocessing.quality import is_usable_face


def test_tiny_face_is_rejected():
    assert not is_usable_face(np.zeros((20, 20, 3), dtype=np.uint8))
