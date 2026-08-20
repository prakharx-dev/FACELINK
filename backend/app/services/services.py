"""Application services containing FaceLink business rules."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError
from pymongo import ReturnDocument

from app.core.security import create_access_token, create_refresh_token, decode_token, verify_password
from app.repositories.mongo import MongoRepository
from app.core.exceptions import ConflictError, NotFoundError
from app.services.ai_engine import AIEngineClient
from app.utils.storage import cloudinary_storage
import logging

import httpx

logger = logging.getLogger(__name__)


def now() -> datetime:
    return datetime.now(timezone.utc)


def public_document(document: dict[str, Any]) -> dict[str, Any]:
    sanitized = dict(document)
    sanitized.pop("password_hash", None)
    return sanitized


class AuthService:
    def __init__(self, officers: MongoRepository) -> None:
        self.officers = officers

    async def login(self, email: str, password: str) -> dict[str, str]:
        officer = await self.officers.get_by_field("email", email.lower())
        if not officer or not officer.get("is_active") or not verify_password(password, officer.get("password_hash", "")):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password", headers={"WWW-Authenticate": "Bearer"})
        officer_id = officer["officer_id"]
        await self.officers.update_by_field("officer_id", officer_id, {"last_login_at": now()})
        return {"access_token": create_access_token(officer_id), "refresh_token": create_refresh_token(officer_id), "token_type": "bearer"}

    async def refresh(self, refresh_token: str) -> dict[str, str]:
        payload = decode_token(refresh_token, "refresh")
        officer = await self.officers.get_by_field("officer_id", payload["sub"])
        if not officer or not officer.get("is_active"):
            raise NotFoundError("Officer not found or inactive")
        return {"access_token": create_access_token(payload["sub"]), "refresh_token": create_refresh_token(payload["sub"]), "token_type": "bearer"}

    async def current_officer(self, officer_id: str) -> dict[str, Any]:
        officer = await self.officers.get_by_field("officer_id", officer_id)
        if not officer or not officer.get("is_active"):
            raise NotFoundError("Officer not found")
        return public_document(officer)


class CaseService:
    def __init__(self, cases: MongoRepository, ai_engine: AIEngineClient | None = None) -> None:
        self.cases, self.ai_engine = cases, ai_engine

    async def create(self, payload: dict[str, Any], officer_id: str) -> dict[str, Any]:
        document = {**payload, "case_id": f"FL-{uuid4().hex[:8].upper()}", "assigned_officer_id": payload.get("assigned_officer_id") or officer_id, "ai_indexing": {"status": "pending"}, "created_at": now(), "updated_at": now()}
        try:
            created = await self.cases.insert(document)
            return created
        except DuplicateKeyError as exc:
            raise ConflictError("Could not create a unique case") from exc

    async def index_references(self, case_id: str) -> dict[str, Any] | None:
        """Index stored reference images without blocking case registration."""
        if not self.ai_engine:
            return None
        case = await self.get(case_id)
        references = case.get("reference_images", [])
        if not references:
            return case
        try:
            ids = await self.ai_engine.register_person(case_id, references)
            enriched = [
                {**item, "embedding_id": ids[index] if index < len(ids) else None}
                for index, item in enumerate(references)
            ]
            indexing = {"status": "indexed", "embedding_count": len(ids)}
            return await self.cases.update_by_field(
                "case_id",
                case_id,
                {"reference_images": enriched, "ai_indexing": indexing, "updated_at": now()},
            )
        except (OSError, httpx.HTTPError) as exc:
            logger.warning("AI registration failed for %s: %s", case_id, exc)
            return await self.cases.update_by_field(
                "case_id",
                case_id,
                {"ai_indexing": {"status": "failed", "error": str(exc)}, "updated_at": now()},
            )

    async def get(self, case_id: str) -> dict[str, Any]:
        result = await self.cases.get_by_field("case_id", case_id)
        if not result:
            raise NotFoundError("Missing-person case not found")
        return result

    async def reindex(self, case_id: str) -> dict[str, Any]:
        """Retry AI indexing using the case's Cloudinary reference images."""
        if not self.ai_engine:
            raise ConflictError("AI Engine is not configured")
        case = await self.get(case_id)
        references = case.get("reference_images", [])
        try:
            ids = await self.ai_engine.register_person(case_id, references)
        except (OSError, httpx.HTTPError) as exc:
            result = await self.cases.update_by_field("case_id", case_id, {"ai_indexing": {"status": "failed", "error": str(exc)}, "updated_at": now()})
            return result or case
        enriched = [{**item, "embedding_id": ids[index] if index < len(ids) else None} for index, item in enumerate(references)]
        return await self.cases.update_by_field("case_id", case_id, {"reference_images": enriched, "ai_indexing": {"status": "indexed", "embedding_count": len(ids)}, "updated_at": now()})

    async def list(self, page: int, page_size: int, status: str | None, officer_id: str | None) -> tuple[list[dict[str, Any]], int]:
        query: dict[str, Any] = {}
        if status:
            query["status"] = status
        if officer_id:
            query["assigned_officer_id"] = officer_id
        return await self.cases.list(query, page=page, page_size=page_size, sort=[("updated_at", -1)])

    async def update(self, case_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        result = await self.cases.update_by_field("case_id", case_id, {key: value for key, value in changes.items() if value is not None})
        if not result:
            raise NotFoundError("Missing-person case not found")
        return result

    async def delete(self, case_id: str) -> None:
        case = await self.cases.get_by_field("case_id", case_id)
        if not case:
            raise NotFoundError("Missing-person case not found")
        for media in case.get("reference_images", []):
            await cloudinary_storage.delete(media)
        await self.cases.delete_by_field("case_id", case_id)


class SightingService:
    def __init__(self, sightings: MongoRepository, ai_engine: AIEngineClient | None = None) -> None:
        self.sightings, self.ai_engine = sightings, ai_engine

    async def create(self, payload: dict[str, Any], media: list[dict[str, Any]], officer_id: str | None, *, process_ai: bool = True) -> dict[str, Any]:
        source = payload.get("source", "public")
        document = {**payload, "sighting_id": f"SG-{uuid4().hex[:8].upper()}", "media": media, "source": source, "submitted_by_officer_id": officer_id, "status": "received", "detected_faces": [], "possible_match_ids": [], "created_at": now(), "updated_at": now()}
        created = await self.sightings.insert(document)
        if process_ai:
            await self.process_ai(created["sighting_id"], media)
        return created

    async def process_ai(self, sighting_id: str, media: list[dict[str, Any]]) -> None:
        """Process stored media asynchronously and persist the AI response."""

        if not self.ai_engine:
            return
        try:
            ai_results = [await self.ai_engine.recognize_media(item) for item in media]
            await self.sightings.update_by_field("sighting_id", sighting_id, {"ai_results": ai_results, "status": "processed"})
        except (OSError, httpx.HTTPError) as exc:
            logger.warning("AI recognition failed for %s: %s", sighting_id, exc)
            await self.sightings.update_by_field("sighting_id", sighting_id, {"status": "processing_failed", "ai_error": str(exc)})

    async def get(self, sighting_id: str) -> dict[str, Any]:
        result = await self.sightings.get_by_field("sighting_id", sighting_id)
        if not result:
            raise NotFoundError("Sighting not found")
        return result

    async def list(self, page: int, page_size: int, status: str | None) -> tuple[list[dict[str, Any]], int]:
        return await self.sightings.list({"status": status} if status else {}, page=page, page_size=page_size, sort=[("created_at", -1)])

    async def update_status(self, sighting_id: str, status: str) -> dict[str, Any]:
        result = await self.sightings.update_by_field("sighting_id", sighting_id, {"status": status})
        if not result:
            raise NotFoundError("Sighting not found")
        return result


class MatchService:
    def __init__(self, matches: MongoRepository) -> None:
        self.matches = matches

    async def list(self, page: int, page_size: int, status: str | None, case_id: str | None) -> tuple[list[dict[str, Any]], int]:
        query: dict[str, Any] = {}
        if status:
            query["verification_status"] = status
        if case_id:
            query["case_id"] = case_id
        return await self.matches.list(query, page=page, page_size=page_size, sort=[("confidence", -1), ("created_at", -1)])

    async def get(self, match_id: str) -> dict[str, Any]:
        result = await self.matches.get_by_field("match_id", match_id)
        if not result:
            raise NotFoundError("Match not found")
        return result

    async def decide(self, match_id: str, decision: str, notes: str | None, officer_id: str) -> dict[str, Any]:
        status = {"confirm": "confirmed", "reject": "rejected", "escalate": "escalated"}[decision]
        result = await self.matches.update_by_field("match_id", match_id, {"verification_status": status, "officer_decision": {"officer_id": officer_id, "decision": decision, "notes": notes, "decided_at": now()}})
        if not result:
            raise NotFoundError("Match not found")
        return result


class NotificationService:
    def __init__(self, notifications: MongoRepository) -> None:
        self.notifications = notifications

    async def list(self, officer_id: str, page: int, page_size: int, unread_only: bool) -> tuple[list[dict[str, Any]], int]:
        return await self.notifications.list({"officer_id": officer_id, **({"is_read": False} if unread_only else {})}, page=page, page_size=page_size, sort=[("created_at", -1)])

    async def mark_read(self, notification_id: str, officer_id: str) -> dict[str, Any]:
        result = await self.notifications.collection.find_one_and_update({"notification_id": notification_id, "officer_id": officer_id}, {"$set": {"is_read": True, "read_at": now()}}, return_document=ReturnDocument.AFTER)
        if not result:
            raise NotFoundError("Notification not found")
        result.pop("_id", None)
        return result

    async def unread_count(self, officer_id: str) -> int:
        return await self.notifications.count({"officer_id": officer_id, "is_read": False})


class AnalyticsService:
    def __init__(self, database) -> None:
        self.database = database

    async def dashboard(self) -> dict[str, Any]:
        cases = self.database["missing_persons"]
        matches = self.database["matches"]
        sightings = self.database["sightings"]
        status_counts = [{"_id": item["_id"], "count": item["count"]} async for item in cases.aggregate([{"$group": {"_id": "$status", "count": {"$sum": 1}}}])]
        city_counts = [{"_id": item["_id"], "count": item["count"]} async for item in sightings.aggregate([{"$match": {"location.city": {"$exists": True}}}, {"$group": {"_id": "$location.city", "count": {"$sum": 1}}}, {"$sort": {"count": -1}}, {"$limit": 10}])]
        return {"cases_total": await cases.count_documents({}), "active_cases": await cases.count_documents({"status": "active"}), "matches_total": await matches.count_documents({}), "sightings_total": await sightings.count_documents({}), "case_statuses": status_counts, "top_cities": city_counts}


class MapService:
    def __init__(self, database) -> None:
        self.database = database

    @staticmethod
    def _feature(identifier: str, layer: str, location: dict[str, Any] | None, properties: dict[str, Any]) -> dict[str, Any] | None:
        coordinates = (location or {}).get("coordinates")
        if not isinstance(coordinates, (list, tuple)) or len(coordinates) != 2:
            return None
        try:
            longitude, latitude = float(coordinates[0]), float(coordinates[1])
        except (TypeError, ValueError):
            return None
        if not -180 <= longitude <= 180 or not -90 <= latitude <= 90:
            return None
        return {"type": "Feature", "id": identifier, "geometry": {"type": "Point", "coordinates": [longitude, latitude]}, "properties": {"id": identifier, "layer": layer, **properties}}

    @staticmethod
    def _collection(features: list[dict[str, Any]]) -> dict[str, Any]:
        return {"type": "FeatureCollection", "features": features}

    async def missing_persons(self) -> dict[str, Any]:
        """Return valid last-known locations as GeoJSON features."""

        features = []
        cursor = self.database["missing_persons"].find({}, {"_id": 0, "case_id": 1, "person": 1, "status": 1, "priority": 1, "last_seen": 1})
        async for item in cursor:
            person = item.get("person", {})
            location = item.get("last_seen", {}).get("location") or {}
            feature = self._feature(item.get("case_id", ""), "missing_person", location, {"case_id": item.get("case_id"), "person_name": f"{person.get('first_name', '')} {person.get('last_name', '')}".strip(), "status": item.get("status"), "priority": item.get("priority"), "city": location.get("city"), "state": location.get("state"), "date": item.get("last_seen", {}).get("at")})
            if feature:
                features.append(feature)
        return self._collection(features)

    async def sightings(self) -> dict[str, Any]:
        """Return public and officer sightings as GeoJSON features."""

        features = []
        cursor = self.database["sightings"].find({}, {"_id": 0, "sighting_id": 1, "location": 1, "status": 1, "source": 1, "is_anonymous": 1, "created_at": 1, "media": 1})
        async for item in cursor:
            media = item.get("media", [])
            location = item.get("location") or {}
            feature = self._feature(item.get("sighting_id", ""), "sighting", location, {"sighting_id": item.get("sighting_id"), "status": item.get("status"), "source": item.get("source", "public"), "media_type": "video" if any(str(media_item.get("mime_type", "")).startswith("video/") for media_item in media) else "image", "anonymous": item.get("is_anonymous", True), "city": location.get("city"), "state": location.get("state"), "date": item.get("created_at")})
            if feature:
                features.append(feature)
        return self._collection(features)

    async def matches(self) -> dict[str, Any]:
        """Return verified matches using their own or linked sighting location."""

        features = []
        cursor = self.database["matches"].find({"verification_status": "confirmed"}, {"_id": 0, "match_id": 1, "case_id": 1, "sighting_id": 1, "confidence": 1, "verification_status": 1, "location": 1, "created_at": 1})
        async for item in cursor:
            location = item.get("location") or {}
            if not location and item.get("sighting_id"):
                sighting = await self.database["sightings"].find_one({"sighting_id": item["sighting_id"]}, {"_id": 0, "location": 1})
                location = (sighting or {}).get("location") or {}
            feature = self._feature(item.get("match_id", ""), "match", location, {"match_id": item.get("match_id"), "case_id": item.get("case_id"), "confidence": item.get("confidence"), "status": item.get("verification_status"), "city": location.get("city"), "state": location.get("state"), "date": item.get("created_at")})
            if feature:
                features.append(feature)
        return self._collection(features)

    async def cameras(self) -> dict[str, Any]:
        """Return only configured cameras with valid stored coordinates."""

        features = []
        cursor = self.database["cameras"].find(
            {},
            {
                "_id": 0,
                "camera_id": 1,
                "name": 1,
                "camera_type": 1,
                "status": 1,
                "location": 1,
                "updated_at": 1,
            },
        )
        async for item in cursor:
            location = item.get("location") or {}
            feature = self._feature(
                item.get("camera_id", ""),
                "camera",
                location,
                {
                    "camera_id": item.get("camera_id"),
                    "name": item.get("name"),
                    "camera_type": item.get("camera_type"),
                    "status": item.get("status"),
                    "city": location.get("city"),
                    "state": location.get("state"),
                    "date": item.get("updated_at"),
                },
            )
            if feature:
                features.append(feature)
        return self._collection(features)

    async def markers(self) -> dict[str, Any]:
        """Return all map layers while retaining the existing aggregate endpoint."""

        return {"missing_persons": await self.missing_persons(), "sightings": await self.sightings(), "matches": await self.matches(), "cameras": await self.cameras()}
