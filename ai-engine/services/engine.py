"""High-level AI services used by FastAPI or a background worker."""

from collections.abc import Callable, Iterator
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
from typing import Any

import cv2
import numpy as np

from alignment.face_aligner import FaceAligner
from config.settings import Settings
from core.errors import LowQualityFaceError, NoFaceDetectedError
from core.types import FaceObservation
from detection.mediapipe_detector import FaceDetector
from embeddings.arcface_embedder import ArcFaceEmbedder
from indexing.faiss_manager import VectorIndexManager
from preprocessing.image import decode_image
from preprocessing.quality import assess_face_quality, assess_reference_face_quality
from surveillance.stream import validate_source
from surveillance.tracker import ByteTrackTracker


class FaceLinkEngine:
    """Coordinate detector, aligner, embedder, and vector index singletons."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.detector = FaceDetector(settings)
        self.aligner = FaceAligner()
        self.embedder = ArcFaceEmbedder(settings)
        self.index = VectorIndexManager(settings.index_path, settings.metadata_path)
        self.metrics: dict[str, float] = {"frames_processed": 0, "faces_detected": 0, "faces_rejected": 0, "matches_returned": 0, "recognition_seconds": 0}
        self.trackers: dict[str, ByteTrackTracker] = {}
        self.track_frame_numbers: dict[str, int] = {}

    def register_missing_person(self, person_id: str, images: list[bytes], metadata: dict[str, Any] | None = None) -> list[str]:
        """Detect, align, embed, and index one or more reference images."""

        candidates: list[tuple[str, np.ndarray]] = []
        for image_number, payload in enumerate(images):
            image = decode_image(payload, self.settings)
            faces = self.detector.detect(image)
            if not faces:
                raise NoFaceDetectedError(f"No face detected in reference image {image_number + 1}")
            for face_number, face in enumerate(faces):
                quality = assess_reference_face_quality(
                    face.crop,
                    minimum_blur_score=self.settings.reference_min_blur_score,
                    minimum_brightness=self.settings.quality_min_brightness,
                    maximum_brightness=self.settings.quality_max_brightness,
                    minimum_contrast=self.settings.quality_min_contrast,
                    minimum_size=self.settings.reference_min_face_size,
                )
                if not quality.usable:
                    raise LowQualityFaceError(
                        f"Reference face {image_number + 1} is unsuitable for enrollment: {quality.reason}"
                    )
                aligned = self.aligner.align(image, face.bbox, face.landmarks)
                embedding_id = f"{person_id}:{image_number}:{face_number}"
                candidates.append((embedding_id, self.embedder.embed(aligned)))

        if not candidates:
            raise LowQualityFaceError("No usable faces were found in the reference photographs")

        # Re-enrollment must replace, not duplicate, an existing person's vectors.
        self.index.delete_person(person_id)
        embedding_ids: list[str] = []
        for embedding_id, vector in candidates:
            self.index.add(embedding_id, vector, {**(metadata or {}), "person_id": person_id})
            embedding_ids.append(embedding_id)
        return embedding_ids

    def recognize_image(self, payload: bytes) -> list[FaceObservation]:
        """Recognize all faces in one image and return top configured matches."""

        image = decode_image(payload, self.settings)
        started = perf_counter()
        faces = self.detector.detect(image)[: self.settings.max_faces_per_frame]
        self.metrics["frames_processed"] += 1
        self.metrics["faces_detected"] += len(faces)
        usable_faces = []
        for face in faces:
            quality = assess_face_quality(face.crop, minimum_blur_score=self.settings.quality_min_blur_score, minimum_brightness=self.settings.quality_min_brightness, maximum_brightness=self.settings.quality_max_brightness, minimum_contrast=self.settings.quality_min_contrast)
            if quality.usable:
                usable_faces.append(face)
            else:
                self.metrics["faces_rejected"] += 1
        aligned_faces = [self.aligner.align(image, face.bbox, face.landmarks) for face in usable_faces]
        vectors = self.embedder.embed_many(aligned_faces)
        observations: list[FaceObservation] = []
        for face, vector in zip(usable_faces, vectors):
            matches = self.index.search(vector, self.settings.top_k, self.settings.recognition_threshold)
            self.metrics["matches_returned"] += len(matches)
            unique: dict[str, Any] = {}
            for match in matches:
                if match.person_id not in unique or match.confidence > unique[match.person_id].confidence:
                    unique[match.person_id] = match
            observations.append(FaceObservation(face.bbox, list(unique.values())))
        self.metrics["recognition_seconds"] += perf_counter() - started
        return observations

    def recognize_video(self, path: str | Path) -> list[dict[str, Any]]:
        """Sample a video, recognize faces, and merge duplicate person results."""

        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            raise ValueError(f"Unable to open video: {path}")
        merged: dict[str, dict[str, Any]] = {}
        frame_number = 0
        tracker = ByteTrackTracker(self.settings.tracking_iou_threshold, max_age_frames=self.settings.tracking_max_age_frames)
        try:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                if frame_number % self.settings.video_frame_stride == 0:
                    faces = self.detector.detect(frame)[: self.settings.max_faces_per_frame]
                    assignments = tracker.update([face.bbox for face in faces], frame_number)
                    for face, (track_id, _) in zip(faces, assignments):
                        vector = self.embedder.embed(self.aligner.align(frame, face.bbox, face.landmarks))
                        for match in self.index.search(vector, self.settings.top_k, self.settings.recognition_threshold):
                            current = merged.get(match.person_id)
                            if current is None or match.confidence > current["confidence"]:
                                merged[match.person_id] = {"person_id": match.person_id, "embedding_id": match.embedding_id, "confidence": match.confidence, "confidence_band": match.confidence_band, "frames": [frame_number], "track_ids": [track_id]}
                            else:
                                current["frames"].append(frame_number)
                                current.setdefault("track_ids", []).append(track_id)
                frame_number += 1
        finally:
            capture.release()
        return sorted(merged.values(), key=lambda item: item["confidence"], reverse=True)

    def recognize_stream(self, source: int | str, on_detection: Callable[[dict[str, Any]], None] | None = None) -> Iterator[dict[str, Any]]:
        """Yield recognition events from a webcam, IP camera, or RTSP source."""

        capture = cv2.VideoCapture(validate_source(source))
        if not capture.isOpened():
            raise ValueError(f"Unable to open surveillance source: {source}")
        try:
            frame_number = 0
            tracker = ByteTrackTracker(self.settings.tracking_iou_threshold, max_age_frames=self.settings.tracking_max_age_frames)
            while True:
                ok, frame = capture.read()
                if not ok:
                    raise ConnectionError("Surveillance camera disconnected")
                if frame_number % self.settings.video_frame_stride == 0:
                    faces = self.detector.detect(frame)[: self.settings.max_faces_per_frame]
                    assignments = tracker.update([face.bbox for face in faces], frame_number)
                    for face, (track_id, is_new_track) in zip(faces, assignments):
                        if not is_new_track and frame_number % (self.settings.video_frame_stride * 2) != 0:
                            continue
                        vector = self.embedder.embed(self.aligner.align(frame, face.bbox, face.landmarks))
                        event = {"frame_number": frame_number, "track_id": track_id, "bbox": face.bbox, "matches": [asdict(match) for match in self.index.search(vector, self.settings.top_k, self.settings.recognition_threshold)]}
                        if on_detection:
                            on_detection(event)
                        yield event
                frame_number += 1
        finally:
            capture.release()

    def delete_person(self, person_id: str) -> int:
        """Remove all indexed reference embeddings for a person."""

        return self.index.delete_person(person_id)

    def recognize_tracked(self, camera_id: str, payload: bytes) -> dict[str, object]:
        """Detect every face and re-identify only new or low-quality tracks."""

        image = decode_image(payload, self.settings)
        tracker = self.trackers.setdefault(camera_id, ByteTrackTracker(self.settings.tracking_iou_threshold, max_age_frames=self.settings.tracking_max_age_frames))
        frame_number = self.track_frame_numbers.get(camera_id, 0)
        self.track_frame_numbers[camera_id] = frame_number + 1
        previous_ids = {track.track_id for track in tracker.active_tracks()}
        faces = self.detector.detect(image)[: self.settings.max_faces_per_frame]
        assignments = tracker.update([(face.bbox, face.confidence) for face in faces], frame_number)
        closed_ids = previous_ids - {track.track_id for track in tracker.active_tracks()}
        observations: list[dict[str, object]] = []
        for face, (track, is_new) in zip(faces, assignments):
            quality = assess_face_quality(face.crop, minimum_blur_score=self.settings.quality_min_blur_score, minimum_brightness=self.settings.quality_min_brightness, maximum_brightness=self.settings.quality_max_brightness, minimum_contrast=self.settings.quality_min_contrast)
            needs_recognition = (
                is_new
                or track.reappeared
                or track.person_id is None
                or track.detection_confidence < self.settings.detector_min_confidence
                or frame_number - track.last_recognition_frame >= self.settings.tracking_reidentification_interval_frames
            )
            matches: list[dict[str, object]] = []
            if track.reappeared:
                track.state = "re-identifying"
            if needs_recognition and quality.usable:
                aligned = self.aligner.align(image, face.bbox, face.landmarks)
                vector = self.embedder.embed(aligned)
                results = self.index.search(vector, self.settings.top_k, self.settings.recognition_threshold)
                self.metrics["matches_returned"] += len(results)
                if results:
                    best = results[0]
                    track.person_id = best.person_id
                    track.identity_confidence = best.confidence
                    track.identity_band = best.confidence_band
                    track.last_recognition_frame = frame_number
                    track.confidence_samples.append(best.confidence)
                    matches = [asdict(result) for result in results]
            if track.person_id and not (track.reappeared and not matches):
                track.state = "tracked"
            elif not quality.usable:
                track.state = "searching"
            observations.append({"track_id": track.track_id, "bbox": track.bbox, "state": track.state, "person_id": track.person_id, "confidence": track.identity_confidence, "matches": matches, "recognition_run": needs_recognition and quality.usable, "alert_eligible": bool(track.person_id and matches), "quality": quality.as_dict()})
        self.metrics["frames_processed"] += 1
        self.metrics["faces_detected"] += len(faces)
        return {"camera_id": camera_id, "tracker": tracker.name, "faces": observations, "tracks": [track.as_dict(int(self.metrics["frames_processed"])) for track in tracker.active_tracks()], "closed_track_ids": sorted(closed_ids)}

    def reset_tracking(self, camera_id: str | None = None) -> None:
        """Reset one camera session or all camera sessions."""

        if camera_id:
            self.trackers.pop(camera_id, None)
            self.track_frame_numbers.pop(camera_id, None)
        else:
            self.trackers.clear()
            self.track_frame_numbers.clear()

    def rebuild_index(self) -> None:
        """Persist the current canonical vector set."""

        self.index.rebuild()

    def health(self) -> dict[str, object]:
        """Return model, index, and runtime metrics for operators."""

        health = {"model": self.settings.model_name, "threshold": self.settings.recognition_threshold, "index": self.index.health()}
        health["metrics"] = {**self.metrics, "average_recognition_ms": round(self.metrics["recognition_seconds"] / max(self.metrics["frames_processed"], 1) * 1000, 2)}
        return health
