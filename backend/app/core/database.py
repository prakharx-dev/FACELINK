"""Async MongoDB lifecycle and database access."""

from collections.abc import AsyncIterator

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import OperationFailure

from app.core.config import get_settings

client: AsyncIOMotorClient | None = None


async def _ensure_index(collection, keys, **options) -> None:
    """Create an index without failing on an equivalent legacy index name."""

    try:
        await collection.create_index(keys, **options)
    except OperationFailure as exc:
        if exc.code != 85:
            raise


async def connect_to_mongodb() -> None:
    global client
    settings = get_settings()
    client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    await client.admin.command("ping")
    database = client[settings.mongodb_database]
    await _ensure_index(database.officers, "email", unique=True, name="uq_officers_email")
    await _ensure_index(database.officers, "officer_id", unique=True, name="uq_officers_officer_id")
    await _ensure_index(database.missing_persons, "case_id", unique=True, name="uq_missing_persons_case_id")
    await _ensure_index(database.missing_persons, [("status", 1), ("priority", 1), ("updated_at", -1)])
    await _ensure_index(database.missing_persons, [("assigned_officer_id", 1), ("status", 1)])
    await _ensure_index(database.missing_persons, [("last_seen.location", "2dsphere")])
    await _ensure_index(database.sightings, "sighting_id", unique=True, name="uq_sightings_sighting_id")
    await _ensure_index(database.sightings, [("status", 1), ("created_at", -1)])
    await _ensure_index(database.sightings, [("location", "2dsphere")], sparse=True)
    await _ensure_index(database.matches, "match_id", unique=True, name="uq_matches_match_id")
    await _ensure_index(database.matches, [("case_id", 1), ("verification_status", 1), ("confidence", -1)])
    await _ensure_index(database.notifications, "notification_id", unique=True, name="uq_notifications_notification_id")
    await _ensure_index(database.notifications, [("officer_id", 1), ("is_read", 1), ("created_at", -1)])
    await _ensure_index(database.cameras, "camera_id", unique=True, name="uq_cameras_camera_id")
    await _ensure_index(database.surveillance_detections, "detection_id", unique=True, name="uq_surveillance_detections_detection_id")
    await _ensure_index(database.surveillance_detections, [("camera_id", 1), ("timestamp", -1)])
    await _ensure_index(database.surveillance_tracks, [("camera_id", 1), ("track_id", 1)], unique=True, name="uq_surveillance_tracks_camera_track")
    await _ensure_index(database.surveillance_tracks, [("camera_id", 1), ("last_seen", -1)])


async def close_mongodb() -> None:
    global client
    if client is not None:
        client.close()
        client = None


def get_database() -> AsyncIOMotorDatabase:
    if client is None:
        raise RuntimeError("MongoDB has not been connected")
    return client[get_settings().mongodb_database]


async def database_health() -> bool:
    try:
        await get_database().command("ping")
        return True
    except Exception:
        return False


async def lifespan_database() -> AsyncIterator[None]:
    await connect_to_mongodb()
    try:
        yield
    finally:
        await close_mongodb()
