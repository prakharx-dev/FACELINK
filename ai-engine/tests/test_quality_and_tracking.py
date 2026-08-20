import numpy as np

from preprocessing.quality import assess_face_quality, assess_reference_face_quality
from surveillance.tracker import ByteTrackTracker, intersection_over_union


def test_quality_reports_dark_faces():
    quality = assess_face_quality(np.zeros((80, 80, 3), dtype=np.uint8))
    assert not quality.usable
    assert quality.reason == "lighting_too_dark"


def test_reference_quality_can_accept_compressed_but_visible_faces():
    axis = np.linspace(0, 5 * np.pi, 100)
    horizontal, vertical = np.meshgrid(axis, axis)
    grayscale = (130 + 40 * np.sin(horizontal) + 20 * np.sin(vertical)).clip(0, 255).astype(np.uint8)
    image = np.stack([grayscale] * 3, axis=-1)
    strict = assess_face_quality(image, minimum_blur_score=35)
    reference = assess_reference_face_quality(
        image,
        minimum_blur_score=6,
        minimum_brightness=25,
        maximum_brightness=235,
        minimum_contrast=12,
        minimum_size=80,
    )
    assert not strict.usable
    assert reference.usable


def test_iou_tracker_keeps_a_stable_track():
    tracker = ByteTrackTracker(iou_threshold=0.2)
    first = tracker.update([((0, 0, 40, 40), 0.9)], 1)
    second = tracker.update([((2, 2, 42, 42), 0.9)], 2)
    assert first[0][0].track_id == 1 and first[0][1]
    assert second[0][0].track_id == 1 and not second[0][1]
    assert intersection_over_union((0, 0, 40, 40), (2, 2, 42, 42)) > 0.2


def test_tracker_marks_a_reappearing_face():
    tracker = ByteTrackTracker(iou_threshold=0.2, max_age_frames=3)
    first = tracker.update([((0, 0, 40, 40), 0.9)], 1)
    tracker.update([], 2)
    returned = tracker.update([((1, 1, 41, 41), 0.9)], 3)
    assert first[0][0].track_id == returned[0][0].track_id
    assert returned[0][0].reappeared
