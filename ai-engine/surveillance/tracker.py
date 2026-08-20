"""Pluggable multi-face tracking primitives for live surveillance."""

from dataclasses import dataclass, field
from typing import Literal, Protocol


TrackState = Literal["tracked", "searching", "lost", "re-identifying", "offline"]


def intersection_over_union(left: tuple[int, int, int, int], right: tuple[int, int, int, int]) -> float:
    lx1, ly1, lx2, ly2 = left
    rx1, ry1, rx2, ry2 = right
    ix1, iy1, ix2, iy2 = max(lx1, rx1), max(ly1, ry1), min(lx2, rx2), min(ly2, ry2)
    intersection = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    left_area = max(0, lx2 - lx1) * max(0, ly2 - ly1)
    right_area = max(0, rx2 - rx1) * max(0, ry2 - ry1)
    union = left_area + right_area - intersection
    return intersection / union if union else 0.0


@dataclass(slots=True)
class Track:
    track_id: int
    bbox: tuple[int, int, int, int]
    last_seen: int
    state: TrackState = "searching"
    detection_confidence: float = 0.0
    person_id: str | None = None
    identity_confidence: float = 0.0
    identity_band: str | None = None
    last_recognition_frame: int = -1
    first_seen_frame: int = 0
    hits: int = 1
    lost_frames: int = 0
    confidence_samples: list[float] = field(default_factory=list)
    reappeared: bool = False

    @property
    def average_confidence(self) -> float:
        return sum(self.confidence_samples) / len(self.confidence_samples) if self.confidence_samples else self.identity_confidence

    def as_dict(self, frame_number: int) -> dict[str, object]:
        return {"track_id": self.track_id, "bbox": self.bbox, "state": self.state, "person_id": self.person_id, "confidence": self.identity_confidence, "average_confidence": self.average_confidence, "hits": self.hits, "age_frames": frame_number - self.first_seen_frame + 1, "reappeared": self.reappeared}


class Tracker(Protocol):
    """Interface allowing ByteTrack to be replaced by DeepSORT later."""

    def update(self, detections: list[tuple[tuple[int, int, int, int], float]], frame_number: int) -> list[tuple[Track, bool]]: ...


class ByteTrackTracker:
    """Lightweight ByteTrack-style two-stage IoU tracker.

    High-confidence detections create tracks first. Lower-confidence detections
    are then allowed to recover existing tracks, which is useful under blur,
    occlusion, and changing lighting without assigning noisy new identities.
    """

    name = "ByteTrack"

    def __init__(self, iou_threshold: float = 0.35, high_threshold: float = 0.55, low_threshold: float = 0.20, max_age_frames: int = 15) -> None:
        self.iou_threshold = iou_threshold
        self.high_threshold = high_threshold
        self.low_threshold = low_threshold
        self.max_age_frames = max_age_frames
        self._next_id = 1
        self._tracks: list[Track] = []

    def update(self, detections: list[tuple[tuple[int, int, int, int], float]], frame_number: int) -> list[tuple[Track, bool]]:
        high = [item for item in detections if item[1] >= self.high_threshold]
        low = [item for item in detections if self.low_threshold <= item[1] < self.high_threshold]
        assigned: list[tuple[Track, bool]] = []
        used_tracks: set[int] = set()
        unmatched_tracks = list(self._tracks)
        for detection_group in (high, low):
            for bbox, confidence in detection_group:
                candidate = max((track for track in unmatched_tracks if track.track_id not in used_tracks), key=lambda track: intersection_over_union(track.bbox, bbox), default=None)
                if candidate is not None and intersection_over_union(candidate.bbox, bbox) >= self.iou_threshold:
                    candidate.reappeared = candidate.lost_frames > 0
                    candidate.bbox = bbox
                    candidate.last_seen = frame_number
                    candidate.lost_frames = 0
                    candidate.hits += 1
                    candidate.detection_confidence = confidence
                    candidate.state = "tracked" if candidate.person_id else "searching"
                    used_tracks.add(candidate.track_id)
                    assigned.append((candidate, False))
                elif confidence >= self.high_threshold:
                    created = Track(self._next_id, bbox, frame_number, detection_confidence=confidence, first_seen_frame=frame_number)
                    self._next_id += 1
                    self._tracks.append(created)
                    assigned.append((created, True))
        for track in self._tracks:
            if track.track_id not in used_tracks and not any(item[0].track_id == track.track_id for item in assigned):
                track.lost_frames += 1
                track.state = "lost"
                track.reappeared = False
        self._tracks = [track for track in self._tracks if track.lost_frames <= self.max_age_frames]
        return assigned

    def active_tracks(self) -> list[Track]:
        return list(self._tracks)

    def reset(self) -> list[Track]:
        closed = list(self._tracks)
        self._tracks.clear()
        return closed
