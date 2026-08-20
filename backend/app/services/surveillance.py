"""Camera orchestration, live recognition, alerts, and detection history."""

import asyncio
import logging
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import cv2

from app.core.exceptions import ConflictError, NotFoundError
from app.repositories.mongo import MongoRepository
from app.services.ai_engine import AIEngineClient
from app.utils.storage import CloudinaryService, cloudinary_storage

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LiveSurveillanceService:
    """Own camera state and run each camera in an independent async task."""

    def __init__(self, database, ai_engine: AIEngineClient, storage_root: Path, settings, media_storage: CloudinaryService = cloudinary_storage) -> None:
        self.database = database
        self.ai_engine = ai_engine
        self.storage_root = storage_root
        self.settings = settings
        self.media_storage = media_storage
        self.tasks: dict[str, asyncio.Task[None]] = {}
        self.stop_events: dict[str, asyncio.Event] = {}
        self.cooldowns: dict[tuple[str, str], float] = {}
        self.runtime: dict[str, dict[str, Any]] = {}
        self.latest_frames: dict[str, bytes] = {}
        self.processing_tasks: dict[str, asyncio.Task[None]] = {}

    async def list_cameras(self) -> list[dict[str, Any]]:
        cameras, _ = await MongoRepository(self.database, "cameras").list({}, page=1, page_size=100, sort=[("created_at", -1)])
        reconciled = []
        for camera in cameras:
            camera_id = camera.get("camera_id")
            task = self.tasks.get(camera_id) if camera_id else None
            if camera.get("status") in {"online", "connecting"} and (task is None or task.done()):
                camera = await MongoRepository(self.database, "cameras").update_by_field(
                    "camera_id",
                    camera_id,
                    {
                        "status": "offline",
                        "fps": 0,
                        "connection_health": "service_restarted",
                        "last_error": "Camera worker is not running. Start the camera again.",
                        "updated_at": utc_now(),
                    },
                ) or camera
            reconciled.append(self._public_camera(camera))
        return reconciled

    async def create_camera(self, payload: dict[str, Any], officer_id: str) -> dict[str, Any]:
        repository = MongoRepository(self.database, "cameras")
        document = {
            **payload,
            "camera_id": f"CAM-{uuid4().hex[:8].upper()}",
            "owner_officer_id": officer_id,
            "status": "offline",
            "fps": 0,
            "connection_health": "not_started",
            "created_at": utc_now(),
            "updated_at": utc_now(),
        }
        return self._public_camera(await repository.insert(document))

    async def get_camera(self, camera_id: str) -> dict[str, Any]:
        result = await MongoRepository(self.database, "cameras").get_by_field("camera_id", camera_id)
        if not result:
            raise NotFoundError("Camera not found")
        return self._public_camera(result)

    async def update_camera(self, camera_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        result = await MongoRepository(self.database, "cameras").update_by_field("camera_id", camera_id, {**changes, "updated_at": utc_now()})
        if not result:
            raise NotFoundError("Camera not found")
        return self._public_camera(result)

    async def delete_camera(self, camera_id: str) -> None:
        """Stop a camera and permanently remove its configuration."""
        await self.get_camera(camera_id)
        if camera_id in self.tasks and not self.tasks[camera_id].done():
            await self.stop_camera(camera_id)
        deleted = await self.database["cameras"].delete_one({"camera_id": camera_id})
        if not deleted.deleted_count:
            raise NotFoundError("Camera not found")
        await self.database["surveillance_tracks"].delete_many({"camera_id": camera_id})
        self.latest_frames.pop(camera_id, None)

    async def start_camera(self, camera_id: str, officer_id: str) -> dict[str, Any]:
        camera = await self.get_camera(camera_id)
        if camera_id in self.tasks and not self.tasks[camera_id].done():
            raise ConflictError("Camera is already running")
        if len([task for task in self.tasks.values() if not task.done()]) >= self.settings.surveillance_max_concurrent_cameras:
            raise ConflictError("Maximum concurrent cameras reached")
        stop_event = asyncio.Event()
        self.stop_events[camera_id] = stop_event
        self.tasks[camera_id] = asyncio.create_task(self._run_camera(camera, officer_id, stop_event))
        await self._set_camera(camera_id, {"status": "connecting", "connection_health": "starting"})
        return await self.get_camera(camera_id)

    async def stop_camera(self, camera_id: str) -> dict[str, Any]:
        await self.get_camera(camera_id)
        event = self.stop_events.get(camera_id)
        if event:
            event.set()
        task = self.tasks.get(camera_id)
        if task and task is not asyncio.current_task():
            try:
                await asyncio.wait_for(task, timeout=3)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                task.cancel()
        await self._set_camera(camera_id, {"status": "offline", "connection_health": "stopped", "fps": 0})
        self.latest_frames.pop(camera_id, None)
        return await self.get_camera(camera_id)

    async def latest_frame(self, camera_id: str) -> bytes | None:
        """Return the newest JPEG frame captured by the managed camera worker."""

        await self.get_camera(camera_id)
        return self.latest_frames.get(camera_id)

    async def reconnect_camera(self, camera_id: str, officer_id: str) -> dict[str, Any]:
        if camera_id in self.tasks and not self.tasks[camera_id].done():
            await self.stop_camera(camera_id)
        return await self.start_camera(camera_id, officer_id)

    async def detections(self, page: int, page_size: int, status: str | None) -> tuple[list[dict[str, Any]], int]:
        await self.cleanup_expired_detections()
        query = {"officer_status": status} if status else {}
        return await MongoRepository(self.database, "surveillance_detections").list(query, page=page, page_size=page_size, sort=[("timestamp", -1)])

    async def tracks(self, page: int, page_size: int, camera_id: str | None) -> tuple[list[dict[str, Any]], int]:
        query = {"camera_id": camera_id} if camera_id else {}
        return await MongoRepository(self.database, "surveillance_tracks").list(query, page=page, page_size=page_size, sort=[("last_seen", -1)])

    async def cleanup_expired_detections(self) -> int:
        """Delete expired detection records and their local screenshots safely."""

        cutoff = utc_now() - timedelta(days=self.settings.surveillance_detection_retention_days)
        collection = self.database["surveillance_detections"]
        expired = [item async for item in collection.find({"timestamp": {"$lt": cutoff}}, {"_id": 0, "screenshot": 1, "screenshot_asset": 1})]
        for item in expired:
            if item.get("screenshot_asset"):
                await self.media_storage.delete(item["screenshot_asset"])
        storage_root = self.storage_root.resolve()
        for item in expired:
            screenshot = item.get("screenshot")
            if not screenshot:
                continue
            path = (self.storage_root / str(screenshot)).resolve()
            if storage_root in path.parents and path.is_file():
                path.unlink(missing_ok=True)
        if expired:
            await collection.delete_many({"timestamp": {"$lt": cutoff}})
        return len(expired)

    async def mark_detection(self, detection_id: str, officer_status: str) -> dict[str, Any]:
        result = await MongoRepository(self.database, "surveillance_detections").update_by_field("detection_id", detection_id, {"officer_status": officer_status, "reviewed_at": utc_now()})
        if not result:
            raise NotFoundError("Detection not found")
        return result

    async def settings_payload(self) -> dict[str, Any]:
        return {
            "recognition_threshold": self.settings.surveillance_recognition_threshold,
            "frame_skip": self.settings.surveillance_frame_skip,
            "cooldown_seconds": self.settings.surveillance_alert_cooldown_seconds,
            "max_faces_per_frame": self.settings.surveillance_max_faces_per_frame,
            "max_concurrent_cameras": self.settings.surveillance_max_concurrent_cameras,
            "detection_retention_days": self.settings.surveillance_detection_retention_days,
            "worker_max_restarts": self.settings.surveillance_worker_max_restarts,
            "worker_restart_delay_seconds": self.settings.surveillance_worker_restart_delay_seconds,
            "processing_timeout_seconds": self.settings.surveillance_processing_timeout_seconds,
        }

    async def update_settings(self, changes: dict[str, Any]) -> dict[str, Any]:
        """Apply runtime controls for the current worker process."""

        mapping = {
            "recognition_threshold": "surveillance_recognition_threshold",
            "frame_skip": "surveillance_frame_skip",
            "cooldown_seconds": "surveillance_alert_cooldown_seconds",
            "max_faces_per_frame": "surveillance_max_faces_per_frame",
            "max_concurrent_cameras": "surveillance_max_concurrent_cameras",
        }
        for key, value in changes.items():
            if value is not None:
                setattr(self.settings, mapping[key], value)
        return await self.settings_payload()

    async def _run_camera(self, camera: dict[str, Any], officer_id: str, stop_event: asyncio.Event) -> None:
        camera_id = camera["camera_id"]
        restart_count = 0
        try:
            while not stop_event.is_set():
                if restart_count:
                    await self._set_camera(
                        camera_id,
                        {
                            "status": "connecting",
                            "connection_health": "reconnecting",
                            "last_error": f"Restarting camera worker ({restart_count}/{self.settings.surveillance_worker_max_restarts})",
                        },
                    )
                    try:
                        await asyncio.wait_for(
                            stop_event.wait(),
                            timeout=self.settings.surveillance_worker_restart_delay_seconds,
                        )
                        break
                    except asyncio.TimeoutError:
                        pass
                await self._run_camera_once(camera, officer_id, stop_event)
                if stop_event.is_set():
                    break
                restart_count += 1
                if restart_count > self.settings.surveillance_worker_max_restarts:
                    await self._set_camera(
                        camera_id,
                        {
                            "status": "offline",
                            "fps": 0,
                            "connection_health": "restart_limit_reached",
                            "last_error": "Camera worker stopped after repeated failures. Reconnect to try again.",
                        },
                    )
                    break
        finally:
            self.processing_tasks.pop(camera_id, None)
            self.tasks.pop(camera_id, None)

    async def _run_camera_once(self, camera: dict[str, Any], officer_id: str, stop_event: asyncio.Event) -> None:
        camera_id = camera["camera_id"]
        source: int | str = int(camera["source"]) if str(camera["source"]).isdigit() else camera["source"]
        capture = await asyncio.to_thread(cv2.VideoCapture, source)
        if not capture.isOpened() and isinstance(source, int) and hasattr(cv2, "CAP_DSHOW"):
            await asyncio.to_thread(capture.release)
            capture = await asyncio.to_thread(cv2.VideoCapture, source, cv2.CAP_DSHOW)
        if not capture.isOpened():
            await self._set_camera(camera_id, {"status": "offline", "connection_health": "unreachable"})
            return
        await self._set_camera(camera_id, {"status": "online", "connection_health": "healthy"})
        frame_number, frame_times = 0, []
        try:
            while not stop_event.is_set():
                started = time.perf_counter()
                ok, frame = await asyncio.to_thread(capture.read)
                if not ok:
                    await self._set_camera(camera_id, {"status": "offline", "connection_health": "stream_error"})
                    break
                frame_number += 1
                encoded, buffer = await asyncio.to_thread(cv2.imencode, ".jpg", frame)
                if encoded:
                    self.latest_frames[camera_id] = bytes(buffer)
                frame_times.append(started)
                frame_times = [stamp for stamp in frame_times if started - stamp < 5]
                if frame_number % self.settings.surveillance_frame_skip == 0 and encoded:
                    processing = self.processing_tasks.get(camera_id)
                    if processing is None or processing.done():
                        processing = asyncio.create_task(
                            self._process_frame_safe(
                                camera,
                                officer_id,
                                bytes(buffer),
                                time.perf_counter() - started,
                            )
                        )
                        self.processing_tasks[camera_id] = processing
                if frame_number % 15 == 0:
                    await self._set_camera(camera_id, {"fps": round(len(frame_times) / 5, 1), "last_heartbeat": utc_now()})
                await asyncio.sleep(0)
        finally:
            await asyncio.to_thread(capture.release)

    async def _process_frame_safe(
        self,
        camera: dict[str, Any],
        officer_id: str,
        frame: bytes,
        capture_duration: float,
    ) -> None:
        camera_id = camera["camera_id"]
        try:
            await asyncio.wait_for(
                self._process_frame(camera, officer_id, frame, capture_duration),
                timeout=self.settings.surveillance_processing_timeout_seconds,
            )
        except Exception as exc:
            logger.exception("Live surveillance processing failed for %s", camera_id)
            await self._set_camera(
                camera_id,
                {
                    "connection_health": "ai_error",
                    "last_error": str(exc)[:500],
                },
            )

    async def _process_frame(self, camera: dict[str, Any], officer_id: str, frame: bytes, capture_duration: float) -> None:
        result = await self.ai_engine.recognize_tracked(camera["camera_id"], frame)
        detections = MongoRepository(self.database, "surveillance_detections")
        notifications = MongoRepository(self.database, "notifications")
        tracks = self.database["surveillance_tracks"]
        timestamp = utc_now()
        for track in result.get("tracks", []):
            track_id = int(track.get("track_id", 0))
            person_id = track.get("person_id")
            person_name = None
            if person_id:
                case = await self.database["missing_persons"].find_one({"case_id": person_id}, {"_id": 0, "person": 1}) or {}
                person = case.get("person", {})
                person_name = f"{person.get('first_name', '')} {person.get('last_name', '')}".strip() or str(person_id)
            await tracks.update_one({"camera_id": camera["camera_id"], "track_id": track_id}, {"$set": {"camera_id": camera["camera_id"], "track_id": track_id, "person_id": person_id, "person_name": person_name, "state": track.get("state"), "confidence": track.get("confidence", 0), "average_confidence": track.get("average_confidence", 0), "last_seen": timestamp, "hits": track.get("hits", 0)}, "$setOnInsert": {"start_time": timestamp}}, upsert=True)
        for track_id in result.get("closed_track_ids", []):
            await tracks.update_one({"camera_id": camera["camera_id"], "track_id": int(track_id)}, {"$set": {"state": "lost", "end_time": timestamp}})
        for face in result.get("faces", [])[: self.settings.surveillance_max_faces_per_frame]:
            if not face.get("alert_eligible"):
                continue
            matches = face.get("matches", [])
            if not matches:
                continue
            match = matches[0]
            confidence = float(match.get("confidence", 0))
            person_id = str(match.get("person_id", ""))
            cooldown_key = (camera["camera_id"], person_id)
            if confidence < self.settings.surveillance_recognition_threshold or time.monotonic() < self.cooldowns.get(cooldown_key, 0):
                continue
            self.cooldowns[cooldown_key] = time.monotonic() + self.settings.surveillance_alert_cooldown_seconds
            case = await self.database["missing_persons"].find_one({"case_id": person_id}, {"_id": 0, "case_id": 1, "person": 1}) or {}
            person = case.get("person", {})
            person_name = f"{person.get('first_name', '')} {person.get('last_name', '')}".strip() or person_id
            timestamp = utc_now()
            filename = f"{self._safe_name(person_name)}_{timestamp.strftime('%Y%m%dT%H%M%SZ')}_{camera['camera_id']}.jpg"
            screenshot_asset = await self.media_storage.upload_bytes(frame, filename=filename, mime_type="image/jpeg", category="detections")
            detection_id = f"DET-{uuid4().hex[:10].upper()}"
            location = camera.get("location") or {}
            await detections.insert({"detection_id": detection_id, "track_id": face.get("track_id"), "officer_id": officer_id, "camera_id": camera["camera_id"], "camera_name": camera["name"], "camera_location": location, "person_name": person_name, "case_id": case.get("case_id", person_id), "confidence": confidence, "timestamp": timestamp, "screenshot": screenshot_asset["secure_url"], "screenshot_asset": screenshot_asset, "bbox": face.get("bbox"), "recognition_ms": round((capture_duration + 0.001) * 1000, 2), "officer_status": "unreviewed"})
            await notifications.insert({"notification_id": f"NT-{uuid4().hex[:10].upper()}", "officer_id": officer_id, "type": "surveillance_detection", "title": "Missing person detected", "message": f"{person_name} detected on {camera['name']} at {confidence:.0%} confidence.", "case_id": case.get("case_id", person_id), "detection_id": detection_id, "is_read": False, "created_at": timestamp})

    async def _set_camera(self, camera_id: str, changes: dict[str, Any]) -> None:
        await MongoRepository(self.database, "cameras").update_by_field("camera_id", camera_id, {**changes, "updated_at": utc_now()})

    @staticmethod
    def _safe_name(value: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_") or "unknown"

    @staticmethod
    def _public_camera(camera: dict[str, Any]) -> dict[str, Any]:
        camera.pop("_id", None)
        return camera
